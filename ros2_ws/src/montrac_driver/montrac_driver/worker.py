"""Un propriétaire unique du client et de SQLite ; aucune dépendance à rclpy."""
from concurrent.futures import Future
from dataclasses import dataclass, field, replace
import math
from queue import Empty, Full, Queue
import sqlite3
from threading import Event, Lock, Thread
import time

from montrac_modbus.client import MontracClient
from montrac_modbus.journal import JournalError
from montrac_modbus.protocol import (Command, CommunicationError, Execution, Flags,
                                    Position, ProtocolError, Snapshot, UncertainCommand)

from .settings import Settings


@dataclass(frozen=True)
class Status:
    request_id: str = ""
    command: Command | None = None
    target: int = 0
    acceptance: str = "ACCEPTANCE_UNKNOWN"
    phase: str = "NO_PHASE"
    outcome: str = "OUTCOME_UNKNOWN"
    evidence: str = "NO_EVIDENCE"
    plc_error: int = 0
    driver_error: str = "NO_ERROR"
    unresolved: bool = False
    observation_fresh: bool = False
    observed_at: float = 0.0
    position: Position = Position.UNKNOWN
    detail: str = "Aucune commande ROS suivie"


@dataclass(frozen=True)
class View:
    snapshot: Snapshot | None = None
    connected: bool = False
    live: bool = False
    available: bool = False
    unresolved: bool = False
    invalid: bool = False
    age_at_update: float = math.inf
    updated_at: float = field(default_factory=time.monotonic)
    reason: str = "Synchronisation initiale"
    status: Status = field(default_factory=Status)

    def age(self, now=None):
        return self.age_at_update + max(0.0, (time.monotonic() if now is None else now) - self.updated_at)

    def fresh(self, stale_timeout):
        return self.snapshot is not None and self.connected and self.live and not self.invalid and self.age() <= stale_timeout


@dataclass
class Ticket:
    request_id: str
    target: int
    result: Future = field(default_factory=Future)
    feedback: Queue = field(default_factory=lambda: Queue(maxsize=32))
    submission_started: bool = False


class WorkerStopping(RuntimeError):
    pass


def status_from_snapshot(snapshot, request_id, command):
    """Adaptation métier, sans interpréter de registre ou réexécuter le protocole."""
    execution = snapshot.execution
    return Status(
        request_id=request_id, command=command, target=command.target,
        acceptance={"NONE": "ACCEPTANCE_UNKNOWN", "ACCEPTED": "PLC_ACCEPTED",
                    "REJECTED": "PLC_REJECTED"}[snapshot.acceptance.name],
        phase={Execution.IDLE: "NO_PHASE", Execution.ACCEPTED: "ACCEPTED",
               Execution.RUNNING: "EXECUTING"}.get(execution, "NO_PHASE"),
        outcome={Execution.IDLE: "OUTCOME_UNKNOWN", Execution.ACCEPTED: "OUTCOME_UNKNOWN",
                 Execution.RUNNING: "RUNNING", Execution.DONE: "COMPLETED",
                 Execution.FAILED: "PLC_FAILED", Execution.REJECTED: "REJECTED"}[execution],
        evidence="POSITION_DETECTED" if execution == Execution.DONE else "NO_EVIDENCE",
        plc_error=int(snapshot.command_error), unresolved=not execution.terminal,
        observation_fresh=True, observed_at=snapshot.observed_at, position=snapshot.positions[0],
        detail="Exécution simulée terminée ; verrouillage physique non confirmé" if execution == Execution.DONE
               else f"Automate fictif : {execution.name}",
    )


