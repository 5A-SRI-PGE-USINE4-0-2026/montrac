"""Doubles ROS explicites sans sockets : ne prouvent ni DDS ni TCP."""
from concurrent.futures import Future
import json
from pathlib import Path
from types import SimpleNamespace
import threading
import time
import pytest
from automate_ros2 import AutomateConvoyeur, SENSOR_TOPICS, COMMAND_TOPICS, SERVICES
from montrac_logique import SupervisionMontrac, trouver_chemin_plus_court, TRANSITIONS
from montrac_driver.direct_config import load_config, observations
from montrac_driver.direct_bridge import DirectBridge
from montrac_driver.direct_server import DirectServer

ROOT = Path(__file__).resolve().parents[1]

class Client:
    def __init__(self, response=True, timeout=False):
        self.calls = []
        self.response = response
        self.timeout = timeout
        self.ready = True
    def service_is_ready(self): return self.ready
    def call_async(self, request):
        self.calls.append(request.data)
        self.future = Future()
        if not self.timeout:
            self.future.set_result(SimpleNamespace(success=self.response, message='test'))
        return self.future

@pytest.fixture
def adapter(tmp_path):
    now = [10.]
    a = AutomateConvoyeur('/essai/circuit2', uncertainty_path=tmp_path/'adapter.json',
                          clock=lambda: now[0], service_timeout=.01)
    a.running = True
    a.clients = {name: Client() for name in (
        *(f'{s}/set_direction' for s in ('a1','a2','a11','a12')), *SERVICES.values())}
    a.test_clock = now
    refresh(a)
    yield a
    a.running = False

def refresh(a):
    for t in (*SENSOR_TOPICS.values(), *COMMAND_TOPICS.values()): a._observe(t, False)
    for s in ('a1','a2','a11','a12'): a._observe(s+'/left', True)
    diagnostic = dict(connected=True, fresh=True, uncertain=False, simulated=True, age_s=0.,
                      available_topics=list(SENSOR_TOPICS.values())+list(COMMAND_TOPICS.values()))
    a._diagnostic(SimpleNamespace(data=json.dumps(diagnostic)))

@pytest.mark.parametrize('name', list(SERVICES))
@pytest.mark.parametrize('value', [0,1])
def test_actionneur_mapping(adapter, name, value):
    assert adapter.setActionneur(name,value)
    assert adapter.clients[SERVICES[name]].calls == [bool(value)]
    assert not adapter.path.exists()
    # Le retour de registre reste celui reçu, jamais la consigne demandée.
    assert json.loads(adapter.getCapteur())['actionneurs'][name] == 0

@pytest.mark.parametrize('switch', ['A1','A2','A11','A12'])
@pytest.mark.parametrize('direction,value', [('Droite',True),('Gauche',False)])
def test_switch_mapping_and_dedup(adapter,switch,direction,value):
    for _ in range(5): assert adapter.setAiguillage(switch+' '+direction)
    assert adapter.clients[switch.lower()+'/set_direction'].calls == [value]

@pytest.mark.parametrize('kind',['topic','diagnostic','age','availability','uncertain','disconnected','malformed'])
def test_invalid_observations_never_exposed(adapter,kind):
    if kind=='topic': adapter.samples['ps1']=(True,8.)
    elif kind=='diagnostic': adapter.diagnostic_at=8.
    elif kind=='age': adapter.diagnostic['age_s']=1.
    elif kind=='availability': adapter.diagnostic['available_topics'].remove('cp1')
    elif kind=='uncertain': adapter.diagnostic['uncertain']=True
    elif kind=='disconnected': adapter.diagnostic['connected']=False
    else: adapter._diagnostic(SimpleNamespace(data='{"age_s": null}'))
    data=json.loads(adapter.getCapteur())
    assert not data['connected'] and data['capteurs']=={} and data['actionneurs']=={}
    with pytest.raises(ConnectionError):adapter.setActionneur('ST1',1)
    assert not any(c.calls for c in adapter.clients.values())

