"""Automate abstrait A1, indépendant de PyModbus et du transport TCP."""
from dataclasses import dataclass
from threading import RLock
import time

from .protocol import (Acceptance, Command, CommandType, Direction, Error, Execution,
                       Flags, Position, encode_u32)
from .register_map import (BASE, REGISTER_COUNT, R, index, A1_INPUT_MASK,
                           A1_LEFT_BIT, A1_RIGHT_BIT, PROTOCOL_VERSION)


@dataclass(frozen=True)
class ModelConfig:
    initial: Direction = Direction.RIGHT
    movement_s: float = 0.5
    fault_timeout_s: float = 1.0
    fault: bool = False

    def __post_init__(self):
        Direction(self.initial)
        if self.movement_s <= 0 or self.fault_timeout_s <= 0:
            raise ValueError("Durées strictement positives requises")


class MockPLC:
    def __init__(self, boot_id, config=None):
        if not 1 <= boot_id <= 0xFFFFFFFF:
            raise ValueError("Époque non nulle requise")
        self.config = config or ModelConfig()
        self.boot_id = boot_id
        self.lock = RLock()
        self.registers = [0] * REGISTER_COUNT
        self.position = Position(self.config.initial)
        self.command = None
        self.last_consumed_id = 0
        self.consumed_payload = None
        self.execution = Execution.IDLE
        self.acceptance = Acceptance.NONE
        self.command_error = Error.NONE
        self.plc_fault = Error.NONE
        self.consumed_commit = 0
        self.heartbeat = 0
        self.ready = True
        self.remote = True
        self.frozen = False
        self.phase = "IDLE"
        self.phase_history = []
        self.maneuvers = 0
        self.started_at = None
        self._commit_was_busy = False
        self._publish()

    @property
    def busy(self):
        return self.execution in (Execution.ACCEPTED, Execution.RUNNING)

    def _put(self, register, value):
        self.registers[index(register)] = int(value)

    def _pair(self, register, value):
        offset = index(register)
        self.registers[offset:offset + 2] = encode_u32(value)

    def _publish(self):
        # Les accès transport prennent le même verrou ; aucune copie partielle.
        version = (self.registers[index(R.SNAPSHOT)] + 1) & 0xFFFF
        self._put(R.SNAPSHOT, version)
        self._put(R.VERSION, PROTOCOL_VERSION)
        self._pair(R.BOOT, self.boot_id)
        self._put(R.HEARTBEAT, self.heartbeat)
        flags = ((Flags.READY if self.ready else 0) | (Flags.REMOTE if self.remote else 0)
                 | (Flags.BUSY if self.busy else 0)
                 | (Flags.FAULT if self.plc_fault or self.command_error else 0))
        self._put(R.FLAGS, flags)
        self._put(R.CONSUMED_COMMIT, self.consumed_commit)
        self._pair(R.ACK_ID, self.command.command_id if self.command else 0)
        self._put(R.ACCEPTANCE, self.acceptance)
        self._put(R.EXECUTION, self.execution)
        self._put(R.COMMAND_ERROR, self.command_error)
        self._put(R.PLC_FAULT, self.plc_fault)
        self._put(R.A1, self.position)
        for register in (R.A2, R.A11, R.A12):
            self._put(register, Position.UNAVAILABLE)
        self._put(R.STOP_APPLIED, 0)
        self._put(R.STOP_VALID, 0)
        raw = ((1 << A1_LEFT_BIT) if self.position == Position.LEFT else
               (1 << A1_RIGHT_BIT) if self.position == Position.RIGHT else 0)
        self._pair(R.INPUT_RAW, raw)
        self._pair(R.INPUT_VALID, A1_INPUT_MASK)
        payload = self.command.payload if self.command else (0, 0, 0)
        for register, value in zip((R.ACK_TYPE, R.ACK_EQUIPMENT, R.ACK_TARGET), payload):
            self._put(register, value)
        self._put(R.SNAPSHOT, (version + 1) & 0xFFFF)

    def read(self, address, count):
        with self.lock:
            if count <= 0 or address < BASE or address + count > BASE + REGISTER_COUNT:
                raise ValueError("Lecture hors cartographie")
            return list(self.registers[address - BASE:address - BASE + count])

    def prepare(self, words):
        command = Command.decode(words)
        with self.lock:
            # Préparer ne constitue jamais un ordre, même pendant une séquence.
            self.registers[:7] = command.encode()

    def commit(self, value):
        if value not in (0, 1):
            raise ValueError("Commit : bascule 0/1 requise")
        with self.lock:
            if value != self.consumed_commit:
                self._commit_was_busy = self.busy
            self._put(R.COMMIT, value)

    def _consume(self):
        commit = self.registers[index(R.COMMIT)]
        if commit == self.consumed_commit:
            return
        self.consumed_commit = commit
        incoming = Command.decode(self.registers[:7])
        if incoming.boot_id != self.boot_id:
            self.plc_fault = Error.BOOT_MISMATCH
            return  # Ne pas polluer les IDs de la nouvelle époque.
        if not incoming.command_id:
            self.plc_fault = Error.STALE_COMMAND
            return
        if self.command and incoming.command_id == self.command.command_id:
            if incoming.payload != self.command.payload:
                self.plc_fault = Error.ID_CONFLICT
            return
        if incoming.command_id == self.last_consumed_id:
            if incoming.payload != self.consumed_payload:
                self.plc_fault = Error.ID_CONFLICT
            return
        if incoming.command_id <= self.last_consumed_id:
            self.plc_fault = Error.STALE_COMMAND
            return
        self.last_consumed_id = incoming.command_id
        self.consumed_payload = incoming.payload
        if self.busy or self._commit_was_busy:
            self.plc_fault = Error.BUSY
            return  # Consommé définitivement, aucun écrasement du résultat actif.
        self.command = incoming
        error = Error.NONE
        if incoming.command_type != CommandType.SWITCH:
            error = Error.UNKNOWN_COMMAND
        elif incoming.equipment_id != 1:
            error = Error.UNKNOWN_EQUIPMENT
        elif incoming.target not in (Direction.LEFT, Direction.RIGHT):
            error = Error.INVALID_TARGET
        elif not self.ready:
            error = Error.NOT_READY
        elif not self.remote:
            error = Error.REMOTE_DISABLED
        elif self.plc_fault or self.command_error:
            error = Error.NOT_READY
        self.command_error = error
        self.acceptance = Acceptance.REJECTED if error else Acceptance.ACCEPTED
        self.execution = Execution.REJECTED if error else Execution.ACCEPTED
        self.phase = "IDLE" if error else "ACCEPTED"

    def tick(self, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            if self.frozen:
                return
            self.heartbeat = (self.heartbeat + 1) & 0xFFFF
            # Avancer l'ordre actif avant de prendre en compte une autre boîte.
            if self.execution == Execution.ACCEPTED:
                if self.position == self.command.target:
                    self.execution = Execution.DONE
                    self.phase = "DONE_ALREADY_SATISFIED"
                else:
                    self.execution = Execution.RUNNING
                    self.position = Position.MOVING
                    self.started_at = now
                    self.maneuvers += 1
                    self.phase = "UNLOCKING_SIMULATED"
                    self.phase_history.append(self.phase)
            elif self.execution == Execution.RUNNING:
                elapsed = now - self.started_at
                duration = self.config.fault_timeout_s if self.config.fault else self.config.movement_s
                if elapsed >= duration:
                    self.execution = Execution.FAILED if self.config.fault else Execution.DONE
                    self.command_error = Error.EXECUTION_TIMEOUT if self.config.fault else Error.NONE
                    self.position = Position.UNKNOWN if self.config.fault else Position(self.command.target)
                    self.phase = "FAILED" if self.config.fault else "DONE"
                    self.phase_history.append(self.phase)
                else:
                    self.phase = ("UNLOCKING_SIMULATED" if elapsed < duration / 3 else
                                  "ROTATING_SIMULATED" if elapsed < 2 * duration / 3 else
                                  "LOCKING_SIMULATED")
                    if not self.phase_history or self.phase_history[-1] != self.phase:
                        self.phase_history.append(self.phase)
            self._consume()
            self._publish()

    def instrumentation(self):
        with self.lock:
            return {"boot_id": self.boot_id, "maneuvers": self.maneuvers,
                    "phase": self.phase, "phase_history": list(self.phase_history),
                    "last_consumed_id": self.last_consumed_id}
