"""Chaîne réelle PyModbus/TCP + DDS + adaptateur + supervision sans Tk.

À exécuter sous Ubuntu ; aucune substitution des transports en sandbox.
"""
import json
from pathlib import Path
import threading
import time
from uuid import uuid4
import pytest
import yaml
import rclpy
from rclpy.context import Context
from rclpy.executors import MultiThreadedExecutor
from montrac_driver.direct_node import DirectNode
from automate_ros2 import AutomateConvoyeur, SENSOR_TOPICS, COMMAND_TOPICS
from montrac_logique import SupervisionMontrac
from direct_tests.test_direct_network import network, eventually

@pytest.fixture
def stack(network,tmp_path):
    c, server = network()
    ns='/ihm_test_'+uuid4().hex
    c['namespace']=ns
    path=tmp_path/'mock.yaml';path.write_text(yaml.safe_dump(c))
    context=Context();rclpy.init(context=context)
    driver=executor=thread=adapter=None
    try:
        driver=DirectNode(config_path=str(path),uncertainty_path=str(tmp_path/'driver.marker'),
                          namespace=ns,context=context)
        executor=MultiThreadedExecutor(num_threads=4,context=context);executor.add_node(driver)
        thread=threading.Thread(target=executor.spin);thread.start()
        adapter=AutomateConvoyeur(ns,uncertainty_path=tmp_path/'adapter.marker',stale_s=.5)
        adapter.connect()
        eventually(lambda:adapter.connected)
        yield adapter,driver,server
    finally:
        errors=[]
        def close(call):
            try:call()
            except Exception as exc:errors.append(exc)
        if adapter:close(adapter.disconnect)
        if driver:close(driver.bridge.stop)
        if executor:close(lambda:executor.shutdown(timeout_sec=5))
        if thread:
            thread.join(timeout=5)
            if thread.is_alive():errors.append(RuntimeError('Thread driver actif'))
        if driver:close(driver.destroy_node)
        close(context.shutdown)
        if errors:raise ExceptionGroup('Nettoyage chaîne IHM',errors)


def test_real_chain_all_interfaces_and_headless_orchestrator(stack):
    a,driver,server=stack
    data=json.loads(a.getCapteur())
    assert len(data['capteurs'])==26 and len(data['actionneurs'])==14
    assert set(a.samples)==set(SENSOR_TOPICS.values())|set(COMMAND_TOPICS.values())
    for name in ('ST1','PI1','PI2','PI7','PI8'):
        eventually(lambda:a.connected)
        assert a.setActionneur(name,1)
        eventually(lambda:json.loads(a.getCapteur())['actionneurs'].get(name)==1)
    for _ in range(3):assert a.setAiguillage('A1 Droite')
    eventually(lambda:json.loads(a.getCapteur())['capteurs'].get('D1D')==1)
    assert len([r for r in server.server.requests if r[1]==driver.config['switches']['a1']['right_mw']])==1
    async def inject(name,value):server.server.set_sensor(name,value)
    server.call(inject('ps1',True))
    eventually(lambda:json.loads(a.getCapteur())['capteurs'].get('PS1')==1)
    ctrl=SupervisionMontrac(a)
    try:
        ctrl.demarrer();eventually(lambda:'NAV_1' in ctrl.navettes)
        assert ctrl.valider_destination('NAV_1','T3_P3')[0]
        ctrl.pilotage_actif=True
        eventually(lambda:json.loads(a.getCapteur())['actionneurs'].get('ST1')==1)
        # Séquence injectée explicitement, pas simulation de dynamique.
        server.call(inject('ps1',False));server.call(inject('ps2',True))
        eventually(lambda:ctrl.navettes['NAV_1'].troncon=='T3_P3')
        eventually(lambda:json.loads(a.getCapteur())['actionneurs'].get('PI1')==1)
        server.call(server.server.stop())
        eventually(lambda:not a.connected)
        eventually(lambda:not ctrl.pilotage_actif)
        count=len(server.server.requests)
        assert json.loads(a.getCapteur())['capteurs']=={}
        server.call(server.server.start());eventually(lambda:a.connected)
        time.sleep(.3)
        assert not ctrl.pilotage_actif and len(server.server.requests)==count
    finally:ctrl.arreter()


def test_real_chain_lost_reply_never_replayed(stack):
    a,driver,server=stack
    server.server.drop_write_response=True
    assert not a.setAiguillage('A1 Droite')
    eventually(lambda:driver.bridge.snapshot()[1]['fresh'])
    assert a.uncertain and a.path.exists() and driver.bridge.path.exists()
    with pytest.raises(ConnectionError):a.setAiguillage('A1 Droite')
    time.sleep(.3)
    assert len(server.server.requests)==1
    assert len([f for f in server.server.frames if not f['sending'] and f['function']==16])==1
