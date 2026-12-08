"""Types métier et codec : aucune dépendance réseau ou ROS."""
from dataclasses import dataclass
from enum import IntEnum, IntFlag
import time

from .register_map import R, STATUS_WORDS, PROTOCOL_VERSION


class Direction(IntEnum):
    LEFT = 1
    RIGHT = 2


class Position(IntEnum):
    UNKNOWN = 0
    LEFT = 1
    RIGHT = 2
    MOVING = 3
    CONTRADICTORY = 4
    UNAVAILABLE = 5


class CommandType(IntEnum):
    SWITCH = 1
    STOP = 2


class Acceptance(IntEnum):
    NONE = 0
    ACCEPTED = 1
    REJECTED = 2


class Execution(IntEnum):
    IDLE = 0
    ACCEPTED = 1
    RUNNING = 2
    DONE = 3
    FAILED = 4
    REJECTED = 5

    @property
    def terminal(self):
        return self in (self.DONE, self.FAILED, self.REJECTED)


class Flags(IntFlag):
    READY = 1
    BUSY = 2
    FAULT = 4
    REMOTE = 8


class Error(IntEnum):
    NONE = 0
    UNKNOWN_COMMAND = 1
    UNKNOWN_EQUIPMENT = 2
    INVALID_TARGET = 3
    NOT_READY = 4
    BUSY = 5
    INTERLOCK_REFUSED = 6
    SENSOR_CONTRADICTION = 7
    EXECUTION_TIMEOUT = 8
    ID_CONFLICT = 9
    STALE_COMMAND = 10
    BOOT_MISMATCH = 11
    REMOTE_DISABLED = 12
    INTERNAL_FAULT = 13


class ProtocolError(RuntimeError):
    pass


class CommunicationError(RuntimeError):
    pass


class StaleData(CommunicationError):
    pass


class UncertainCommand(RuntimeError):
    """Le résultat est inconnu ; aucune répétition n'est permise."""


def u16(value: int) -> int:
    if type(value) is not int or not 0 <= value <= 0xFFFF:
        raise ValueError("Mot u16 invalide")
    return value


def encode_u32(value: int) -> list[int]:
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
        raise ValueError("Valeur u32 invalide")
    return [value >> 16, value & 0xFFFF]


def decode_u32(words) -> int:
    if len(words) != 2:
        raise ValueError("Un u32 occupe exactement deux mots")
    return (u16(words[0]) << 16) | u16(words[1])


@dataclass(frozen=True)
class Command:
    boot_id: int
    command_id: int
    command_type: int
    equipment_id: int
    target: int

    def encode(self) -> list[int]:
        return (encode_u32(self.boot_id) + encode_u32(self.command_id)
                + [u16(int(v)) for v in self.payload])

    @property
    def payload(self):
        return self.command_type, self.equipment_id, self.target

    @classmethod
    def decode(cls, words):
        if len(words) != 7:
            raise ValueError("Commande : sept mots requis")
        for word in words:
            u16(word)
        return cls(decode_u32(words[:2]), decode_u32(words[2:4]), *words[4:])


@dataclass(frozen=True)
class Snapshot:
    version: int
    protocol_version: int
    boot_id: int
    heartbeat: int
    flags: Flags
    consumed_commit: int
    ack_id: int
    acceptance: Acceptance
    execution: Execution
    command_error: Error
    plc_fault: Error
    positions: tuple[Position, ...]
    stop_applied: int
    stop_valid: int
    input_raw: int
    input_valid: int
    ack_payload: tuple[int, int, int]
    observed_at: float

    def matches(self, command: Command) -> bool:
        return (self.boot_id == command.boot_id and self.ack_id == command.command_id
                and self.ack_payload == command.payload)

    @classmethod
    def decode(cls, words, observed_at=None):
        if len(words) != STATUS_WORDS:
            raise ProtocolError("Instantané incomplet")
        try:
            for word in words:
                u16(word)
            def at(register):
                return words[int(register) - int(R.SNAPSHOT)]
            def pair(register):
                offset = int(register) - int(R.SNAPSHOT)
                return decode_u32(words[offset:offset + 2])
            if at(R.SNAPSHOT) % 2:
                raise ValueError("Instantané en cours de publication")
            if at(R.VERSION) != PROTOCOL_VERSION:
                raise ValueError("Version de protocole incompatible")
            if not pair(R.BOOT) or at(R.FLAGS) & ~15 or at(R.CONSUMED_COMMIT) not in (0, 1):
                raise ValueError("Métadonnées invalides")
            if (at(R.STOP_APPLIED) | at(R.STOP_VALID)) & ~0x3FF:
                raise ValueError("Bits stops réservés")
            if (pair(R.INPUT_RAW) | pair(R.INPUT_VALID)) >> 26:
                raise ValueError("Bits entrées réservés")
            result = cls(
                at(R.SNAPSHOT), at(R.VERSION), pair(R.BOOT), at(R.HEARTBEAT),
                Flags(at(R.FLAGS)), at(R.CONSUMED_COMMIT), pair(R.ACK_ID),
                Acceptance(at(R.ACCEPTANCE)), Execution(at(R.EXECUTION)),
                Error(at(R.COMMAND_ERROR)), Error(at(R.PLC_FAULT)),
                tuple(Position(at(r)) for r in (R.A1, R.A2, R.A11, R.A12)),
                at(R.STOP_APPLIED), at(R.STOP_VALID), pair(R.INPUT_RAW), pair(R.INPUT_VALID),
                (at(R.ACK_TYPE), at(R.ACK_EQUIPMENT), at(R.ACK_TARGET)),
                time.monotonic() if observed_at is None else observed_at,
            )
            expected_acceptance = {
                Execution.IDLE: Acceptance.NONE, Execution.ACCEPTED: Acceptance.ACCEPTED,
                Execution.RUNNING: Acceptance.ACCEPTED, Execution.DONE: Acceptance.ACCEPTED,
                Execution.FAILED: Acceptance.ACCEPTED, Execution.REJECTED: Acceptance.REJECTED,
            }
            if result.acceptance != expected_acceptance[result.execution]:
                raise ValueError("Acceptation et exécution contradictoires")
            if (result.ack_id == 0) != (result.execution == Execution.IDLE):
                raise ValueError("Identité et état contradictoires")
            return result
        except (ValueError, TypeError) as exc:
            raise ProtocolError(str(exc)) from exc
