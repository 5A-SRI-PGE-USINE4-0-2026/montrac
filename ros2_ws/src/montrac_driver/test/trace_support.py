"""Instrumentation d'essai en mémoire, sans modifier le transport PyModbus."""
from dataclasses import asdict
import json
import math
import os
from pathlib import Path
from threading import Lock, current_thread, get_ident
import time

from montrac_driver.worker import ModbusWorker
from montrac_modbus.client import MontracClient
from montrac_modbus.server import MockServer


def error_chain(error):
    result, seen = [], set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        result.append(f'{type(error).__name__}: {error}')
        error = error.__cause__ or error.__context__
    return ' <- '.join(result)


class Timeline:
    def __init__(self, case):
        self.case = case
        self.start = time.monotonic()
        self.events = []
        self.lock = Lock()
        name = ''.join(c if c.isalnum() or c in '-_' else '_' for c in case)
        directory = Path(os.environ.get('MONTRAC_TRACE_DIR', Path(__file__).resolve().parents[4] / '.runtime/ros_stability'))
        self.path = directory / f'{name}-{os.getpid()}-{time.time_ns()}.json'

    def add(self, event, **data):
        with self.lock:
            self.events.append(dict(t=time.monotonic() - self.start, event=event,
                                    thread=current_thread().name, thread_id=get_ident(), **data))

    def resources(self, stage):
        self.add('resources', stage=stage, threads=[t.name for t in __import__('threading').enumerate()],
                 fd_count=len(list(Path('/proc/self/fd').iterdir())))

    def save(self):
        with self.lock:
            events = list(self.events)
        requests = [e for e in events if e['event'] == 'request_end']
        snapshots = [e for e in events if e['event'] == 'snapshot_end']
        durations = sorted(e['duration_ms'] for e in requests)
        ticks = [e['gap_ms'] for e in events if e['event'] == 'plc_tick' and e['gap_ms'] is not None]
        summary = dict(case=self.case, request_count=len(requests),
                       failed_requests=[e for e in requests if not e['ok']],
                       max_request_ms=max(durations, default=0),
                       p99_request_ms=durations[int(.99 * (len(durations) - 1))] if durations else 0,
                       max_tick_gap_ms=max(ticks, default=0),
                       snapshot_failures=[e for e in snapshots if not e['ok']],
                       max_snapshot_ms=max((e['duration_ms'] for e in snapshots), default=0),
                       owner_violations=[e for e in events if e['event'] == 'owner_violation'])
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(summary=summary, events=events), indent=2, allow_nan=False) + '\n')
        temp.replace(self.path)
        return summary


class TracedClient(MontracClient):
    def __init__(self, *, timeline, **kwargs):
        self.timeline = timeline
        self.owner = get_ident()
        self.read_count = 0
        super().__init__(**kwargs)
        self.timeline.add('client_created', timeout=kwargs['timeout'], poll_s=kwargs['poll_s'],
                          stale_s=kwargs['stale_s'], sync_timeout=kwargs['sync_timeout'], retries=self.tcp.transaction.retries)
        self.tcp.transaction.trace_packet = self._packet

    def _packet(self, sending, data):
        self.timeline.add('client_packet', direction='TX' if sending else 'RX', size=len(data),
                          tid=int.from_bytes(data[:2], 'big') if len(data) >= 2 else None)
        return data

    def _measure(self, function, callback, **metadata):
        if get_ident() != self.owner:
            self.timeline.add('owner_violation', function=function, owner=self.owner)
            raise AssertionError('Accès client depuis un thread non propriétaire')
        begin = time.monotonic()
        self.timeline.add('request_start', function=function, **metadata)
        error = None
        try:
            return callback()
        except Exception as exc:
            error = error_chain(exc)
            raise
        finally:
            self.timeline.add('request_end', function=function, duration_ms=(time.monotonic() - begin) * 1000,
                              ok=error is None, error=error, **metadata)

    def read_registers(self, address, count):
        self.read_count += 1
        return self._measure(3, lambda: super(TracedClient, self).read_registers(address, count),
                             address=int(address), count=count)

    def read_snapshot(self, timeout=1.0):
        start, before, error = time.monotonic(), self.read_count, None
        try:
            return super().read_snapshot(timeout)
        except Exception as exc:
            error = error_chain(exc)
            raise
        finally:
            self.timeline.add('snapshot_end', ok=error is None, error=error, timeout=timeout,
                              duration_ms=(time.monotonic() - start) * 1000,
                              register_reads=self.read_count - before)

    def _write(self, address, values):
        return self._measure(16 if len(values) == 7 else 6,
                             lambda: super(TracedClient, self)._write(address, values),
                             address=int(address), count=len(values))

    def connect(self):
        self.timeline.add('connect_start')
        try:
            return super().connect()
        finally:
            self.timeline.add('connect_end', connected=self.tcp.connected)

    def disconnect(self):
        self.timeline.add('disconnect')
        return super().disconnect()


class TracedWorker(ModbusWorker):
    def __init__(self, settings, timeline):
        self.timeline = timeline
        super().__init__(settings, client_factory=lambda **kw: TracedClient(timeline=timeline, **kw))
        timeline.add('worker_settings', settings=asdict(settings))

    def _capture(self, **kwargs):
        super()._capture(**kwargs)
        view = self.view
        self.timeline.add('worker_view', connected=view.connected, available=view.available, live=view.live,
                          unresolved=view.unresolved, invalid=view.invalid,
                          age_ms=view.age() * 1000 if math.isfinite(view.age()) else None,
                          heartbeat=view.snapshot.heartbeat if view.snapshot else None,
                          snapshot_version=view.snapshot.version if view.snapshot else None,
                          outcome=view.status.outcome, phase=view.status.phase, reason=view.reason,
                          request_id=view.status.request_id,
                          command=asdict(view.status.command) if view.status.command else None)

    def submit(self, request_id, target):
        self.timeline.add('worker_submit', request_id=request_id, target=target)
        return super().submit(request_id, target)


class TracedServer(MockServer):
    def __init__(self, *, timeline, **kwargs):
        self.timeline = timeline
        super().__init__(**kwargs)

    async def start(self):
        await super().start()
        self.timeline.add('server_started', port=self.port, tick_s=self.tick_s, config=asdict(self.config))
        original = self.model.tick
        last = None
        def tick(*args, **kwargs):
            nonlocal last
            now = time.monotonic()
            gap = (now - last) * 1000 if last is not None else None
            last = now
            original(*args, **kwargs)
            self.timeline.add('plc_tick', gap_ms=gap, execution=self.model.execution.name,
                              heartbeat=self.model.heartbeat, maneuvers=self.model.maneuvers)
        self.model.tick = tick

    def _trace(self, sending, pdu):
        self.timeline.add('server_pdu', direction='TX' if sending else 'RX', tid=pdu.transaction_id,
                          function=pdu.function_code, address=getattr(pdu, 'address', None),
                          closing=self._stopping)
        return super()._trace(sending, pdu)
