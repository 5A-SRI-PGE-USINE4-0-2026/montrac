"""Compatibilité IHM via ROS 2 uniquement. Aucun accès Modbus.

Les méthodes de commande sont synchrones : réservées au thread supervision.
Le thread Tk ne modifie que les intentions de la supervision.
"""
import json
import math
from pathlib import Path
import re
import threading
import time
import os
import fcntl

from rclpy.context import Context
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Bool, String
from std_srvs.srv import SetBool

SWITCHES = ('A1', 'A2', 'A11', 'A12')
STOPS = tuple(f'ST{x}' for x in (1, 2, 3, 4, 5, 20, 21, 22, 23, 24))
INDEXERS = ('PI1', 'PI2', 'PI7', 'PI8')
SENSOR_TOPICS = {n.upper(): n for n in (
    *(f'ps{x}' for x in (1, 2, 3, 4, 5, 20, 21, 22, 23, 24)),
    'cp1', 'cp2', 'cp9', 'cp10', 'cpi1', 'cpi2', 'cpi7', 'cpi8')}
SENSOR_TOPICS.update({f'D{s[1:]}{d}': f'{s.lower()}/{topic}'
                      for s in SWITCHES for d, topic in (('D', 'right'), ('G', 'left'))})
COMMAND_TOPICS = {n: f'{n.lower()}/release_commanded' for n in STOPS}
COMMAND_TOPICS.update({n: f'{n.lower()}/index_commanded' for n in INDEXERS})
SERVICES = {n: f'{n.lower()}/set_release' for n in STOPS}
SERVICES.update({n: f'{n.lower()}/set_index' for n in INDEXERS})


