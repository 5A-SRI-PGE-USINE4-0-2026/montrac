"""Transport PyModbus du modèle fictif ; écoute strictement loopback."""
import asyncio
from contextlib import suppress
import json
from pathlib import Path
import time

from pymodbus.constants import ExcCodes
from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice

from .journal import BootCounter
from .endpoint import local_endpoint
from .model import MockPLC, ModelConfig
from .protocol import Execution
from .register_map import BASE, REGISTER_COUNT, R, COMMAND_WORDS, DEVICE_ID


class MockServer:
    def __init__(self, *, host="127.0.0.1", port=15020, state_path=".runtime/plc.sqlite3",
                 initialize=False, config=None, tick_s=0.1, drop_commit_response=False,
                 disconnect_s=0, trace_path=None, stats_path=None):
        self.host, self.port = local_endpoint(host, port, allow_ephemeral=True)
        if tick_s <= 0 or tick_s > 0.1 or disconnect_s < 0:
            raise ValueError("Cycle : 0 < durée <= 0,1 s ; coupure >= 0")
        self.state_path = state_path
        self.initialize = initialize
        self.config = config or ModelConfig()
        self.tick_s = tick_s
        self.drop_commit_response = drop_commit_response
        self.disconnect_s = disconnect_s
        self.trace_path = Path(trace_path) if trace_path else None
        self.stats_path = Path(stats_path) if stats_path else None
        self.requests = []
        self.model = None
        self.server = None
        self.counter = None
        self.tick_task = None
        self.network_task = None
        self._disconnected_once = False
        self._stopping = False

    def _trace(self, sending, pdu):
        event = {"time": time.monotonic(), "direction": "TX" if sending else "RX",
                 "function": pdu.function_code, "address": getattr(pdu, "address", None),
                 "count": getattr(pdu, "count", None), "registers": getattr(pdu, "registers", None)}
        if not sending:
            self.requests.append(event)
        if self.trace_path:
            self.trace_path.parent.mkdir(parents=True, exist_ok=True)
            with self.trace_path.open("a") as stream:
                stream.write(json.dumps(event) + "\n")
        return pdu

    async def _access(self, function, start, address, count, current, values):
        if values is not None:
            if function == 16 and address == BASE and count == COMMAND_WORDS:
                self.model.prepare(values)
            elif function == 6 and address == R.COMMIT and count == 1:
                if values[0] not in (0, 1):
                    return ExcCodes.ILLEGAL_VALUE
                self.model.commit(values[0])
                if self.drop_commit_response:
                    self.drop_commit_response = False
                    # Appliquer la publication puis fermer avant toute réponse FC06.
                    self.model.tick()
                    self._close_connections()
            else:
                return ExcCodes.ILLEGAL_ADDRESS
        elif function not in (3, 6, 16):
            return ExcCodes.ILLEGAL_FUNCTION
        registers = self.model.read(BASE, REGISTER_COUNT)
        offset = BASE - start
        current[offset:offset + REGISTER_COUNT] = registers
        return None

    def _close_connections(self):
        if self.server:
            for connection in list(self.server.active_connections.values()):
                connection.close()

    async def _listen(self):
        device = SimDevice(
            id=DEVICE_ID,
            simdata=SimData(address=BASE, values=[0] * REGISTER_COUNT, datatype=DataType.REGISTERS),
            action=self._access,
        )
        self.server = ModbusTcpServer(device, address=(self.host, self.port), trace_pdu=self._trace)
        await self.server.serve_forever(background=True)
        self.port = self.server.transport.sockets[0].getsockname()[1]

    async def start(self):
        try:
            self.counter = BootCounter(self.state_path, initialize=self.initialize)
            self.model = MockPLC(self.counter.next_boot(), self.config)
            await self._listen()
            self.tick_task = asyncio.create_task(self._ticks())
        except BaseException:
            await self.stop()
            raise

    def _stats(self):
        if self.stats_path:
            self.stats_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.stats_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.model.instrumentation(), indent=2) + "\n")
            temporary.replace(self.stats_path)

    async def _ticks(self):
        while True:
            self.model.tick()
            self._stats()
            if (self.disconnect_s and not self._disconnected_once
                    and self.model.execution == Execution.RUNNING):
                self._disconnected_once = True
                self.network_task = asyncio.create_task(self.pause_network(self.disconnect_s))
            await asyncio.sleep(self.tick_s)

    async def pause_network(self, duration):
        """Injection de panne hors du protocole public ; le modèle continue."""
        if duration <= 0:
            raise ValueError("Durée de coupure positive requise")
        await self.server.shutdown()
        await asyncio.sleep(duration)
        if not self._stopping:
            await self._listen()

    async def stop(self):
        self._stopping = True
        for task in (self.tick_task, self.network_task):
            if task:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
        if self.server:
            await self.server.shutdown()
        if self.model:
            self._stats()
        if self.counter:
            self.counter.close()

    async def run(self):
        await self.start()
        print(f"Mock PLC listening on {self.host}:{self.port}; boot_id={self.model.boot_id}", flush=True)
        try:
            await asyncio.Event().wait()
        finally:
            await self.stop()
