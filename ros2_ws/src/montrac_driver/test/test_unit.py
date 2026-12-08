"""Tests d'adaptation ROS sans initialiser DDS ni ouvrir de socket."""
from dataclasses import replace
from pathlib import Path
from threading import Lock, get_ident
from types import SimpleNamespace
import time
from uuid import uuid4

import pytest
import yaml
from diagnostic_msgs.msg import DiagnosticStatus
from montrac_interfaces.action import SetSwitch
from montrac_interfaces.msg import CommandStatus, ConnectionState, StateHeader, SwitchState
from rclpy.action import CancelResponse, GoalResponse
from rclpy.type_support import check_for_type_support

from montrac_modbus.model import MockPLC
from montrac_modbus.journal import JournalError
from montrac_modbus.protocol import (Acceptance, Command, Error, Execution, Flags, Position, Snapshot,
                                    UncertainCommand)
from montrac_modbus.register_map import R, STATUS_WORDS
from montrac_driver import conversions
from montrac_driver.initialize_journal import main as initialize_journal
from montrac_driver.montrac_node import MontracNode
from montrac_driver.settings import Settings
from montrac_driver.worker import ModbusWorker, Status, View


def settings(tmp_path, **kwargs):
    values = dict(journal_path=str(tmp_path / 'ros.sqlite3'), publication_hz=30.0,
                  communication_timeout=.05, ack_timeout=.15, command_timeout=.2, reconnect_delay=.01)
    values.update(kwargs)
    return Settings(**values)


def initial_snapshot():
    return Snapshot.decode(MockPLC(1).read(R.SNAPSHOT, STATUS_WORDS))


def fresh_view():
    return View(snapshot=initial_snapshot(), connected=True, live=True, available=True, age_at_update=0)


def eventually(predicate, timeout=1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.005)
    raise AssertionError('Condition non observée dans le délai')


def test_generated_imports_and_typesupport():
    check_for_type_support(SetSwitch)
    assert SetSwitch.Goal.LEFT == 1 and SetSwitch.Goal.RIGHT == 2
    assert CommandStatus.COMPLETED != CommandStatus.INDETERMINATE


def test_yaml_settings(tmp_path):
    path = Path(__file__).resolve().parents[1] / 'config/mock_a1.yaml'
    values = yaml.safe_load(path.read_text())['/**']['ros__parameters']
    values['journal_path'] = str(tmp_path / 'ros.sqlite3')
    config = Settings(**values)
    assert config.port == 15020 and config.publication_hz == 10


@pytest.mark.parametrize('values', [dict(ip_address='10.100.12.122'), dict(mode='real'),
                                   dict(device_id=2), dict(port=502), dict(journal_path='relative.db'),
                                   dict(publication_hz=0), dict(command_timeout=float('inf'))])
def test_invalid_parameters(tmp_path, values):
    with pytest.raises(ValueError):
        settings(tmp_path, **values)


def test_initial_unknown_and_unavailable(tmp_path):
    message = conversions.switch_states(View(), settings(tmp_path), 0)
    assert message.state.quality == StateHeader.UNKNOWN
    assert message.switches[0].position == SwitchState.UNKNOWN
    assert all(s.position == SwitchState.UNAVAILABLE for s in message.switches[1:])


def test_conversion_positions_and_metadata(tmp_path):
    message = conversions.switch_states(fresh_view(), settings(tmp_path), 1_234_567_890)
    assert message.switches[0].position == SwitchState.RIGHT
    assert message.switches[0].quality == StateHeader.VALID
    assert not message.switches[0].lock_confirmed
    assert message.state.source == StateHeader.FAKE
    assert message.state.stamp.sec == 1 and message.state.stamp.nanosec == 234_567_890


def test_stale_and_invalid_never_valid(tmp_path):
    view = replace(fresh_view(), age_at_update=10)
    message = conversions.switch_states(view, settings(tmp_path), 123)
    assert message.switches[0].position == SwitchState.RIGHT
    assert message.switches[0].quality == StateHeader.STALE
    assert message.state.stamp.nanosec == 123
    invalid = conversions.switch_states(replace(view, invalid=True), settings(tmp_path), 123)
    assert invalid.state.quality == StateHeader.INVALID


