"""Essais réels TCP/DDS : échecs visibles si le sandbox interdit les sockets."""
import importlib.util
import json
import os
from pathlib import Path
import threading
import time
from uuid import uuid4
import pytest
import yaml
from pymodbus.client import ModbusTcpClient
from montrac_driver.direct_bridge import DirectBridge
from montrac_driver.direct_config import load_config, services
from montrac_driver.direct_server import DirectServer

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('legacy_test_support',ROOT/'tests/conftest.py')
support=importlib.util.module_from_spec(spec); spec.loader.exec_module(support)


def eventually(predicate,timeout=6):
    due=time.monotonic()+timeout
    while time.monotonic()<due:
        value=predicate()
        if value: return value
        time.sleep(.01)
    raise AssertionError('Condition TCP/DDS non observée')

@pytest.fixture
def network(tmp_path):
    resources=[]
    def make(config_path=None, **kwargs):
        c=load_config(config_path or ROOT/'ros2_ws/src/montrac_driver/config/direct_mock.yaml')
        server=support.ServerThread(DirectServer(c,port=0,**kwargs))
        resources.append(server); c['port']=server.server.port
        return c,server
    yield make
    errors=[]
    for r in reversed(resources):
        try: r.close()
        except Exception as exc: errors.append(exc)
    if errors: raise ExceptionGroup('Nettoyage serveurs',errors)


@pytest.mark.parametrize('remapped', [False, True], ids=['original', 'yaml-remapped'])
def test_tcp_all_commands_sensors(network,tmp_path,remapped):
    config_path=None
    if remapped:
        # Seul le fichier de configuration change, vrai PyModbus/TCP obligatoire.
        raw=load_config(ROOT/'ros2_ws/src/montrac_driver/config/direct_mock.yaml')
        for group in ('switches','stops','indexers','sensors'):
            for item in raw[group].values():
                for key in item:
                    if key.endswith('_mw') and item[key] is not None:
                        item[key]+=2000
        raw['mw_to_pdu_delta']=7
        raw['unit_id']=8
        config_path=tmp_path/'remapped.yaml'
        config_path.write_text(yaml.safe_dump(raw))
    c,server=network(config_path=config_path)
    b=DirectBridge(c,str(tmp_path/'uncertainty'))
    try:
        b.start(); eventually(lambda:b.snapshot()[1]['fresh'])
        for name,(group,equipment) in services(c).items():
            for value in (True,False):
                assert b.submit(name,value).result(timeout=4)[0]
                eventually(lambda:not b.busy)
                item=c[group][equipment]
                expected=(item['right_mw'],[1,0] if value else [0,1]) if group=='switches' else (item['command_mw'],[int(value)])
                assert server.server.requests[-1]==(16,expected[0]+c['mw_to_pdu_delta'],expected[1])
        assert len(server.server.requests)==36
        async def change():
            for n in c['sensors']: server.server.set_sensor(n,False)
            server.server.set_sensor('ps1',True)
            server.server.set_sensor('cp1',True)
        server.call(change())
        eventually(lambda:b.snapshot()[0].get('cp1') is True)
        values=b.snapshot()[0]
        assert len(values)==40 and values['ps1'] is True
    finally: b.stop()


def test_tcp_response_lost_no_replay_after_reconnect_restart(network,tmp_path):
    c,server=network(drop_write_response=True)
    path=str(tmp_path/'uncertainty')
    b=DirectBridge(c,path)
    try:
        b.start(); eventually(lambda:b.snapshot()[1]['fresh'])
        assert not b.submit('a1/set_direction',True).result(timeout=4)[0]
        eventually(lambda:b.snapshot()[1]['fresh'])
        assert not b.submit('a1/set_direction',False).result()[0]
        time.sleep(.3)
        assert server.server.requests==[(16,101,[1,0])]
        writes=[f for f in server.server.frames if not f['sending'] and f['function']==16]
        assert len(writes)==1 and writes[0]['registers']==[1,0]
    finally: b.stop()
    b=DirectBridge(c,path)
    try:
        b.start(); eventually(lambda:b.snapshot()[1]['fresh'])
        assert not b.submit('st1/set_release',True).result()[0]
        assert server.server.requests==[(16,101,[1,0])]
        writes=[f for f in server.server.frames if not f['sending'] and f['function']==16]
        assert len(writes)==1 and writes[0]['registers']==[1,0]
    finally: b.stop()


