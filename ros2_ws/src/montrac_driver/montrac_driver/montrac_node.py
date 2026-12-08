"""Adaptation ROS 2 : les callbacks n'accèdent jamais au client ou à SQLite."""
from dataclasses import fields
from queue import Empty
from threading import Lock
import time
from uuid import UUID

import rclpy
from diagnostic_msgs.msg import DiagnosticArray
from montrac_interfaces.action import SetSwitch
from montrac_interfaces.msg import CommandStatus, ConnectionState, SwitchStateArray
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup, ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from . import conversions
from .settings import Settings
from .worker import ModbusWorker, Status, Ticket


class MontracNode(Node):
    def __init__(self, *, worker_factory=ModbusWorker, **kwargs):
        super().__init__("driver", **kwargs)
        values = {}
        for item in fields(Settings):
            name, default = item.name, item.default
            descriptor = ParameterDescriptor(read_only=True, description="Configuration fixe du démonstrateur A1")
            values[name] = self.declare_parameter(name, default, descriptor).value
        self.settings = Settings(**values)
        self._goal_lock = Lock()
        self._goal_busy = False
        self._closing = False
        self._tickets = {}
        self._stamp_cache = {}
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.VOLATILE)
        self._switch_pub = self.create_publisher(SwitchStateArray, "switch_states", qos)
        self._connection_pub = self.create_publisher(ConnectionState, "connection_state", qos)
        self._command_pub = self.create_publisher(CommandStatus, "command_status", qos)
        self._diagnostics_pub = self.create_publisher(DiagnosticArray, "diagnostics", qos)
        self.worker = worker_factory(self.settings)
        self._action = ActionServer(
            self, SetSwitch, "set_switch", execute_callback=self._execute,
            goal_callback=self._goal, cancel_callback=self._cancel,
            handle_accepted_callback=self._accepted, callback_group=ReentrantCallbackGroup(),
        )
        self._timer = self.create_timer(1 / self.settings.publication_hz, self._publish,
                                        callback_group=MutuallyExclusiveCallbackGroup())
        self.worker.start()

    def _stamp(self, channel, observed_at):
        if not observed_at:
            return 0
        cached = self._stamp_cache.get(channel)
        if cached is None or cached[0] != observed_at:
            age = max(0, time.monotonic() - observed_at)
            stamp = max(0, self.get_clock().now().nanoseconds - int(age * 1e9))
            self._stamp_cache[channel] = (observed_at, stamp)
        return self._stamp_cache[channel][1]

    def _goal(self, request):
        with self._goal_lock:
            view = self.worker.view
            reasons = []
            if self._closing:
                reasons.append("arrêt du nœud")
            if self._goal_busy:
                reasons.append("objectif ROS déjà actif")
            if request.switch_id != 1:
                reasons.append(f"aiguillage indisponible : {request.switch_id}")
            if request.target not in (SetSwitch.Goal.LEFT, SetSwitch.Goal.RIGHT):
                reasons.append(f"direction invalide : {request.target}")
            if not view.available:
                reasons.append(f"automate indisponible : {view.reason}")
            if not view.fresh(self.settings.stale_timeout):
                reasons.append(f"instantané non valide/récent (âge={view.age():.3f}s)")
            if reasons:
                self.get_logger().warning("Objectif refusé : " + "; ".join(reasons))
                return GoalResponse.REJECT
            self._goal_busy = True
            return GoalResponse.ACCEPT

    @staticmethod
    def _cancel(_goal_handle):
        return CancelResponse.REJECT  # Aucune interruption physique définie dans le protocole.

    def _accepted(self, goal_handle):
        identity = str(UUID(bytes=bytes(goal_handle.goal_id.uuid)))
        try:
            ticket = self.worker.submit(identity, goal_handle.request.target)
        except Exception as exc:
            ticket = Ticket(identity, goal_handle.request.target)
            ticket.result.set_result(Status(request_id=identity, target=ticket.target, outcome="NOT_SENT",
                                            driver_error="NOT_READY", detail=str(exc)))
        with self._goal_lock:
            self._tickets[identity] = ticket
        goal_handle.execute()

    def _feedback(self, goal_handle, ticket):
        while True:
            try:
                status = ticket.feedback.get_nowait()
            except Empty:
                return
            view = self.worker.view
            feedback = SetSwitch.Feedback(status=conversions.command_status(
                status, view, self.settings, self._stamp("feedback", status.observed_at)))
            goal_handle.publish_feedback(feedback)

    def _execute(self, goal_handle):
        identity = str(UUID(bytes=bytes(goal_handle.goal_id.uuid)))
        with self._goal_lock:
            ticket = self._tickets[identity]
        try:
            while not ticket.result.done():
                self._feedback(goal_handle, ticket)
                time.sleep(.02)  # Un seul thread d'executor attend ; timers/acceptation restent libres.
            self._feedback(goal_handle, ticket)
            status = ticket.result.result()
            message = conversions.command_status(status, self.worker.view, self.settings,
                                                  self._stamp("result", status.observed_at))
            result = SetSwitch.Result(status=message, observed_position=int(status.position), simulated=True)
            if status.outcome == "COMPLETED":
                goal_handle.succeed()
            else:
                goal_handle.abort()
            return result
        finally:
            with self._goal_lock:
                self._tickets.pop(identity, None)
                self._goal_busy = False

    def _publish(self):
        view = self.worker.view
        observed_at = view.snapshot.observed_at if view.snapshot else 0
        stamp = self._stamp("states", observed_at)
        self._switch_pub.publish(conversions.switch_states(view, self.settings, stamp))
        self._connection_pub.publish(conversions.connection_state(view, self.settings, stamp))
        self._command_pub.publish(conversions.command_status(view.status, view, self.settings,
                                                            self._stamp("command", view.status.observed_at)))
        self._diagnostics_pub.publish(conversions.diagnostics(view, self.settings, stamp, self.get_fully_qualified_name()))

    def close_worker(self):
        with self._goal_lock:
            self._closing = True
        self.worker.stop()

    def destroy_node(self):
        self.close_worker()
        self._action.destroy()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    executor = MultiThreadedExecutor(num_threads=3)
    try:
        node = MontracNode()
        executor.add_node(node)
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node:
            node.close_worker()
        executor.shutdown(timeout_sec=10)
        if node:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