@pytest.mark.parametrize('failure',['refusal','timeout','exception'])
def test_uncertain_persistent_no_replay_even_late_response(adapter,failure):
    c=adapter.clients['a1/set_direction']
    c.response=False; c.timeout=failure=='timeout'
    if failure=='exception':
        def fail(_): raise RuntimeError('transport')
        c.call_async=fail
    if failure=='refusal': assert not adapter.setAiguillage('A1 Droite')
    else:
        with pytest.raises((TimeoutError,RuntimeError)):adapter.setAiguillage('A1 Droite')
    assert adapter.path.exists() and adapter.uncertain
    if failure=='timeout': c.future.set_result(SimpleNamespace(success=True))
    refresh(adapter)
    with pytest.raises(ConnectionError):adapter.setAiguillage('A1 Droite')
    restarted=AutomateConvoyeur(uncertainty_path=adapter.path)
    assert restarted.uncertain and adapter.path.exists()
    assert len(c.calls)<=1


def test_service_absent_no_write(adapter):
    adapter.clients['st1/set_release'].ready=False
    assert not adapter.setActionneur('ST1',1)
    assert not adapter.path.exists()


def test_legacy_json_all_topics(adapter):
    for topic in SENSOR_TOPICS.values():adapter._observe(topic,True)
    data=json.loads(adapter.getCapteur())
    assert len(data['capteurs'])==26 and all(v==1 for v in data['capteurs'].values())
    assert set(data['actionneurs'])==set(COMMAND_TOPICS)
    assert data['capteurs']['D11G']==1 and data['capteurs']['CPI8']==1
    with pytest.raises(ValueError):adapter.setAiguillage(101)
    with pytest.raises(ValueError):adapter.setActionneur(110,1)


def test_supervision_detection_path_reservations_preserved(adapter):
    ctrl=SupervisionMontrac(adapter)
    assert not ctrl.pilotage_actif
    adapter._observe('ps1',True)
    ctrl.cycle()
    assert ctrl.navettes['NAV_1'].troncon=='T0_GAUCHE'
    assert ctrl.valider_destination('NAV_1','T3_P3')[0]
    assert trouver_chemin_plus_court('T0_GAUCHE','T3_P3')==['T0_GAUCHE','T3_P3']
    # Aucun pilotage sans activation ; ensuite une transition, sans répétition.
    assert not any(c.calls for c in adapter.clients.values())
    ctrl.pilotage_actif=True
    ctrl.cycle(); ctrl.cycle()
    assert adapter.clients['a1/set_direction'].calls==[True]
    assert ctrl._calculer_consignes(time.monotonic())[0]['ST2']==0
    adapter.test_clock[0]+=1
    ctrl.cycle()
    assert not ctrl.pilotage_actif and ctrl.capteurs_actuels=={}
    refresh(adapter);ctrl.cycle()
    assert not ctrl.pilotage_actif


def test_supervision_rejection_thread_shutdown(adapter):
    adapter.clients['st1/set_release'].response=False
    adapter._observe('ps1',True)
    ctrl=SupervisionMontrac(adapter); ctrl.pilotage_actif=True
    ctrl.demarrer()
    limit=time.monotonic()+1
    while ctrl.pilotage_actif and time.monotonic()<limit:time.sleep(.005)
    ctrl.arreter()
    assert not ctrl._thread.is_alive() and not ctrl.pilotage_actif and ctrl.error
    assert len(adapter.clients['st1/set_release'].calls)==1


def test_transition_conflict_and_no_repeat(adapter):
    ctrl=SupervisionMontrac(adapter)
    ctrl.capteurs_actuels=json.loads(adapter.getCapteur())['capteurs']
    ctrl._appliquer_sorties_bas_niveau({}, {'A1':'D'}, {})
    for _ in range(5):ctrl._appliquer_sorties_bas_niveau({}, {'A1':'D'}, {})
    assert adapter.clients['a1/set_direction'].calls==[True]
    with pytest.raises(RuntimeError,match='contradictoire'):
        ctrl._appliquer_sorties_bas_niveau({}, {'A1':'G'}, {})
    ctrl._cmd_aig_at['A1']-=4
    with pytest.raises(RuntimeError,match='non confirmée'):
        ctrl._appliquer_sorties_bas_niveau({}, {'A1':'D'}, {})
    ctrl.reset_navettes()
    assert ctrl._derniere_cmd_aig['A1']=='D'