class AutomateConvoyeur:
    def __init__(self, namespace='/conveyor', *, stale_s=.5, service_timeout=2.,
                 uncertainty_path=None, clock=time.monotonic):
        if not re.fullmatch(r'/(?:[A-Za-z_][A-Za-z_0-9]*)(?:/[A-Za-z_][A-Za-z_0-9]*)*', namespace):
            raise ValueError('Namespace ROS invalide')
        if any(not math.isfinite(v) or v <= 0 for v in (stale_s, service_timeout)):
            raise ValueError('Délais invalides')
        self.namespace = namespace
        self.stale_s, self.service_timeout, self.clock = stale_s, service_timeout, clock
        self.lock = threading.RLock()
        self.command_lock = threading.Lock()
        self.samples, self.diagnostic = {}, {}
        self.diagnostic_at = None
        self.last_commands = {}
        self.command_at = {}
        self.error = 'En attente des observations ROS 2'
        self.path = Path(uncertainty_path or Path(__file__).parent / '.runtime' /
                         ('ihm' + namespace.replace('/', '_') + '_uncertainty.json')).resolve()
        self.uncertain = self.path.exists()
        self.running = False
        self.node = self.executor = self.context = self._thread = self.guard = None

    def connect(self) -> bool:
        """Démarre ROS sans attendre DDS ; True = ressources démarrées, pas prêt métier."""
        with self.lock:
            if self.running:
                return True
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.guard = self.path.with_suffix(self.path.suffix + '.lock').open('a')
            try:
                fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.context = Context()
                rclpy.init(context=self.context)
                self.node = Node('ihm_adapter', namespace=self.namespace, context=self.context)
                self.clients = {name: self.node.create_client(SetBool, name) for name in (
                    *(f'{s.lower()}/set_direction' for s in SWITCHES), *SERVICES.values())}
                self.subscriptions = [self.node.create_subscription(
                    Bool, topic, lambda msg, t=topic: self._observe(t, msg.data), 10)
                    for topic in (*SENSOR_TOPICS.values(), *COMMAND_TOPICS.values())]
                self.subscriptions.append(self.node.create_subscription(
                    String, 'connection_state', self._diagnostic, 10))
                self.executor = SingleThreadedExecutor(context=self.context)
                self.executor.add_node(self.node)
                self.running = True
                self._thread = threading.Thread(target=self.executor.spin, name='ihm-ros2', daemon=False)
                self._thread.start()
            except BaseException:
                self.disconnect()
                raise
        return True

    def disconnect(self):
        """Aucune commande de repli ; conserver tout marqueur d'incertitude."""
        self.running = False
        if self.executor:
            if not self.executor.shutdown(timeout_sec=5):
                raise RuntimeError('Executor ROS encore actif')
        if self._thread:
            self._thread.join(timeout=5)
            if self._thread.is_alive():
                raise RuntimeError('Thread ROS encore actif')
        if self.node:
            self.node.destroy_node()
        if self.context and self.context.ok():
            self.context.shutdown()
        if self.guard:
            self.guard.close()
        self.node = self.executor = self.context = self._thread = self.guard = None
        with self.lock:
            self.samples.clear()
            self.diagnostic.clear()
            self.diagnostic_at = None

    def _observe(self, topic, value):
        if type(value) is bool:
            with self.lock:
                self.samples[topic] = (value, self.clock())

    def _diagnostic(self, msg):
        with self.lock:
            try:
                data = json.loads(msg.data)
                age = data['age_s']
                if (type(age) not in (int, float) or not math.isfinite(age) or age < 0
                        or not isinstance(data['available_topics'], list)):
                    raise ValueError('Diagnostic invalide')
                for key in ('connected', 'fresh', 'uncertain', 'simulated'):
                    if type(data[key]) is not bool:
                        raise ValueError('Diagnostic invalide')
                self.diagnostic, self.diagnostic_at = data, self.clock()
            except (ValueError, KeyError, TypeError):
                self.diagnostic, self.diagnostic_at = {}, None

    def _ready(self):
        now = self.clock()
        d = self.diagnostic
        if (not self.running or self.uncertain or self.diagnostic_at is None
                or not d.get('connected') or not d.get('fresh') or d.get('uncertain')):
            return False
        elapsed = now - self.diagnostic_at
        if elapsed > self.stale_s or d['age_s'] + elapsed > self.stale_s:
            return False
        required = set(SENSOR_TOPICS.values()) | set(COMMAND_TOPICS.values())
        return required <= set(d['available_topics']) and all(
            t in self.samples and now - self.samples[t][1] <= self.stale_s for t in required)

    @property
    def connected(self):
        with self.lock:
            return self._ready()

    def getCapteur(self) -> str:
        with self.lock:
            ready = self._ready()
            return json.dumps(dict(connected=ready,
                capteurs={n: int(self.samples[t][0]) for n, t in SENSOR_TOPICS.items()} if ready else {},
                actionneurs={n: int(self.samples[t][0]) for n, t in COMMAND_TOPICS.items()} if ready else {},
                uncertain=self.uncertain or self.diagnostic.get('uncertain', False),
                simulated=self.diagnostic.get('simulated'),
                error='' if ready else self.error or 'Données indisponibles ou périmées'))

    def _sync_dir(self):
        fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _command(self, service, value):
        # Pas de file d'attente et pas de retry, y compris si le service refuse.
        if not self.command_lock.acquire(blocking=False):
            raise RuntimeError('Commande déjà en cours')
        try:
            with self.lock:
                if not self._ready():
                    raise ConnectionError('Observations indisponibles ou incertitude')
                if self.last_commands.get(service) == value:
                    topic = service.replace('/set_release', '/release_commanded').replace('/set_index', '/index_commanded')
                    if (topic in self.samples and self.samples[topic][0] != value
                            and self.clock() - self.command_at[service] > self.service_timeout):
                        raise RuntimeError('Registre relu divergent ; aucun renvoi : ' + service)
                    return True  # transmission précédente seulement, pas confirmation physique
                client = self.clients[service]
                if not client.service_is_ready():
                    self.error = 'Service indisponible : ' + service
                    return False
                with self.path.open('x') as stream:
                    json.dump(dict(service=service, value=value), stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                self._sync_dir()
                self.uncertain = True
            done = threading.Event()
            future = client.call_async(SetBool.Request(data=value))
            future.add_done_callback(lambda _: done.set())
            if not done.wait(self.service_timeout):
                raise TimeoutError('Service sans réponse ; aucun rejeu')
            response = future.result()
            if response is None or not response.success:
                self.error = 'Refus service ; pilotage suspendu : ' + getattr(response, 'message', '')
                return False
            with self.lock:
                self.path.unlink()
                self._sync_dir()
                self.uncertain = False
                self.last_commands[service] = value
                self.command_at[service] = self.clock()
            return True
        except Exception as exc:
            with self.lock:
                self.uncertain = self.uncertain or self.path.exists()
                self.error = str(exc)
            raise
        finally:
            self.command_lock.release()

    def setActionneur(self, actionneur: str | int, valeur: int) -> bool:
        # Compatibilité des noms ; les anciennes adresses entières sont interdites.
        if not isinstance(actionneur, str) or actionneur.strip() not in SERVICES:
            raise ValueError('Nom ST/PI attendu ; adresses interdites')
        return self._command(SERVICES[actionneur.strip()], bool(int(valeur)))

    def setAiguillage(self, aiguillage: str | int) -> bool:
        if not isinstance(aiguillage, str):
            raise ValueError('Nom aiguillage attendu ; adresses interdites')
        parts = aiguillage.strip().split()
        if len(parts) != 2 or parts[0] not in SWITCHES or parts[1] not in ('Droite', 'Gauche'):
            raise ValueError('Aiguillage inconnu')
        return self._command(f'{parts[0].lower()}/set_direction', parts[1] == 'Droite')