def test_tcp_disconnect_no_false_no_replay(network,tmp_path):
    c,server=network(); b=DirectBridge(c,str(tmp_path/'uncertainty'))
    try:
        b.start(); eventually(lambda:b.snapshot()[1]['fresh'])
        server.call(server.server.stop())
        eventually(lambda:not b.snapshot()[1]['connected'])
        assert b.snapshot()[0]=={} and server.server.requests==[]
        # Redémarrage sur le même port ; aucune commande de repli ni de rejeu.
        server.call(server.server.start())
        eventually(lambda:b.snapshot()[1]['fresh'])
        assert server.server.requests==[]
    finally: b.stop()


def test_real_dds_interfaces_publication_and_namespace(network,tmp_path):
    assert os.environ.get('ROS_AUTOMATIC_DISCOVERY_RANGE')=='LOCALHOST'
    assert os.environ.get('ROS_DOMAIN_ID')=='73'
    assert Path(os.environ['FASTDDS_DEFAULT_PROFILES_FILE']).resolve()==ROOT/'config/fastdds_local.xml'
    import rclpy
    from rclpy.context import Context
    from rclpy.executors import MultiThreadedExecutor
    from rclpy.node import Node
    from std_msgs.msg import Bool,String
    from std_srvs.srv import SetBool
    from montrac_driver.direct_node import DirectNode
    c,server=network(); namespace='/direct_test_'+uuid4().hex; c['namespace']=namespace
    config=tmp_path/'config.yaml'; config.write_text(yaml.safe_dump(c))
    context=Context(); driver=observer=executor=thread=None
    rclpy.init(context=context)
    try:
        driver=DirectNode(config_path=str(config),uncertainty_path=str(tmp_path/'marker'),namespace=namespace,context=context)
        observer=Node('observer',namespace=namespace,context=context)
        received={n:[] for n in c['sensors']}; states=[]
        subscriptions=[observer.create_subscription(Bool,n,lambda msg,n=n:received[n].append((time.monotonic(),msg.data)),10) for n in received]
        subscriptions.append(observer.create_subscription(String,'connection_state',lambda msg:states.append(json.loads(msg.data)),10))
        executor=MultiThreadedExecutor(num_threads=4,context=context)
        executor.add_node(driver); executor.add_node(observer)
        thread=threading.Thread(target=executor.spin); thread.start()
        eventually(lambda:all(received.values()))
        graph=dict(observer.get_service_names_and_types())
        assert all(graph[namespace+'/'+n]==['std_srvs/srv/SetBool'] for n in services(c))
        graph=dict(observer.get_topic_names_and_types())
        assert all(graph[namespace+'/'+n]==['std_msgs/msg/Bool'] for n in c['sensors'])
        for name in services(c):
            client=observer.create_client(SetBool,name)
            assert client.wait_for_service(timeout_sec=4)
            for value in (True,False):
                future=client.call_async(SetBool.Request(data=value))
                eventually(future.done); assert future.result().success
            observer.destroy_client(client)
        async def inject(): server.server.set_sensor('ps1',True)
        server.call(inject()); eventually(lambda:received['ps1'][-1][1])
        # Vérifier arrêt de publication après perte de communication.
        server.call(server.server.stop()); eventually(lambda:states and not states[-1]['connected'])
        time.sleep(.5); count=sum(map(len,received.values())); time.sleep(.3)
        assert sum(map(len,received.values()))==count
        assert states[-1]['available_topics']==[]
    finally:
        errors=[]
        if driver:
            try: driver.bridge.stop()
            except Exception as exc: errors.append(exc)
        if executor:
            try: executor.shutdown(timeout_sec=5)
            except Exception as exc: errors.append(exc)
        if thread:
            thread.join(timeout=5)
            if thread.is_alive(): errors.append(RuntimeError('Thread DDS actif'))
        for node in (observer,driver):
            if node:
                try: node.destroy_node()
                except Exception as exc: errors.append(exc)
        context.shutdown()
        if errors: raise ExceptionGroup('Nettoyage DDS',errors)