class ModbusWorker:
    def __init__(self, settings: Settings, client_factory=MontracClient):
        self.settings = settings
        self.client_factory = client_factory
        self._lock = Lock()
        self._view = View()
        self._jobs = Queue(maxsize=1)
        self._job_active = False
        self._stop = Event()
        self._thread = Thread(target=self._run, name="montrac-modbus-worker", daemon=False)
        self._client = None  # Accessible exclusivement depuis _run et ses appels.
        self._fatal_uncertainty = False

    @property
    def view(self):
        with self._lock:
            return self._view

    def start(self):
        self._thread.start()

    def submit(self, request_id, target):
        ticket = Ticket(request_id, target)
        with self._lock:
            if self._job_active or self._stop.is_set():
                raise RuntimeError("Worker occupé ou arrêté")
            self._job_active = True
            self._view = replace(self._view, available=False)
        self._jobs.put_nowait(ticket)
        return ticket

    def _capture(self, *, snapshot=None, status=None, reason="", invalid=False):
        client = self._client
        # SQLite et toutes les propriétés du client sont lus dans le worker.
        pending = client.pending if client else None
        connected = bool(client and client.tcp.connected)
        live = bool(client and not client.stale)
        age = client.data_age if client else math.inf
        snapshot = snapshot or (client.last_snapshot if client else None)
        with self._lock:
            current = status or self._view.status
            ready_flags = Flags.READY | Flags.REMOTE
            available = bool(snapshot and connected and live and not invalid and not pending and not self._fatal_uncertainty
                             and not self._job_active and snapshot.flags & ready_flags == ready_flags
                             and not snapshot.flags & (Flags.BUSY | Flags.FAULT))
            self._view = View(snapshot, connected, live, available, bool(pending) or self._fatal_uncertainty, invalid,
                              age, time.monotonic(), reason or ("Prêt" if available else "Commande ou automate indisponible"),
                              current)

    def _emit(self, ticket, status, snapshot=None):
        self._capture(snapshot=snapshot, status=status, reason=status.detail)
        try:
            ticket.feedback.put_nowait(status)
        except Full:
            ticket.feedback.get_nowait()
            ticket.feedback.put_nowait(status)

    def _progress(self, ticket, command, snapshot):
        status = status_from_snapshot(snapshot, ticket.request_id, command)
        self._emit(ticket, status, snapshot)
        if self._stop.is_set() and not snapshot.execution.terminal:
            raise WorkerStopping("Arrêt du driver, aucune interruption physique envoyée")

    def _job(self, ticket):
        command = None
        initial = Status(request_id=ticket.request_id, target=ticket.target, phase="WAITING_ACK",
                         observed_at=time.monotonic(), detail="Objectif ROS accepté ; acceptation PLC inconnue")
        self._emit(ticket, initial)
        try:
            if self._stop.is_set():
                raise WorkerStopping("Arrêt avant transmission")
            ticket.submission_started = True
            command = self._client.submit(ticket.target, request_id=ticket.request_id)
            self._emit(ticket, replace(initial, command=command, detail="Requête Modbus transmise ; ACK PLC attendu"))
            callback = lambda snapshot: self._progress(ticket, command, snapshot)
            self._client.wait_ack(command, timeout=self.settings.ack_timeout, progress=callback)
            final = self._client.wait_result(command, timeout=self.settings.command_timeout, progress=callback)
            status = status_from_snapshot(final, ticket.request_id, command)
        except Exception as exc:
            # Lire le journal existant ; aucune nouvelle logique d'allocation ou de rejeu.
            record = self._client.journal.lookup(ticket.request_id)
            pending = self._client.pending
            if record:
                command = record["command"]
            uncertain = bool(pending) or isinstance(exc, UncertainCommand)
            error = ("SHUTDOWN" if isinstance(exc, WorkerStopping) else
                     "JOURNAL_ERROR" if isinstance(exc, (JournalError, sqlite3.Error)) else
                     "PROTOCOL_ERROR" if isinstance(exc, ProtocolError) else
                     "TRANSPORT_ERROR" if isinstance(exc, CommunicationError) else "INTERNAL_ERROR")
            status = replace(self.view.status, command=command,
                             outcome="INDETERMINATE" if uncertain else "NOT_SENT", phase="RECONCILING" if uncertain else "NO_PHASE",
                             unresolved=uncertain, driver_error=error, observation_fresh=False,
                             detail=str(exc), observed_at=time.monotonic())
        self._emit(ticket, status)
        ticket.result.set_result(status)

    def _poll(self):
        previous = self._client.pending
        snapshot = self._client.reconcile(timeout=min(2.0, self.settings.ack_timeout))
        status = self.view.status
        if previous and snapshot.matches(previous["command"]):
            status = status_from_snapshot(snapshot, previous["request_id"], previous["command"])
            if snapshot.execution.terminal:
                self._fatal_uncertainty = False
        elif status.command and snapshot.matches(status.command) and status.outcome != "NOT_SENT":
            status = status_from_snapshot(snapshot, status.request_id, status.command)
        self._capture(snapshot=snapshot, status=status)

    def _run(self):
        try:
            while not self._stop.is_set():
                ticket = None
                try:
                    try:
                        ticket = self._jobs.get_nowait()
                    except Empty:
                        pass
                    if self._client is None:
                        self._client = self.client_factory(
                            host=self.settings.ip_address, port=self.settings.port,
                            journal_path=self.settings.journal_path, initialize=False,
                            timeout=self.settings.communication_timeout, poll_s=min(.02, 1 / self.settings.publication_hz),
                            stale_s=self.settings.stale_timeout, sync_timeout=min(2.0, self.settings.ack_timeout),
                        )
                    if not self._client.tcp.connected:
                        self._client.connect()
                    if ticket:
                        try:
                            self._job(ticket)
                        finally:
                            with self._lock:
                                self._job_active = False
                    self._poll()
                except Exception as exc:
                    # Toute erreur de suivi rend la disponibilité négative ; jamais de soumission ici.
                    try:
                        pending = self._client.pending if self._client else None
                        status = self.view.status
                        if pending:
                            status = replace(status, request_id=pending["request_id"], command=pending["command"],
                                             target=pending["command"].target, unresolved=True,
                                             phase="RECONCILING", outcome="INDETERMINATE", observation_fresh=False,
                                             detail=str(exc))
                        self._capture(status=status, reason=str(exc), invalid=isinstance(exc, (ProtocolError, JournalError, sqlite3.Error)))
                        with self._lock:
                            self._view = replace(self._view, available=False, reason=str(exc))
                    except Exception:
                        with self._lock:
                            self._view = replace(self._view, available=False, invalid=True, reason=f"Journal/worker : {exc}")
                    if ticket and not ticket.result.done():
                        # Un échec de journal ne doit ni libérer une incertitude ni bloquer l'action ROS.
                        prior = self.view.status
                        uncertain = ticket.submission_started or prior.command is not None or self.view.unresolved
                        self._fatal_uncertainty = uncertain
                        result = replace(prior, request_id=ticket.request_id, target=ticket.target,
                                         outcome="INDETERMINATE" if uncertain else "NOT_SENT",
                                         unresolved=uncertain, observation_fresh=False,
                                         driver_error="JOURNAL_ERROR" if isinstance(exc, (JournalError, sqlite3.Error)) else "TRANSPORT_ERROR",
                                         detail=str(exc))
                        with self._lock:
                            self._view = replace(self._view, status=result, unresolved=uncertain, available=False)
                        ticket.result.set_result(result)
                    self._stop.wait(self.settings.reconnect_delay)
                finally:
                    if ticket:
                        with self._lock:
                            self._job_active = False
                self._stop.wait(1 / self.settings.publication_hz)
        finally:
            if self._client:
                self._client.close()
            with self._lock:
                self._view = replace(self._view, connected=False, live=False, available=False, reason="Worker arrêté")
            while True:
                try:
                    ticket = self._jobs.get_nowait()
                except Empty:
                    break
                if not ticket.result.done():
                    ticket.result.set_result(Status(request_id=ticket.request_id, target=ticket.target,
                                                    outcome="NOT_SENT", driver_error="SHUTDOWN", detail="Arrêt avant émission"))

    def stop(self):
        self._stop.set()
        if self._thread.ident is not None:
            bound = self.settings.command_timeout + self.settings.ack_timeout + 3 * self.settings.communication_timeout + 4
            self._thread.join(timeout=bound)
            if self._thread.is_alive():
                raise RuntimeError("Worker non arrêté dans la borne configurée")
