"""Chaîne DDS/action ROS 2 → client existant → vrai TCP PyModbus → topics."""
import importlib.util
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

import pytest
import rclpy
from action_msgs.msg import GoalStatus
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus
from montrac_interfaces.action import SetSwitch
from montrac_interfaces.msg import CommandStatus, ConnectionState, StateHeader, SwitchStateArray
from rclpy.action import ActionClient
from rclpy.context import Context
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.parameter import Parameter

from montrac_driver.montrac_node import MontracNode
from montrac_modbus.journal import CommandJournal
from montrac_modbus.model import ModelConfig
from trace_support import Timeline, TracedServer, TracedWorker

# Réutilisation du support de test D1, sans copier le serveur ni ses fixtures.
ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('montrac_d1_test_support', ROOT / 'tests/conftest.py')
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)


def eventually(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(.01)
    raise AssertionError('Condition ROS/TCP non observée dans le délai')


def completed(future, timeout=5):
    eventually(future.done, timeout)
    return future.result()


class Stack:
    def __init__(self, tmp_path, **options):
        # Aucun participant DDS n'est créé si l'isolation locale n'a pas été chargée.
        assert os.environ.get('ROS_DOMAIN_ID') == '73', 'Sourcer scripts/ros_env.sh avant ces tests'
        assert os.environ.get('ROS_AUTOMATIC_DISCOVERY_RANGE') == 'LOCALHOST'
        assert os.environ.get('RMW_IMPLEMENTATION') == 'rmw_fastrtps_cpp'
        assert Path(os.environ['FASTDDS_DEFAULT_PROFILES_FILE']).resolve() == ROOT / 'config/fastdds_local.xml'
        self.plc = None
        self.context = Context()
        self.driver = None
        self.observer = None
        self.executor = None
        self.thread = None
        self.action = None
        self._closed = False
        # Un autre démonstrateur dans le domaine 73 ne peut ni recevoir nos buts,
        # ni fournir à tort les états de cette fixture.
        self.namespace = f'/montrac_test_{os.getpid()}_{uuid4().hex}'
        self.connection_received = []
        self.switches, self.connections, self.commands, self.diagnostics = [], [], [], []
        self.feedback = []
        self.timeline = Timeline(options.pop('case', 'ros_test'))
        self.timeline.resources('before')
        missing_journal = options.pop('missing_journal', False)
        command_timeout = options.pop('command_timeout', 1.0)
        config = options.pop('config', ModelConfig(movement_s=.25, fault_timeout_s=.15))
        try:
            self.plc = support.ServerThread(TracedServer(timeline=self.timeline,
                port=0, state_path=tmp_path / 'plc.sqlite3', initialize=True,
                config=config, tick_s=.01, **options))
            path = tmp_path / 'ros.sqlite3'
            if not missing_journal:
                with CommandJournal(path, f'127.0.0.1:{self.plc.server.port}/1', initialize=True):
                    pass
            rclpy.init(context=self.context)
            params = dict(port=self.plc.server.port, journal_path=str(path), publication_hz=20.0,
                          communication_timeout=.08, ack_timeout=.4, command_timeout=command_timeout,
                          stale_timeout=.2, reconnect_delay=.05)
            self.driver = MontracNode(namespace=self.namespace, context=self.context,
                                       worker_factory=lambda settings: TracedWorker(settings, self.timeline),
                                       parameter_overrides=[Parameter(k, value=v) for k, v in params.items()])
            self.observer = Node('test_client', namespace=self.namespace, context=self.context)
            self.action = ActionClient(self.observer, SetSwitch, 'set_switch')
            self.subscriptions = [
                self.observer.create_subscription(SwitchStateArray, 'switch_states', self.switches.append, 100),
                self.observer.create_subscription(ConnectionState, 'connection_state', self._connection, 100),
                self.observer.create_subscription(CommandStatus, 'command_status', self.commands.append, 100),
                self.observer.create_subscription(DiagnosticArray, 'diagnostics', self.diagnostics.append, 100),
            ]
            self.executor = MultiThreadedExecutor(num_threads=3, context=self.context)
            self.executor.add_node(self.driver)
            self.executor.add_node(self.observer)
            self.thread = threading.Thread(target=self.executor.spin, name='montrac-test-executor', daemon=True)
            self.thread.start()
            assert self.action.wait_for_server(timeout_sec=4)
            self.timeline.add('ros_graph', nodes=self.observer.get_node_names_and_namespaces())
            if not missing_journal:
                self.ready()
        except BaseException:
            self.close()
            raise

    def ready(self):
        def fresh_ready():
            view = self.driver.worker.view
            if not view.available or not view.fresh(self.driver.settings.stale_timeout):
                return False
            # Deux publications récentes : ni booléen ancien ni seule connexion TCP.
            samples = self.connection_received[-2:]
            return len(samples) == 2 and all(
                message.command_enabled and message.state.quality == StateHeader.VALID
                and time.monotonic() - received + message.state.age_ms / 1000
                    <= self.driver.settings.stale_timeout
                for received, message in samples)
        result = eventually(fresh_ready)
        self.timeline.add('ready_return', worker_available=self.driver.worker.view.available,
                          worker_fresh=self.driver.worker.view.fresh(self.driver.settings.stale_timeout))
        return result

    def _connection(self, message):
        self.connections.append(message)
        self.connection_received.append((time.monotonic(), message))
        self.timeline.add('ros_connection', enabled=message.command_enabled, connection=message.connection,
                          age_ms=message.state.age_ms, quality=message.state.quality, reason=message.reason)

    def send(self, target, identity=1, *, require_ready=True):
        if require_ready:
            self.ready()
        self.timeline.add('ros_goal_sent', target=target, switch_id=identity,
                          worker_available=self.driver.worker.view.available,
                          worker_age_ms=(self.driver.worker.view.age() * 1000 if self.driver.worker.view.snapshot else None))
        goal = completed(self.action.send_goal_async(
            SetSwitch.Goal(switch_id=identity, target=target),
            feedback_callback=lambda message: self.feedback.append(message.feedback.status)))
        self.timeline.add('ros_goal_response', accepted=goal.accepted)
        return goal

    def finish(self, goal):
        result = completed(goal.get_result_async())
        self.timeline.add('ros_result', status=result.status, outcome=result.result.status.outcome,
                          detail=result.result.status.detail)
        return result

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._close()
        finally:
            self.timeline.resources('after')
            summary = self.timeline.save()
            print(f'MONTRAC_TRACE={self.timeline.path} max_request_ms={summary["max_request_ms"]:.2f} '
                  f'max_tick_gap_ms={summary["max_tick_gap_ms"]:.2f} failures={len(summary["failed_requests"])}')

    def _close(self):
        self.timeline.add('teardown_start')
        errors = []
        def cleanup(label, operation):
            try:
                operation()
            except Exception as exc:
                self.timeline.add('teardown_error', operation=label, error=repr(exc))
                errors.append(exc)
        def stopped(thread):
            thread.join(timeout=5)
            assert not thread.is_alive(), f'Thread non arrêté : {thread.name}'
        def shutdown_executor():
            assert self.executor.shutdown(timeout_sec=5), 'Executor non arrêté'
        if self.driver:
            cleanup('worker', self.driver.close_worker)
        if self.executor:
            cleanup('executor', shutdown_executor)
        if self.thread:
            cleanup('spin thread', lambda: stopped(self.thread))
        if self.action:
            cleanup('action client', self.action.destroy)
        if self.observer:
            cleanup('observer', self.observer.destroy_node)
        if self.driver:
            cleanup('driver', self.driver.destroy_node)
            cleanup('worker thread', lambda: stopped(self.driver.worker._thread))
        if self.context.ok():
            cleanup('context', self.context.shutdown)
        if self.plc:
            cleanup('PLC', self.plc.close)
        self.timeline.add('teardown_end')
        if errors:
            raise ExceptionGroup('Échec du nettoyage de la fixture ROS/TCP', errors)


@pytest.fixture
def stack_factory(tmp_path, request):
    stacks = []
    def make(**options):
        directory = tmp_path / str(len(stacks))
        directory.mkdir()
        stack = Stack(directory, case=request.node.name, **options)
        stacks.append(stack)
        return stack
    yield make
    for stack in reversed(stacks):
        stack.close()


def test_ros_parameters_and_public_topics(stack_factory):
    stack = stack_factory()
    assert stack.driver.settings.ip_address == '127.0.0.1'
    assert stack.driver.get_namespace() == stack.namespace
    names = dict(stack.driver.get_topic_names_and_types())
    for name in ('switch_states', 'connection_state', 'command_status', 'diagnostics'):
        assert f'{stack.namespace}/{name}' in names
    result = stack.driver.set_parameters([Parameter('ip_address', value='10.100.12.122')])
    assert not result[0].successful
    assert not any('set_stop' in name for name, _ in stack.driver.get_service_names_and_types())


def test_ros_left_right_feedback_and_final_position(stack_factory):
    stack = stack_factory()
    for target in (SetSwitch.Goal.LEFT, SetSwitch.Goal.RIGHT):
        stack.ready()
        goal = stack.send(target)
        assert goal.accepted
        response = stack.finish(goal)
        assert response.status == GoalStatus.STATUS_SUCCEEDED
        assert response.result.simulated
        assert response.result.status.outcome == CommandStatus.COMPLETED
        assert response.result.status.acceptance == CommandStatus.PLC_ACCEPTED
        assert response.result.observed_position == target
        eventually(lambda: stack.switches and stack.switches[-1].switches[0].position == target)
        assert stack.switches[-1].state.source == StateHeader.FAKE
        assert all(s.position == s.UNAVAILABLE for s in stack.switches[-1].switches[1:])
    assert any(s.phase == CommandStatus.WAITING_ACK and s.acceptance == CommandStatus.ACCEPTANCE_UNKNOWN for s in stack.feedback)
    assert any(s.phase == CommandStatus.EXECUTING for s in stack.feedback)
    assert stack.plc.server.model.maneuvers == 2


def test_ros_already_satisfied_no_rotation(stack_factory):
    stack = stack_factory()
    goal = stack.send(SetSwitch.Goal.RIGHT)
    assert goal.accepted
    assert stack.finish(goal).status == GoalStatus.STATUS_SUCCEEDED
    assert stack.plc.server.model.maneuvers == 0


@pytest.mark.parametrize('identity,target', [(1, 3), (2, 1)])
def test_ros_invalid_or_unavailable_rejected(stack_factory, identity, target):
    stack = stack_factory()
    assert not stack.send(target, identity, require_ready=False).accepted
    assert not [r for r in stack.plc.server.requests if r['function'] in (6, 16)]


def test_ros_concurrent_and_cancel_refused_while_topics_continue(stack_factory):
    stack = stack_factory(config=ModelConfig(movement_s=.6))
    first = stack.send(SetSwitch.Goal.LEFT)
    assert first.accepted
    assert not stack.send(SetSwitch.Goal.RIGHT, require_ready=False).accepted
    cancel = completed(first.cancel_goal_async())
    assert not cancel.goals_canceling
    before = len(stack.connections)
    assert stack.finish(first).status == GoalStatus.STATUS_SUCCEEDED
    assert len(stack.connections) >= before + 3
    assert stack.plc.server.model.maneuvers == 1


def test_ros_plc_fault(stack_factory):
    stack = stack_factory(config=ModelConfig(fault=True, fault_timeout_s=.15))
    goal = stack.send(SetSwitch.Goal.LEFT)
    response = stack.finish(goal)
    assert response.status == GoalStatus.STATUS_ABORTED
    assert response.result.status.outcome == CommandStatus.PLC_FAILED
    assert response.result.status.plc_error == 8
    # diagnostic_msgs/byte est représenté par bytes dans rclpy Jazzy, pas par int.
    eventually(lambda: stack.diagnostics and stack.diagnostics[-1].status[0].level == DiagnosticStatus.ERROR)


def test_ros_disconnect_stale_uncertain_and_readonly_reconnection(stack_factory):
    stack = stack_factory(disconnect_s=.4)
    goal = stack.send(SetSwitch.Goal.LEFT)
    response = stack.finish(goal)
    assert response.status == GoalStatus.STATUS_ABORTED
    assert response.result.status.outcome == CommandStatus.INDETERMINATE
    assert any(s.state.quality == StateHeader.STALE for s in stack.switches)
    eventually(lambda: any(c.outcome == CommandStatus.COMPLETED for c in stack.commands))
    stack.ready()
    assert stack.plc.server.model.maneuvers == 1
    assert len([r for r in stack.plc.server.requests if r['function'] == 6]) == 1


def test_ros_lost_commit_response_never_replayed(stack_factory):
    stack = stack_factory(drop_commit_response=True)
    response = stack.finish(stack.send(SetSwitch.Goal.LEFT))
    assert response.result.status.outcome == CommandStatus.INDETERMINATE
    eventually(lambda: any(c.outcome == CommandStatus.COMPLETED for c in stack.commands))
    assert len([r for r in stack.plc.server.requests if r['function'] == 6]) == 1
    assert stack.plc.server.model.maneuvers == 1


def test_ros_command_timeout_and_late_result(stack_factory):
    stack = stack_factory(config=ModelConfig(movement_s=.6), command_timeout=.1)
    response = stack.finish(stack.send(SetSwitch.Goal.LEFT))
    assert response.result.status.outcome == CommandStatus.INDETERMINATE
    assert response.status == GoalStatus.STATUS_ABORTED
    assert not stack.send(SetSwitch.Goal.RIGHT, require_ready=False).accepted
    eventually(lambda: any(c.outcome == CommandStatus.COMPLETED for c in stack.commands))
    assert stack.plc.server.model.maneuvers == 1


def test_ros_missing_journal_not_initialized(stack_factory):
    stack = stack_factory(missing_journal=True)
    eventually(lambda: stack.connections)
    assert not stack.send(SetSwitch.Goal.LEFT, require_ready=False).accepted
    assert not Path(stack.driver.settings.journal_path).exists()
    assert not stack.connections[-1].command_enabled


def test_ros_clean_shutdown_during_active_command(stack_factory):
    stack = stack_factory(config=ModelConfig(movement_s=.8))
    goal = stack.send(SetSwitch.Goal.LEFT)
    assert goal.accepted
    eventually(lambda: stack.plc.server.model.maneuvers == 1)
    stack.driver.close_worker()
    response = stack.finish(goal)
    assert response.status == GoalStatus.STATUS_ABORTED
    assert response.result.status.outcome == CommandStatus.INDETERMINATE
    assert not stack.driver.worker._thread.is_alive()
