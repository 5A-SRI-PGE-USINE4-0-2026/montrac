"""Intégration : toutes les requêtes traversent de vraies sockets TCP locales."""
import asyncio
import time
from uuid import uuid4

import pytest
from pymodbus.client import ModbusTcpClient

from montrac_modbus.client import MontracClient
from montrac_modbus.journal import JournalError
from montrac_modbus.model import ModelConfig
from montrac_modbus.protocol import (Acceptance, Command, CommunicationError, Direction, Error,
                                    Execution, Position, ProtocolError, StaleData, UncertainCommand)
from montrac_modbus.register_map import BASE, R


def eventually(predicate, timeout=1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(.005)
    raise AssertionError("Condition non satisfaite dans le délai")


def writes(server):
    return [r for r in server.server.requests if r["function"] in (6, 16)]


def raw_publish(server, command):
    with ModbusTcpClient("127.0.0.1", port=server.server.port, timeout=.1, retries=0) as raw:
        assert not raw.write_registers(BASE, command.encode(), device_id=1).isError()
        before = raw.read_holding_registers(R.CONSUMED_COMMIT, count=1, device_id=1)
        assert not before.isError()
        assert not raw.write_register(R.COMMIT, 1 - before.registers[0], device_id=1).isError()
    eventually(lambda: server.server.model.consumed_commit != before.registers[0])


def terminal(client, command):
    ack = client.wait_ack(command, timeout=.5)
    assert ack.acceptance != Acceptance.NONE
    return client.wait_result(command, timeout=.6)


def test_connection_initial_state(client, server):
    snapshot = client.read_snapshot()
    assert snapshot.protocol_version == 2
    assert snapshot.boot_id == 1
    assert snapshot.positions == (Position.RIGHT, Position.UNAVAILABLE, Position.UNAVAILABLE, Position.UNAVAILABLE)
    assert snapshot.stop_valid == 0
    assert snapshot.input_valid == (1 << 18) | (1 << 19)
    assert client.tcp.transaction.retries == 0


def test_left_then_right(client, server):
    for target in (Direction.LEFT, Direction.RIGHT):
        seen = []
        command = client.submit(target)
        client.wait_ack(command, timeout=.5, progress=lambda s: seen.append(s.execution))
        result = client.wait_result(command, timeout=.6, progress=lambda s: seen.append(s.execution))
        assert result.positions[0] == target
        assert result.execution == Execution.DONE
        assert Execution.RUNNING in seen
        assert client.pending is None
    assert server.server.model.maneuvers == 2


def test_initial_left_configuration(server_factory, client_factory):
    server = server_factory(config=ModelConfig(initial=Direction.LEFT, movement_s=.06))
    client = client_factory(server)
    assert client.read_snapshot().positions[0] == Position.LEFT
    assert terminal(client, client.submit(Direction.RIGHT)).positions[0] == Position.RIGHT


def test_already_satisfied(client, server):
    assert terminal(client, client.submit(Direction.RIGHT)).execution == Execution.DONE
    assert server.server.model.maneuvers == 0


def test_invalid_direction_local_no_write(client, server):
    with pytest.raises(ValueError):
        client.submit(3)
    assert writes(server) == []


def test_unavailable_equipment_local_no_write(client, server):
    with pytest.raises(ValueError):
        client.submit(Direction.LEFT, equipment_id=2)
    assert writes(server) == []


@pytest.mark.parametrize("payload,error", [((1, 1, 3), Error.INVALID_TARGET),
                                           ((1, 2, 1), Error.UNKNOWN_EQUIPMENT),
                                           ((2, 1, 0), Error.UNKNOWN_COMMAND)])
def test_plc_refusals_over_tcp(server, client, payload, error):
    command = Command(1, 1, *payload)
    raw_publish(server, command)
    result = terminal(client, command)
    assert result.matches(command)
    assert result.acceptance == Acceptance.REJECTED
    assert result.execution == Execution.REJECTED
    assert result.command_error == error
    assert server.server.model.maneuvers == 0


def test_client_concurrent_command_no_second_write(client, server):
    command = client.submit(Direction.LEFT)
    with pytest.raises(UncertainCommand):
        client.submit(Direction.RIGHT)
    assert terminal(client, command).execution == Execution.DONE
    assert len(writes(server)) == 2


def test_plc_busy_preserves_active_result(client, server):
    command = client.submit(Direction.LEFT)
    eventually(lambda: server.server.model.execution == Execution.RUNNING)
    raw_publish(server, Command(1, 2, 1, 1, 2))
    result = terminal(client, command)
    assert result.ack_id == command.command_id
    assert result.plc_fault == Error.BUSY
    assert result.positions[0] == Position.LEFT
    raw_publish(server, Command(1, 2, 1, 1, 2))
    assert server.server.model.maneuvers == 1


def test_plc_duplicate_during_and_after(client, server):
    command = client.submit(Direction.LEFT)
    client.wait_ack(command, timeout=.5)
    raw_publish(server, command)
    assert terminal(client, command).execution == Execution.DONE
    raw_publish(server, command)
    assert client.read_snapshot().ack_id == command.command_id
    assert server.server.model.maneuvers == 1


def test_same_uuid_does_not_send_twice(client, server):
    identity = uuid4()
    command = client.submit(Direction.LEFT, request_id=identity)
    assert client.submit(Direction.LEFT, request_id=identity) == command
    terminal(client, command)
    assert client.submit(Direction.LEFT, request_id=identity) == command
    with pytest.raises(ValueError):
        client.submit(Direction.RIGHT, request_id=identity)
    assert len(writes(server)) == 2
    assert server.server.model.maneuvers == 1


def test_id_conflict_preserves_result(client, server):
    command = client.submit(Direction.LEFT)
    client.wait_ack(command, timeout=.5)
    raw_publish(server, Command(1, command.command_id, 1, 1, 2))
    assert terminal(client, command).ack_payload == command.payload
    assert client.read_snapshot().plc_fault == Error.ID_CONFLICT
    assert server.server.model.maneuvers == 1


def test_simulated_fault(server_factory, client_factory):
    server = server_factory(config=ModelConfig(fault=True, fault_timeout_s=.06))
    client = client_factory(server)
    result = terminal(client, client.submit(Direction.LEFT))
    assert result.execution == Execution.FAILED
    assert result.command_error == Error.EXECUTION_TIMEOUT
    assert result.positions[0] == Position.UNKNOWN
    assert server.server.model.maneuvers == 1


def test_disconnect_reconnect_reads_only(server_factory, client_factory):
    server = server_factory(disconnect_s=.25)
    client = client_factory(server)
    command = client.submit(Direction.LEFT)
    with pytest.raises(UncertainCommand):
        client.wait_result(command, timeout=.6)
    assert client.pending["stage"] == "INDETERMINATE"
    assert client.stale
    attempts = list(client.write_attempts)
    time.sleep(.3)
    client.reconnect()
    snapshot = client.reconcile(timeout=.4)
    assert snapshot.matches(command) and snapshot.execution == Execution.DONE
    assert client.pending is None
    assert client.write_attempts == attempts
    assert server.server.model.maneuvers == 1
    assert len(writes(server)) == 2


def test_response_lost_after_commit_no_library_retry(server_factory, client_factory):
    server = server_factory(drop_commit_response=True)
    client = client_factory(server)
    with pytest.raises(UncertainCommand):
        client.submit(Direction.LEFT)
    command = client.pending["command"]
    time.sleep(.12)
    client.reconnect()
    result = client.reconcile(timeout=.4)
    assert result.matches(command) and result.execution == Execution.DONE
    assert len([r for r in writes(server) if r["function"] == 6]) == 1
    assert server.server.model.maneuvers == 1


def test_client_restart_reconciles_without_replay(server_factory, client_factory, tmp_path):
    server = server_factory(drop_commit_response=True)
    path = tmp_path / "persistent-client.sqlite3"
    client = client_factory(server, journal_path=path)
    with pytest.raises(UncertainCommand):
        client.submit(Direction.LEFT)
    command = client.pending["command"]
    client.close()
    time.sleep(.12)
    restarted = client_factory(server, journal_path=path, initialize=False)
    result = restarted.reconcile(timeout=.4)
    assert result.matches(command) and result.execution == Execution.DONE
    assert restarted.write_attempts == []
    assert server.server.model.maneuvers == 1


def test_plc_restart_and_old_epoch_rejected(server_factory, client_factory, tmp_path):
    state = tmp_path / "persistent-plc.sqlite3"
    first = server_factory(state_path=state)
    client = client_factory(first)
    command = client.submit(Direction.LEFT)
    terminal(client, command)
    port = first.server.port
    first.close()
    second = server_factory(state_path=state, initialize=False, port=port)
    client.reconnect()
    assert client.synchronize(timeout=.4).boot_id == 2
    raw_publish(second, command)
    snapshot = client.read_snapshot()
    assert snapshot.boot_id == 2 and snapshot.ack_id == 0
    assert snapshot.plc_fault == Error.BOOT_MISMATCH
    assert second.server.model.maneuvers == 0


def test_plc_restart_leaves_old_pending_uncertain(server_factory, client_factory, tmp_path):
    state = tmp_path / "persistent-plc.sqlite3"
    first = server_factory(state_path=state, config=ModelConfig(movement_s=.8))
    client = client_factory(first)
    command = client.submit(Direction.LEFT)
    client.wait_ack(command, timeout=.4)
    port = first.server.port
    first.close()
    second = server_factory(state_path=state, initialize=False, port=port)
    client.reconnect()
    with pytest.raises(UncertainCommand):
        client.reconcile(timeout=.4)
    assert client.pending["stage"] == "INDETERMINATE"
    with pytest.raises(UncertainCommand):
        client.submit(Direction.RIGHT)
    assert writes(second) == []


def test_stale_heartbeat_even_with_tcp_responses(client, server):
    server.server.model.frozen = True
    time.sleep(.18)
    client.read_snapshot()
    assert client.stale
    with pytest.raises(StaleData):
        client.submit(Direction.LEFT)
    assert writes(server) == []


def test_odd_snapshot_never_accepted(client, server):
    model = server.server.model
    with model.lock:
        model.frozen = True
        model.registers[R.SNAPSHOT - BASE] |= 1
    with pytest.raises(ProtocolError):
        client.read_snapshot(timeout=.08)


def test_changing_snapshot_never_accepted(client, server, monkeypatch):
    model = server.server.model
    original = model.read
    def changing(address, count):
        with model.lock:
            result = original(address, count)
            model.registers[R.SNAPSHOT - BASE] = (model.registers[R.SNAPSHOT - BASE] + 2) & 0xFFFF
            return result
    monkeypatch.setattr(model, "read", changing)
    with pytest.raises(ProtocolError):
        client.read_snapshot(timeout=.08)


def test_version_mismatch_before_any_write(client, server):
    model = server.server.model
    with model.lock:
        model.frozen = True
        model.registers[R.VERSION - BASE] = 99
    with pytest.raises(ProtocolError):
        client.submit(Direction.LEFT)
    assert writes(server) == []


@pytest.mark.parametrize("address,values", [(R.A1, [1]), (BASE, [1]), (R.COMMIT, [2])])
def test_write_protection_over_tcp(server, address, values):
    with ModbusTcpClient("127.0.0.1", port=server.server.port, timeout=.1, retries=0) as raw:
        response = raw.write_registers(address, values, device_id=1)
        assert response.isError()
    assert server.server.model.maneuvers == 0


def test_journal_failure_before_network_write(client, server, monkeypatch):
    def fail(*args, **kwargs):
        raise JournalError("Disque indisponible simulé")
    monkeypatch.setattr(client.journal, "allocate", fail)
    with pytest.raises(JournalError):
        client.submit(Direction.LEFT)
    assert writes(server) == []


def test_ack_timeout_without_ladder_consumption(client, server):
    server.server.model.frozen = True
    # Synchronisation déjà acquise, fenêtre de validité encore courte mais valide.
    command = client.submit(Direction.LEFT)
    with pytest.raises(UncertainCommand):
        client.wait_ack(command, timeout=.06)
    assert client.pending["stage"] == "INDETERMINATE"
    assert server.server.model.maneuvers == 0


def test_result_not_inferred_from_position(client, server):
    model = server.server.model
    command = client.submit(Direction.LEFT)
    client.wait_ack(command, timeout=.4)
    with model.lock:
        model.frozen = True
        model.command = None
        model.execution = Execution.IDLE
        model.acceptance = Acceptance.NONE
        model.position = Position.LEFT
        model._publish()
    with pytest.raises(UncertainCommand):
        client.wait_result(command, timeout=.06)
    assert client.pending is not None


def test_clean_shutdown_releases_port_and_thread(server_factory, tmp_path):
    first = server_factory()
    port = first.server.port
    first.close()
    second = server_factory(port=port)
    assert second.server.port == port