def test_connection_and_diagnostics_uncertain(tmp_path):
    view = replace(fresh_view(), unresolved=True, available=False, reason='Résultat incertain')
    connection = conversions.connection_state(view, settings(tmp_path), 1)
    assert connection.connection == ConnectionState.DEGRADED
    assert connection.unresolved_command and not connection.command_enabled
    assert conversions.diagnostics(view, settings(tmp_path), 1, '/montrac/driver').status[0].level == DiagnosticStatus.ERROR


def test_command_identity_and_simulated_evidence(tmp_path):
    identity = str(uuid4())
    status = Status(request_id=identity, command=Command(1, 7, 1, 1, 1), target=1,
                    acceptance='PLC_ACCEPTED', outcome='COMPLETED', evidence='POSITION_DETECTED',
                    observation_fresh=True, observed_at=time.monotonic())
    view = fresh_view()
    view = replace(view, snapshot=replace(view.snapshot, ack_id=7, ack_payload=(1, 1, 1)))
    message = conversions.command_status(status, view, settings(tmp_path), 3)
    assert message.key.command_id == 7 and message.key_valid
    assert bytes(message.request_id.uuid) == uuid4().__class__(identity).bytes
    assert message.acceptance == CommandStatus.PLC_ACCEPTED
    assert message.evidence == CommandStatus.POSITION_DETECTED
    assert message.observation_fresh
    after_restart = replace(view, snapshot=replace(view.snapshot, boot_id=2))
    assert not conversions.command_status(status, after_restart, settings(tmp_path), 3).observation_fresh


def goal_stub(tmp_path, view=None):
    return SimpleNamespace(_goal_lock=Lock(), _goal_busy=False, _closing=False,
                           settings=settings(tmp_path), worker=SimpleNamespace(view=view or fresh_view()),
                           get_logger=lambda: SimpleNamespace(warning=lambda *_: None))


def test_goal_validation_and_concurrency(tmp_path):
    stub = goal_stub(tmp_path)
    assert MontracNode._goal(stub, SetSwitch.Goal(switch_id=1, target=1)) == GoalResponse.ACCEPT
    assert MontracNode._goal(stub, SetSwitch.Goal(switch_id=1, target=2)) == GoalResponse.REJECT


@pytest.mark.parametrize('identity,target', [(2, 1), (1, 3), (3, 2), (10, 1)])
def test_goal_invalid_or_unavailable(tmp_path, identity, target):
    assert MontracNode._goal(goal_stub(tmp_path), SetSwitch.Goal(switch_id=identity, target=target)) == GoalResponse.REJECT


def test_goal_rejected_if_connection_lost(tmp_path):
    stub = goal_stub(tmp_path, replace(fresh_view(), connected=False))
    assert MontracNode._goal(stub, SetSwitch.Goal(switch_id=1, target=1)) == GoalResponse.REJECT


def test_cancel_always_refused():
    assert MontracNode._cancel(None) == CancelResponse.REJECT


def test_explicit_journal_initialization_preserves_existing(tmp_path):
    path = tmp_path / 'ros.sqlite3'
    initialize_journal(['--journal', str(path)])
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        initialize_journal(['--journal', str(path)])
    assert path.read_bytes() == before


