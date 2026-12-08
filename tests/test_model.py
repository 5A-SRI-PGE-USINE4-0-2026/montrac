import pytest

from montrac_modbus.model import MockPLC, ModelConfig
from montrac_modbus.protocol import (Acceptance, Command, Error, Execution, Position, Snapshot)
from montrac_modbus.register_map import R, STATUS_WORDS


def snap(model):
    return Snapshot.decode(model.read(R.SNAPSHOT, STATUS_WORDS))


def publish(model, command):
    model.prepare(command.encode())
    model.commit(1 - model.consumed_commit)


def test_prepare_without_commit_does_nothing():
    model = MockPLC(1)
    model.prepare(Command(1, 1, 1, 1, 1).encode())
    model.tick(0)
    assert snap(model).ack_id == 0
    assert model.maneuvers == 0


def test_full_abstract_sequence_and_position():
    model = MockPLC(1, ModelConfig(movement_s=.3))
    publish(model, Command(1, 1, 1, 1, 1))
    model.tick(0)
    assert snap(model).execution == Execution.ACCEPTED
    model.tick(.1)
    assert snap(model).execution == Execution.RUNNING
    assert snap(model).positions[0] == Position.MOVING
    model.tick(.21)
    model.tick(.32)
    model.tick(.41)
    assert snap(model).execution == Execution.DONE
    assert snap(model).positions[0] == Position.LEFT
    assert model.maneuvers == 1
    assert model.phase_history == ["UNLOCKING_SIMULATED", "ROTATING_SIMULATED", "LOCKING_SIMULATED", "DONE"]


def test_already_satisfied_no_rotation():
    model = MockPLC(1)
    publish(model, Command(1, 1, 1, 1, 2))
    model.tick(0)
    model.tick(.1)
    assert snap(model).execution == Execution.DONE
    assert model.maneuvers == 0


@pytest.mark.parametrize("command,error", [(Command(1, 1, 1, 1, 3), Error.INVALID_TARGET),
                                          (Command(1, 1, 1, 2, 1), Error.UNKNOWN_EQUIPMENT),
                                          (Command(1, 1, 2, 1, 0), Error.UNKNOWN_COMMAND)])
def test_refusal(command, error):
    model = MockPLC(1)
    publish(model, command)
    model.tick(0)
    assert snap(model).acceptance == Acceptance.REJECTED
    assert snap(model).execution == Execution.REJECTED
    assert snap(model).command_error == error
    assert model.last_consumed_id == 1
    assert model.maneuvers == 0


def test_duplicate_during_and_after_execution():
    model = MockPLC(1)
    command = Command(1, 1, 1, 1, 1)
    publish(model, command)
    model.tick(0)
    model.tick(.1)
    publish(model, command)
    model.tick(.2)
    model.tick(1)
    publish(model, command)
    model.tick(1.1)
    assert snap(model).execution == Execution.DONE
    assert model.maneuvers == 1


def test_busy_request_discarded_even_when_active_finishes_same_tick():
    model = MockPLC(1)
    publish(model, Command(1, 1, 1, 1, 1))
    model.tick(0)
    model.tick(.1)
    rejected = Command(1, 2, 1, 1, 2)
    publish(model, rejected)
    model.tick(1)
    assert snap(model).ack_id == 1
    assert snap(model).execution == Execution.DONE
    assert snap(model).plc_fault == Error.BUSY
    assert model.last_consumed_id == 2
    publish(model, rejected)
    model.tick(2)
    assert snap(model).ack_id == 1
    assert model.maneuvers == 1


def test_id_conflict_does_not_overwrite_result():
    model = MockPLC(1)
    publish(model, Command(1, 1, 1, 1, 1))
    model.tick(0)
    publish(model, Command(1, 1, 1, 1, 2))
    model.tick(.1)
    assert snap(model).ack_payload == (1, 1, 1)
    assert snap(model).plc_fault == Error.ID_CONFLICT


def test_fault_has_no_fabricated_final_position():
    model = MockPLC(1, ModelConfig(fault=True, fault_timeout_s=.1))
    publish(model, Command(1, 1, 1, 1, 1))
    model.tick(0)
    model.tick(.1)
    model.tick(.3)
    assert snap(model).execution == Execution.FAILED
    assert snap(model).command_error == Error.EXECUTION_TIMEOUT
    assert snap(model).positions[0] == Position.UNKNOWN


def test_old_epoch_does_not_pollute_ids_or_move():
    model = MockPLC(2)
    publish(model, Command(1, 100, 1, 1, 1))
    model.tick(0)
    assert snap(model).plc_fault == Error.BOOT_MISMATCH
    assert snap(model).ack_id == 0
    assert model.last_consumed_id == 0
    assert model.maneuvers == 0


def test_heartbeat_and_version_wrap_without_torn_snapshot():
    model = MockPLC(1)
    model.heartbeat = 65535
    model.registers[R.SNAPSHOT - 1000] = 65534
    model.tick(0)
    assert snap(model).heartbeat == 0
    assert snap(model).version == 0


def test_frozen_model_does_not_refresh_data():
    model = MockPLC(1)
    before = snap(model)
    model.frozen = True
    model.tick(100)
    after = snap(model)
    assert before.heartbeat == after.heartbeat
    assert before.version == after.version