def test_runtime_binding_namespace_and_shutdown(adapter,monkeypatch):
    import automate_ros2 as module
    bindings=[]; clients=[]; resources=[]
    class Node:
        def __init__(self,name,**kwargs):assert kwargs['namespace']=='/essai/circuit2'
        def create_client(self,kind,name):clients.append(name);return Client()
        def create_subscription(self,kind,name,callback,depth):bindings.append(name);return callback
        def destroy_node(self):resources.append('node')
    class Executor:
        def __init__(self,**kwargs):self.stop=threading.Event()
        def add_node(self,node):pass
        def spin(self):self.stop.wait()
        def shutdown(self,timeout_sec):self.stop.set();resources.append('executor');return True
    class Context:
        def ok(self):return True
        def shutdown(self):resources.append('context')
    monkeypatch.setattr(module,'Node',Node);monkeypatch.setattr(module,'SingleThreadedExecutor',Executor)
    monkeypatch.setattr(module,'Context',Context);monkeypatch.setattr(module.rclpy,'init',lambda **k:None)
    adapter.running=False
    assert adapter.connect() and adapter.connect()
    thread=adapter._thread
    assert len(clients)==18 and set(bindings)==set(SENSOR_TOPICS.values())|set(COMMAND_TOPICS.values())|{'connection_state'}
    adapter.disconnect();adapter.disconnect()
    assert not thread.is_alive() and resources==['executor','node','context']
    assert not adapter.connected


def test_historical_layer_disabled():
    from automate_plc import AutomateConvoyeur as Old
    with pytest.raises(RuntimeError,match='désactivée'):Old()


def test_pi_generic_yaml_readback(tmp_path):
    import asyncio
    from direct_tests.test_direct_unit import Client as ModbusDouble
    c=load_config(ROOT/'ros2_ws/src/montrac_driver/config/direct_mock.yaml')
    for item in c['indexers'].values():item['command_mw']+=2500;item['active_high']=False
    c['mw_to_pdu_delta']=7
    b=DirectBridge(c,str(tmp_path/'marker'),ModbusDouble);b.client=ModbusDouble()
    server=DirectServer(c)
    async def scenario():
        for name,item in c['indexers'].items():
            for value in (True,False):
                assert b._command(name+'/set_index',value)[0]
                addr,words=b.client.writes[-1]
                assert addr==item['command_mw']+7 and words==[int(not value)]
                assert await server.access(16,0,addr,1,[0]*3000,words) is None
                b.client.words=dict(server.registers)
                b._poll()
                assert b.snapshot()[0][name+'/index_commanded']==value
        assert len(observations(c))==40
    try:asyncio.run(scenario())
    finally:b.stop()


def test_readback_divergence_never_retried(adapter):
    assert adapter.setActionneur('PI1',1)
    adapter.test_clock[0]+=.02
    refresh(adapter)
    with pytest.raises(RuntimeError,match='divergent'):adapter.setActionneur('PI1',1)
    assert adapter.clients['pi1/set_index'].calls==[True]


def test_concurrent_commands_have_no_queue(adapter):
    adapter.command_lock.acquire()
    try:
        with pytest.raises(RuntimeError,match='en cours'):adapter.setActionneur('ST1',1)
    finally:adapter.command_lock.release()
    assert not any(c.calls for c in adapter.clients.values())


def test_register_readback_independent_from_physical_sensor(adapter):
    adapter._observe('pi1/index_commanded',True)
    data=json.loads(adapter.getCapteur())
    assert data['actionneurs']['PI1']==1 and data['capteurs']['CPI1']==0