class ScriptedClient:
    """Stub de l'API pour tester l'adaptateur seul, jamais utilisé en intégration TCP."""
    instances = []

    def __init__(self, **kwargs):
        assert kwargs['initialize'] is False
        self.calls = [('create', get_ident())]
        self.tcp = SimpleNamespace(connected=False)
        self.last_snapshot = initial_snapshot()
        self.pending = None
        self.journal = SimpleNamespace(lookup=lambda *_: self.pending)
        self.fail = False
        self.uncertain = False
        self.__class__.instances.append(self)

    def note(self, name):
        self.calls.append((name, get_ident()))

    @property
    def data_age(self):
        return 0.0

    @property
    def stale(self):
        return not self.tcp.connected

    def connect(self):
        self.note('connect'); self.tcp.connected = True

    def reconcile(self, **kwargs):
        self.note('reconcile')
        self.last_snapshot = replace(self.last_snapshot, observed_at=time.monotonic())
        return self.last_snapshot

    def submit(self, direction, request_id):
        self.note('submit')
        command = Command(1, 1, 1, 1, direction)
        self.pending = dict(request_id=request_id, command=command, stage='TRANSMITTED')
        return command

    def wait_ack(self, command, progress, **kwargs):
        self.note('wait_ack')
        self.last_snapshot = replace(self.last_snapshot, ack_id=1, ack_payload=command.payload,
                                     acceptance=Acceptance.ACCEPTED, execution=Execution.ACCEPTED,
                                     observed_at=time.monotonic())
        progress(self.last_snapshot)
        if self.uncertain:
            raise UncertainCommand('Réponse inconnue simulée par le stub de test')

    def wait_result(self, command, progress, **kwargs):
        self.note('wait_result')
        self.last_snapshot = replace(self.last_snapshot, execution=Execution.FAILED if self.fail else Execution.DONE,
                                     command_error=Error.EXECUTION_TIMEOUT if self.fail else Error.NONE,
                                     positions=(Position.UNKNOWN if self.fail else Position(command.target),
                                                Position.UNAVAILABLE, Position.UNAVAILABLE, Position.UNAVAILABLE),
                                     observed_at=time.monotonic())
        self.pending = None
        progress(self.last_snapshot)
        return self.last_snapshot

    def close(self):
        self.note('close'); self.tcp.connected = False


@pytest.mark.parametrize('mode,outcome', [('nominal', 'COMPLETED'), ('fault', 'PLC_FAILED'), ('uncertain', 'INDETERMINATE')])
def test_worker_serializes_and_translates(tmp_path, mode, outcome):
    worker = ModbusWorker(settings(tmp_path), client_factory=ScriptedClient)
    worker.start()
    try:
        eventually(lambda: worker.view.available)
        client = ScriptedClient.instances[-1]
        client.fail = mode == 'fault'
        client.uncertain = mode == 'uncertain'
        ticket = worker.submit(str(uuid4()), 1)
        result = ticket.result.result(timeout=1)
        assert result.outcome == outcome
        assert result.command.target == 1
        assert not ticket.feedback.empty()
    finally:
        worker.stop()
    assert {identity for _, identity in client.calls} == {worker._thread.ident}
    assert ('close', worker._thread.ident) in client.calls
    assert not worker._thread.is_alive()


def test_missing_journal_not_created_by_worker(tmp_path):
    config = settings(tmp_path)
    worker = ModbusWorker(config)
    worker.start()
    try:
        eventually(lambda: 'initialisation explicite' in worker.view.reason)
        assert not worker.view.available
        assert not Path(config.journal_path).exists()
    finally:
        worker.stop()


def test_unreadable_journal_after_submission_stays_uncertain(tmp_path):
    class BrokenJournalClient(ScriptedClient):
        def submit(self, direction, request_id):
            self.note('submit')
            def unreadable(*_):
                raise JournalError('Journal devenu illisible après début de soumission')
            self.journal.lookup = unreadable
            raise JournalError('Résultat de persistance inconnu')
    worker = ModbusWorker(settings(tmp_path), client_factory=BrokenJournalClient)
    worker.start()
    try:
        eventually(lambda: worker.view.available)
        result = worker.submit(str(uuid4()), 1).result.result(timeout=1)
        assert result.outcome == 'INDETERMINATE'
        time.sleep(.08)  # Une lecture ultérieure sans résultat corrélé ne doit pas lever l'inhibition.
        assert worker.view.unresolved and not worker.view.available
    finally:
        worker.stop()
