"""Passerelle directe : interfaces standard, sans orchestration."""
import json
import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rcl_interfaces.msg import SetParametersResult
from std_msgs.msg import Bool, String
from std_srvs.srv import SetBool
from .direct_config import load_config, services, observations
from .direct_bridge import DirectBridge


class DirectNode(Node):
    def __init__(self, *, config_path=None, uncertainty_path=None, namespace=None, **kwargs):
        super().__init__('montrac_direct', namespace=namespace or "/conveyor", **kwargs)
        self.declare_parameter('config_path', config_path or '')
        self.declare_parameter('uncertainty_path', uncertainty_path or '')
        self.config=load_config(self.get_parameter('config_path').value)
        # Le launch charge namespace depuis le YAML ; remapping ROS explicite permis.
        self.bridge=DirectBridge(self.config,self.get_parameter('uncertainty_path').value)
        self.business_publishers={n:self.create_publisher(Bool,n,10) for n in observations(self.config)}
        self.connection=self.create_publisher(String,'connection_state',10)
        self.group=ReentrantCallbackGroup()
        self.command_services=[self.create_service(SetBool,name,self._callback(name),callback_group=self.group)
                               for name in services(self.config)]
        self.timer=self.create_timer(1/self.config['poll_hz'],self._publish)
        self.add_on_set_parameters_callback(lambda params: SetParametersResult(successful=False,reason='Configuration immuable ; redémarrer'))
        self.bridge.start()
        self.get_logger().warning('Simulation uniquement. Lecture 10 Hz configurable : capture des impulsions CP à valider.')

    def _callback(self,name):
        def call(request,response):
            response.success,response.message=self.bridge.submit(name,request.data).result()
            return response
        return call

    def _publish(self):
        values,state=self.bridge.snapshot()
        for name,value in values.items():
            self.business_publishers[name].publish(Bool(data=value))
        state['available_topics']=sorted(values)
        state['unavailable_topics']=sorted(set(self.business_publishers)-set(values))
        state['stamp_ns']=self.get_clock().now().nanoseconds
        self.connection.publish(String(data=json.dumps(state)))

    def destroy_node(self):
        self.bridge.stop()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node=None; executor=None
    try:
        node=DirectNode(); executor=MultiThreadedExecutor(num_threads=4)
        executor.add_node(node); executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        if node: node.bridge.stop()
        if executor: executor.shutdown()
        if node: node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
