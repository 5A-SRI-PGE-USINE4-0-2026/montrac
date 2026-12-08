"""Source unique des 34 offsets PDU du profil provisoire v2."""
from enum import IntEnum

BASE = 1000
REGISTER_COUNT = 34
COMMAND_WORDS = 7
STATUS_WORDS = 26
PROTOCOL_VERSION = 2
DEVICE_ID = 1
INPUT_LABELS = (
    "CP9", "PS21", "PS22", "PS24", "PS23", "D11D", "D11G", "PS20",
    "CPI1", "CPI2", "D12D", "D12G", "CP10", "S1", "PS2", "PS3",
    "PS5", "PS4", "D1D", "D1G", "CP1", "CPI7", "CPI8", "D2D", "D2G", "CP2",
)
A1_RIGHT_BIT = INPUT_LABELS.index("D1D")
A1_LEFT_BIT = INPUT_LABELS.index("D1G")
A1_INPUT_MASK = (1 << A1_RIGHT_BIT) | (1 << A1_LEFT_BIT)


class R(IntEnum):
    EXPECTED_BOOT = 1000
    COMMAND_ID = 1002
    COMMAND_TYPE = 1004
    EQUIPMENT = 1005
    TARGET = 1006
    COMMIT = 1007
    SNAPSHOT = 1008
    VERSION = 1009
    BOOT = 1010
    HEARTBEAT = 1012
    FLAGS = 1013
    CONSUMED_COMMIT = 1014
    ACK_ID = 1015
    ACCEPTANCE = 1017
    EXECUTION = 1018
    COMMAND_ERROR = 1019
    PLC_FAULT = 1020
    A1 = 1021
    A2 = 1022
    A11 = 1023
    A12 = 1024
    STOP_APPLIED = 1025
    STOP_VALID = 1026
    INPUT_RAW = 1027
    INPUT_VALID = 1029
    ACK_TYPE = 1031
    ACK_EQUIPMENT = 1032
    ACK_TARGET = 1033


def index(address: int) -> int:
    if not BASE <= address < BASE + REGISTER_COUNT:
        raise ValueError("Adresse hors cartographie")
    return address - BASE
