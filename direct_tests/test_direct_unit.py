"""Tests sans sockets ; doublures de client identifiées, aucune preuve TCP/DDS."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import time
import pytest
from montrac_driver.direct_config import load_config, validate, services, blocks, SENSORS, observations
from montrac_driver.direct_bridge import DirectBridge
from montrac_driver.direct_node import DirectNode
from montrac_driver.direct_server import DirectServer

CONFIG=Path(__file__).resolve().parents[1]/'ros2_ws/src/montrac_driver/config'

@pytest.fixture
def config(): return load_config(CONFIG/'direct_mock.yaml')

class Client:
    """Doublure unitaire ; les tests réseau utilisent le vrai ModbusTcpClient."""
    def __init__(self,*args,**kwargs):
        self.connected=False; self.writes=[]; self.reads=[]; self.fail=False; self.words={}; self.options=kwargs
    def connect(self): self.connected=True; return True
    def close(self): self.connected=False
    def write_registers(self,address,values,**kwargs):
        self.writes.append((address,values))
        if self.fail: raise TimeoutError('Réponse perdue')
        return SimpleNamespace(isError=lambda:False,address=address,count=len(values))
    def read_holding_registers(self,address,*,count,**kwargs):
        self.reads.append((address,count))
        if self.fail: raise ConnectionError('Coupure')
        return SimpleNamespace(isError=lambda:False,registers=[self.words.get(a,0) for a in range(address,address+count)])

@pytest.fixture
def bridge(config,tmp_path):
    b=DirectBridge(config,str(tmp_path/'uncertain.json'),Client); b.client=Client()
    yield b
    b.stop()

def wait(predicate):
    due=time.monotonic()+3
    while time.monotonic()<due:
        if predicate(): return
        time.sleep(.005)
    raise AssertionError('Échéance')

def test_inventory(config):
    assert len(services(config))==18 and len(config['sensors'])==26
    assert set(config['sensors'])==set(SENSORS)
    assert blocks([1,2,4,4,5])==[(1,2),(4,2)]

def test_hardware():
    p=CONFIG/'direct_hardware_provisional.yaml'
    with pytest.raises(ValueError,match='interdit'): load_config(p)
    c=load_config(p,executable=False)
    assert sum(i['feedback_mw'] is None for i in c['sensors'].values())==0
    assert c['host'] is None and c['mw_to_pdu_delta'] is None

@pytest.mark.parametrize('key,value',[('host','192.0.2.1'),('port',502),('port',True),('unit_id',0),('poll_hz',0),('timeout',float('nan')),('namespace','/bad-name'),('mw_to_pdu_delta',65535),('command_mode','pulse')])
def test_invalid_config(config,key,value):
    config[key]=value
    with pytest.raises(ValueError): validate(config)

@pytest.mark.parametrize('name',['a1','a2','a11','a12'])
@pytest.mark.parametrize('right',[False,True])
def test_switch_write(bridge,name,right):
    ok,message=bridge._command(name+'/set_direction',right)
    item=bridge.config['switches'][name]
    assert ok and 'physique inconnues' in message
    assert bridge.client.writes==[(item['right_mw'],[1,0] if right else [0,1])]
    assert not bridge.path.exists()

@pytest.mark.parametrize('name',[f'st{x}' for x in (1,2,3,4,5,20,21,22,23,24)])
@pytest.mark.parametrize('release',[False,True])
def test_stop_write(bridge,name,release):
    bridge._command(name+'/set_release',release)
    assert bridge.client.writes==[(bridge.config['stops'][name]['command_mw'],[int(release)])]

def test_unknown_polarity_invalid_and_inconsistent(bridge):
    c=bridge.config
    c['sensors']['cp1']['feedback_mw']=None
    c['sensors']['ps1']['active_high']=False
    bridge.client.words={c['sensors']['ps2']['feedback_mw']:5,
        c['sensors']['a1/right']['feedback_mw']:1,c['sensors']['a1/left']['feedback_mw']:1}
    bridge._poll(); values,state=bridge.snapshot()
    assert values['ps1'] is True
    assert 'ps2' not in values and 'cp1' not in values and 'a1/right' not in values
    assert bridge.client.reads==[(110,20),(131,15),(150,4)]
    assert 'incohérents' in state['error']
    bridge.sample_at-=1
    assert bridge.snapshot()[0]=={}

def test_inverted_command(bridge):
    bridge.config['switches']['a1']['active_high']=False
    bridge._command('a1/set_direction',False)
    assert bridge.client.writes==[(101,[1,0])]
    bridge.config['stops']['st1']['active_high']=False
    bridge._command('st1/set_release',True)
    assert bridge.client.writes[-1]==(110,[0])

def test_uncertainty_restart_no_replay(bridge):
    bridge.client.fail=True
    with pytest.raises(TimeoutError): bridge._command('a1/set_direction',True)
    assert bridge.path.exists() and json.loads(bridge.path.read_text())['words']==[1,0]
    assert bridge.submit('a1/set_direction',False).result()[0] is False
    assert len(bridge.client.writes)==1
    bridge.stop()
    b=DirectBridge(bridge.config,str(bridge.path),Client)
    try:
        assert b.uncertain
        assert not b.submit('st1/set_release',True).result()[0]
    finally: b.stop()

def test_concurrency_and_shutdown(bridge):
    first=bridge.submit('a1/set_direction',True)
    assert not bridge.submit('a1/set_direction',False).result()[0]
    bridge.start(); assert first.result(timeout=3)[0]
    assert not bridge.busy
    wait(lambda:bridge.snapshot()[1]['fresh'])
    bridge.stop()
    assert not bridge.snapshot()[0]

def test_worker_reconnect_read_only(config,tmp_path):
    client=Client(); client.fail=True
    b=DirectBridge(config,str(tmp_path/'marker'),lambda *a,**k:client)
    try:
        b.start()
        assert not b.submit('a1/set_direction',True).result(timeout=3)[0]
        client.fail=False
        wait(lambda:b.snapshot()[1]['fresh'])
        time.sleep(.15)
        assert len(client.writes)==1 and b.uncertain
    finally: b.stop()

def test_client_retries_zero(config,tmp_path):
    client=Client()
    def factory(*args,**kwargs):
        assert kwargs['retries']==0; return client
    b=DirectBridge(config,str(tmp_path/'marker'),factory)
    try:
        b.start(); wait(lambda:b.snapshot()[1]['fresh'])
    finally: b.stop()

def test_dynamic_ros_binding_and_publication(config):
    # Exécute les vraies callbacks sans Node ni DDS ; capture explicite des appels ROS.
    class Publisher:
        def __init__(self): self.messages=[]
        def publish(self,m): self.messages.append(m)
    pubs={n:Publisher() for n in config['sensors']}
    from concurrent.futures import Future
    def submit(name,value):
        f=Future(); f.set_result((True,name+str(value))); return f
    fake=SimpleNamespace(business_publishers=pubs,connection=Publisher(),
        bridge=SimpleNamespace(snapshot=lambda:({'ps1':True},{'fresh':True}),submit=submit),
        get_clock=lambda:SimpleNamespace(now=lambda:SimpleNamespace(nanoseconds=123)))
    DirectNode._publish(fake)
    assert pubs['ps1'].messages[0].data is True and not pubs['ps2'].messages
    for name in services(config):
        response=DirectNode._callback(fake,name)(SimpleNamespace(data=False),SimpleNamespace())
        assert response.success and response.message==name+'False'
    assert json.loads(fake.connection.messages[0].data)['stamp_ns']==123

def test_simulated_transition(config):
    import asyncio
    s=DirectServer(config,movement_s=.01)
    async def scenario():
        current=[0]*200
        assert await s.access(16,0,101,2,current,[1,0]) is None
        assert s.registers[s.sensors['a1/right']]==0 and s.registers[s.sensors['a1/left']]==0
        await asyncio.sleep(.02); s.tick()
        assert s.registers[s.sensors['a1/right']]==1
        assert await s.access(16,0,101,2,current,[1,1]) is not None
    asyncio.run(scenario())

def test_exact_dynamic_creation(config,monkeypatch):
    import montrac_driver.direct_node as module
    parameters={}; declared_services={}; publishers={}
    monkeypatch.setattr(module.Node,'__init__',lambda *a,**k:None)
    monkeypatch.setattr(module,'DirectBridge',lambda *a:SimpleNamespace(start=lambda:None))
    class Stub(module.DirectNode):
        def declare_parameter(self,name,value): parameters[name]=value
        def get_parameter(self,name): return SimpleNamespace(value=parameters[name])
        def create_publisher(self,kind,name,depth):
            publishers[name]=kind; return object()
        def create_service(self,kind,name,callback,**kwargs):
            declared_services[name]=(kind,callback); return object()
        def create_timer(self,*args): return object()
        def add_on_set_parameters_callback(self,callback): assert not callback([]).successful
        def get_logger(self): return SimpleNamespace(warning=lambda *a:None)
    node=Stub(config_path=str(CONFIG/'direct_mock.yaml'),uncertainty_path='/tmp/unused-unit-marker')
    from std_msgs.msg import Bool,String
    from std_srvs.srv import SetBool
    assert set(declared_services)==set(services(config))
    assert all(kind is SetBool for kind,callback in declared_services.values())
    assert publishers.pop('connection_state') is String
    assert set(publishers)==set(observations(config)) and all(t is Bool for t in publishers.values())
    assert len(node.command_services)==18

@pytest.mark.parametrize('change',[lambda c:c['sensors']['ps1'].update(active_high=1),
    lambda c:c['sensors']['ps1'].update(feedback_mw=101),
    lambda c:c['switches']['a1'].update(left_mw=109),
    lambda c:c['stops'].pop('st1')])
def test_invalid_maps(config,change):
    change(config)
    with pytest.raises(ValueError): validate(config)

def test_modbus_exception_and_truncated_data(bridge):
    bridge.client.read_holding_registers=lambda *a,**k:SimpleNamespace(isError=lambda:True)
    with pytest.raises(IOError): bridge._poll()
    bridge.client.read_holding_registers=lambda *a,**k:SimpleNamespace(isError=lambda:False,registers=[])
    with pytest.raises(IOError,match='tronquée'): bridge._poll()

def test_state_lock_prevents_second_owner(bridge):
    with pytest.raises(BlockingIOError): DirectBridge(bridge.config,str(bridge.path),Client)

def test_address_delta(bridge):
    bridge.config['mw_to_pdu_delta']=3
    bridge._command('a1/set_direction',False)
    assert bridge.client.writes==[(104,[0,1])]

def test_slow_multiblock_cycle_is_not_fresh(bridge,monkeypatch):
    import montrac_driver.direct_bridge as module
    clock=[10.]
    monkeypatch.setattr(module.time,'monotonic',lambda:clock[0])
    original=bridge.client.read_holding_registers
    def slow(*args,**kwargs):
        clock[0]+=1
        return original(*args,**kwargs)
    bridge.client.read_holding_registers=slow
    bridge._poll()
    assert bridge.snapshot()[0]=={} and not bridge.snapshot()[1]['fresh']


def test_remapped_yaml_two_independent_circuits(config, tmp_path):
    """Deux YAML relus du disque ; doublures unitaires, aucun transport TCP/DDS."""
    import yaml
    from montrac_driver.direct_config import blocks

    class CaptureClient(Client):
        def __init__(self, host, **kwargs):
            super().__init__(host, **kwargs)
            self.host = host
            self.device_ids = []
        def write_registers(self, address, values, **kwargs):
            self.device_ids.append(kwargs['device_id'])
            return super().write_registers(address, values, **kwargs)
        def read_holding_registers(self, address, *, count, **kwargs):
            self.device_ids.append(kwargs['device_id'])
            return super().read_holding_registers(address, count=count, **kwargs)

    bridges = []
    clients = []
    try:
        for circuit in (1, 2):
            raw = deepcopy(config)
            raw.update(port=15130+circuit, unit_id=6+circuit,
                       namespace=f'/circuit{circuit}', mw_to_pdu_delta=7,
                       timeout=.2*circuit, poll_hz=100., stale_s=2.)
            shift = 1000*circuit
            # Déplacer les trois familles séparément, espacer les blocs de lecture.
            for i, item in enumerate(raw['switches'].values()):
                item.update(right_mw=shift+10*i, left_mw=shift+10*i+1,
                            active_high=False)
            for i, item in enumerate(raw['stops'].values()):
                item.update(command_mw=shift+100+3*i, active_high=False)
            for i, item in enumerate(raw['indexers'].values()):
                item.update(command_mw=shift+150+3*i, active_high=False)
            for i, item in enumerate(raw['sensors'].values()):
                item.update(feedback_mw=shift+200+3*i, active_high=False)
            path = tmp_path/f'circuit{circuit}.yaml'
            path.write_text(yaml.safe_dump(raw))
            c = load_config(path)
            client = CaptureClient(c['host'])
            expected = {name: i % 2 == 0 for i, name in enumerate(observations(c))}
            client.words = {item['feedback_mw']+7: int(not expected[name])
                            for name, item in observations(c).items()}
            def factory(host, _client=client, **kwargs):
                _client.host = host
                _client.options = kwargs
                return _client
            bridge = DirectBridge(c, str(tmp_path/f'circuit{circuit}'/'marker'), factory)
            bridges.append(bridge)
            clients.append(client)
            bridge.start()
            wait(lambda: bridge.snapshot()[1]['fresh'])
            assert bridge.snapshot()[0] == expected
            assert client.host == '127.0.0.1'
            assert client.options == dict(port=15130+circuit, timeout=.2*circuit, retries=0)
            for name, (group, equipment) in services(c).items():
                item = c[group][equipment]
                for value in (True, False):
                    assert bridge.submit(name, value).result(timeout=3)[0]
                    address = item['right_mw' if group == 'switches' else 'command_mw']+7
                    words = ([0, 1] if value else [1, 0]) if group == 'switches' else [int(not value)]
                    assert client.writes[-1] == (address, words)
            assert len(client.writes) == 36
            assert set(client.device_ids) == {6+circuit}
            assert set(client.reads) == set(blocks(client.words))
            # Le faux PLC construit la même carte depuis ce YAML, sans le démarrer.
            server = DirectServer(load_config(path))
            assert set(server.commands) == {addr for addr, words in client.writes}
            assert set(server.sensors.values()) <= set(client.words)
            assert set(server.sensors.values()) == {i['feedback_mw']+7 for i in c['sensors'].values()}
        assert bridges[0].config['namespace'] != bridges[1].config['namespace']
        assert bridges[0].path != bridges[1].path
        assert set(addr for addr, words in clients[0].writes).isdisjoint(
            addr for addr, words in clients[1].writes)
    finally:
        for bridge in reversed(bridges):
            bridge.stop()


def test_launch_uses_each_yaml_namespace_and_explicit_override(config, tmp_path, monkeypatch):
    """Vraies substitutions launch, capture du Node sans création DDS."""
    import importlib.util
    import yaml
    from launch import LaunchContext
    path = CONFIG.parent/'launch/direct.launch.py'
    spec = importlib.util.spec_from_file_location('direct_launch_yaml_test', path)
    launch_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launch_module)
    monkeypatch.setattr(launch_module, 'Node', lambda **kwargs: kwargs)
    for circuit in (1, 2):
        raw = deepcopy(config)
        raw.update(namespace=f'/circuit{circuit}', port=15130+circuit)
        yaml_path = tmp_path/f'circuit{circuit}.yaml'
        yaml_path.write_text(yaml.safe_dump(raw))
        context = LaunchContext()
        marker = str(tmp_path/f'circuit{circuit}'/'marker')
        context.launch_configurations.update(config=str(yaml_path), namespace='', uncertainty_path=marker)
        node, = launch_module.setup(context)
        assert node['namespace'] == f'/circuit{circuit}'
        assert node['parameters'] == [dict(config_path=str(yaml_path), uncertainty_path=marker)]
        context.launch_configurations['namespace'] = f'/override{circuit}'
        assert launch_module.setup(context)[0]['namespace'] == f'/override{circuit}'
