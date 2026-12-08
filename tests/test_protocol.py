import pytest

from montrac_modbus.endpoint import local_endpoint
from montrac_modbus.model import MockPLC
from montrac_modbus.protocol import Command, ProtocolError, Snapshot, decode_u32, encode_u32
from montrac_modbus.register_map import BASE, REGISTER_COUNT, R, STATUS_WORDS


@pytest.mark.parametrize("value,words", [(0, [0, 0]), (0x12345678, [0x1234, 0x5678]),
                                       (0xFFFFFFFF, [0xFFFF, 0xFFFF]), (1 << 25, [512, 0])])
def test_u32_order(value, words):
    assert encode_u32(value) == words
    assert decode_u32(words) == value


@pytest.mark.parametrize("value", [-1, 1 << 32, True, 1.2])
def test_invalid_u32(value):
    with pytest.raises(ValueError):
        encode_u32(value)


def test_command_codec():
    command = Command(0x12345678, 0xABCDEF01, 1, 1, 2)
    assert command.encode() == [0x1234, 0x5678, 0xABCD, 0xEF01, 1, 1, 2]
    assert Command.decode(command.encode()) == command
    with pytest.raises(ValueError):
        Command.decode([1] * 6)
    with pytest.raises(ValueError):
        decode_u32([1])


def test_snapshot_initial_unavailable_devices():
    model = MockPLC(1)
    assert len(model.read(BASE, REGISTER_COUNT)) == 34
    snapshot = Snapshot.decode(model.read(R.SNAPSHOT, STATUS_WORDS))
    assert tuple(int(p) for p in snapshot.positions) == (2, 5, 5, 5)
    assert snapshot.input_raw == 1 << 18
    assert snapshot.input_valid == (1 << 18) | (1 << 19)
    assert snapshot.stop_valid == 0


@pytest.mark.parametrize("register,value", [(R.SNAPSHOT, 1), (R.VERSION, 99), (R.A1, 99),
                                           (R.FLAGS, 16), (R.CONSUMED_COMMIT, 2),
                                           (R.STOP_VALID, 1024), (R.INPUT_VALID, 0xFFFF),
                                           (R.ACCEPTANCE, 1)])
def test_snapshot_rejects_bad_data(register, value):
    words = MockPLC(1).read(R.SNAPSHOT, STATUS_WORDS)
    words[register - R.SNAPSHOT] = value
    with pytest.raises(ProtocolError):
        Snapshot.decode(words)


def test_snapshot_rejects_short_data():
    with pytest.raises(ProtocolError):
        Snapshot.decode([0] * 25)


@pytest.mark.parametrize("host,port", [("0.0.0.0", 15020), ("::", 15020),
                                     ("10.100.12.122", 502), ("localhost", 15020),
                                     ("127.0.0.1", 502), ("127.0.0.1", 65536)])
def test_endpoint_rejects_unsafe_destination(host, port):
    with pytest.raises(ValueError):
        local_endpoint(host, port)