def test_no_transport_dependency_in_adapter_or_logic():
    import ast
    for name in ('automate_ros2.py','montrac_logique.py','ihm_montrac.py'):
        tree=ast.parse((ROOT/name).read_text())
        imports=[n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        imports += [a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
        assert not any('pymodbus' in n or n=='automate_plc' for n in imports)


def test_observation_error_recovers_without_rearming(adapter):
    ctrl = SupervisionMontrac(adapter)
    adapter.test_clock[0] += 1
    ctrl.pilotage_actif = True
    ctrl.cycle()
    snap = ctrl.get_snapshot_etat()
    assert not snap['connected'] and snap['error']
    assert ctrl.capteurs_actuels == ctrl.actionneurs_actuels == {}
    refresh(adapter)
    ctrl.cycle()
    snap = ctrl.get_snapshot_etat()
    assert snap['connected'] and not snap['error'] and not snap['pilotage_actif']
    assert not any(c.calls for c in adapter.clients.values())
    ctrl.error = 'Commande refusée ; activation explicite requise, aucun rejeu'
    ctrl.cycle()
    assert ctrl.get_snapshot_etat()['error'] == ctrl.error


@pytest.mark.parametrize('value,expected', [(True, 'ACTIVE'), (False, 'INACTIVE')])
def test_post_diagnostic_uses_readback_even_without_pilotage(adapter, value, expected):
    from montrac_logique import Navette
    ctrl = SupervisionMontrac(adapter)
    ctrl.navettes['NAV_1'] = Navette('NAV_1', 'T3_P3', 'CPI1', 'T3_P3', True,
                                   'CONSIGNE PI ACTIVE')
    adapter._observe('pi1/index_commanded', value)
    ctrl.cycle()
    snap = ctrl.get_snapshot_etat()
    assert f'CONSIGNE PI1 RELUE {expected}' in snap['navettes']['NAV_1'].decision_txt
    adapter.test_clock[0] += 1
    ctrl.pilotage_actif = True
    ctrl.cycle()
    snap = ctrl.get_snapshot_etat()
    assert 'OBSERVATIONS INDISPONIBLES' in snap['navettes']['NAV_1'].decision_txt
    assert snap['actionneurs'] == {} and not snap['pilotage_actif']
    refresh(adapter)
    ctrl.cycle()
    assert not ctrl.pilotage_actif
    assert not any(c.calls for c in adapter.clients.values())


def test_ui_disconnect_and_recovery_without_tk_display(adapter):
    from ihm_montrac import SynoptiqueMontracIHM, AIGUILLAGES_POSE
    from montrac_logique import Navette
    class Widget:
        def __init__(self): self.values = {'text': ''}
        def config(self, **kw): self.values.update(kw)
        def cget(self, key): return self.values[key]
        def set(self, value): self.value = value
        def get(self): return ''
    class Canvas:
        def __init__(self): self.values = {}
        def itemconfig(self, item, **kw): self.values.setdefault(item, {}).update(kw)
        def create_oval(self, *a, **kw): return 'halo'
        def create_rectangle(self, *a, **kw): self.values['nav'] = kw; return 'nav'
        def create_text(self, *a, **kw): return 'text'
        def tag_bind(self, *a): pass
        def delete(self, *a): pass
    ctrl = SupervisionMontrac(adapter)
    ctrl.navettes['NAV_1'] = Navette('NAV_1', 'T3_P3', 'CPI1', 'T3_P3', True)
    ui = SynoptiqueMontracIHM.__new__(SynoptiqueMontracIHM)
    ui.ctrl, ui.running, ui.canvas = ctrl, True, Canvas()
    ui.root = SimpleNamespace(after=lambda *a: None)
    for name in ('pilotage_actif_var', 'lbl_status', 'lbl_info', 'troncon_selectionne',
                 'nav_selectionnee', 'lbl_etat_nav'):
        setattr(ui, name, Widget())
    for name in ('capteur_dots', 'capteur_texts', 'stop_dots', 'pi_dots', 'lbls_aig_retour',
                 'troncon_zones', 'navette_items'):
        setattr(ui, name, {})
    ui.aig_ovals = {a[0]: a[0] for a in AIGUILLAGES_POSE}
    ui.aig_pos_texts = {a[0]: a[0]+'text' for a in AIGUILLAGES_POSE}
    ui.robot_boxes = {'T3_P3': ('robot', 'robot_text')}
    ui._rafraichir_ui()
    assert ui.canvas.values['robot']['fill'] == '#27ae60'
    adapter.test_clock[0] += 1
    ctrl.cycle()
    ui._rafraichir_ui()
    assert 'ROS INDISPONIBLE' in ui.lbl_status.cget('text')
    assert ui.lbl_info.cget('text') == 'En attente des observations ROS 2'
    assert ui.canvas.values['robot']['fill'] == '#999999'
    assert ui.canvas.values['nav']['fill'] == '#999999'
    assert 'OBSERVATIONS INDISPONIBLES' in ui.lbl_etat_nav.cget('text')
    refresh(adapter)
    ctrl.cycle()
    ui._rafraichir_ui()
    assert 'ROS PRET' in ui.lbl_status.cget('text') and ui.lbl_info.cget('text') == ''
    assert not ctrl.pilotage_actif
    # Un message utilisateur plus récent ne doit pas être effacé à la reconnexion.
    ui._displayed_error = 'ancienne erreur'
    ui.lbl_info.config(text='DESTINATION VALIDEE')
    ui._rafraichir_ui()
    assert ui.lbl_info.cget('text') == 'DESTINATION VALIDEE'
    assert not any(c.calls for c in adapter.clients.values())
