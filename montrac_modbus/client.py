"""Client PyModbus réutilisable, sans rclpy et sans rejeu d'écriture."""
from threading import RLock
import time
import math
from uuid import UUID, uuid4

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

from .journal import CommandJournal, JournalError
from .protocol import (Acceptance, Command, CommandType, CommunicationError, Direction,
                       Execution, Flags, ProtocolError, Snapshot, StaleData, UncertainCommand)
from .register_map import BASE, R, STATUS_WORDS, DEVICE_ID, REGISTER_COUNT
from .endpoint import local_endpoint


class MontracClient:
    def __init__(self, *, host="127.0.0.1", port=15020, journal_path=None,
                 initialize=False, timeout=0.5, poll_s=0.02, stale_s=1.0, sync_timeout=2.0):
        local_endpoint(host, port)
        if any(not math.isfinite(v) or v <= 0 for v in (timeout, poll_s, stale_s, sync_timeout)):
            raise ValueError("Délais strictement positifs requis")
        self._lock = RLock()
        self.poll_s = poll_s
        self.stale_s = stale_s
        self.sync_timeout = sync_timeout
        self.tcp = ModbusTcpClient(host, port=port, timeout=timeout, retries=0)
        self.journal = (CommandJournal(journal_path, f"{host}:{port}/{DEVICE_ID}", initialize=initialize)
                        if journal_path is not None else None)
        self.last_snapshot = None
        self._heartbeat = None
        self._heartbeat_changed_at = None
        self._live = False
        self.write_attempts = []
        # PREPARED prouve que l'étape durable COMMIT_POSSIBLE n'a pas eu lieu.
        if self.journal and (pending := self.journal.pending()) and pending["stage"] == "PREPARED":
            self.journal.update(pending["request_id"], "NOT_SENT", "Préparation interrompue, aucun commit autorisé")

    def connect(self):
        with self._lock:
            if not self.tcp.connect():
                raise CommunicationError("Connexion au faux PLC impossible")
        return self

    def disconnect(self):
        with self._lock:
            self.tcp.close()
            self._live = False

    def reconnect(self):
        self.disconnect()
        return self.connect()  # Ne lit ni ne réémet aucun ordre.

    def close(self):
        self.disconnect()
        if self.journal:
            self.journal.close()

    def __enter__(self):
        try:
            return self.connect()
        except BaseException:
            self.close()
            raise

    def __exit__(self, *_):
        self.close()

    @property
    def pending(self):
        return self.journal.pending() if self.journal else None

    @property
    def data_age(self):
        if self.last_snapshot is None or self._heartbeat_changed_at is None:
            return float("inf")
        return time.monotonic() - min(self.last_snapshot.observed_at, self._heartbeat_changed_at)

    @property
    def stale(self):
        return not self._live or not self.tcp.connected or self.data_age > self.stale_s

    def _uncertain(self, detail):
        if pending := self.pending:
            self.journal.update(pending["request_id"], "INDETERMINATE", detail)

    def read_registers(self, address, count):
        if count <= 0 or address < BASE or address + count > BASE + REGISTER_COUNT:
            raise ValueError("Lecture hors cartographie")
        with self._lock:
            try:
                response = self.tcp.read_holding_registers(address, count=count, device_id=DEVICE_ID)
                if response.isError():
                    raise CommunicationError(f"Exception Modbus : {response}")
                if len(response.registers) != count:
                    raise ProtocolError("Réponse Modbus tronquée")
                return response.registers
            except (OSError, ModbusException, CommunicationError, ProtocolError) as exc:
                self.disconnect()
                self._uncertain(str(exc))
                if isinstance(exc, ProtocolError):
                    raise
                raise CommunicationError(str(exc)) from exc

    def read_snapshot(self, timeout=1.0):
        if not 0 < timeout <= 1.0:
            raise ValueError("Acquisition bornée à une seconde")
        deadline = time.monotonic() + timeout
        with self._lock:
            while time.monotonic() < deadline:
                before = self.read_registers(R.SNAPSHOT, 1)[0]
                words = self.read_registers(R.SNAPSHOT, STATUS_WORDS)
                after = self.read_registers(R.SNAPSHOT, 1)[0]
                if time.monotonic() <= deadline and before == words[0] == after and not before % 2:
                    try:
                        snapshot = Snapshot.decode(words)
                    except ProtocolError as exc:
                        self._uncertain(str(exc))
                        raise
                    heartbeat = (snapshot.boot_id, snapshot.heartbeat)
                    if self._heartbeat is None or heartbeat[0] != self._heartbeat[0]:
                        self._live = False
                        self._heartbeat_changed_at = snapshot.observed_at
                    elif heartbeat != self._heartbeat:
                        self._live = True
                        self._heartbeat_changed_at = snapshot.observed_at
                    self._heartbeat = heartbeat
                    self.last_snapshot = snapshot
                    return snapshot
                time.sleep(min(self.poll_s, max(0, deadline - time.monotonic())))
        self._uncertain("Instantané incohérent")
        raise ProtocolError("Aucun instantané cohérent dans le délai")

    def synchronize(self, timeout=2.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            snapshot = self.read_snapshot(timeout=min(1.0, max(0.001, deadline - time.monotonic())))
            if not self.stale:
                return snapshot
            time.sleep(min(self.poll_s, max(0, deadline - time.monotonic())))
        self._uncertain("Compteur de vie immobile")
        raise StaleData("Aucune preuve de vie récente de l'automate")

    def _write(self, address, values):
        # Deux formes seulement ; jamais de retry applicatif.
        if address == BASE and len(values) == 7:
            self.write_attempts.append((16, int(address)))
            response = self.tcp.write_registers(address, values, device_id=DEVICE_ID)
        elif address == R.COMMIT and len(values) == 1 and values[0] in (0, 1):
            self.write_attempts.append((6, int(address)))
            response = self.tcp.write_register(address, values[0], device_id=DEVICE_ID)
        else:
            raise ValueError("Écriture hors boîte de commande")
        if response.isError():
            raise CommunicationError(f"Exception d'écriture Modbus : {response}")

    def submit(self, direction, *, equipment_id=1, request_id=None):
        direction = Direction(direction)  # Refus local avant toute écriture.
        if equipment_id != 1:
            raise ValueError("D1 simule exclusivement A1")
        request_id = str(UUID(str(request_id))) if request_id is not None else str(uuid4())
        if not UUID(request_id).int:
            raise ValueError("UUID nul interdit")
        payload = (int(CommandType.SWITCH), equipment_id, int(direction))
        with self._lock:
            if not self.journal:
                raise JournalError("Journal durable requis pour commander")
            if existing := self.journal.lookup(request_id):
                if existing["command"].payload != payload:
                    raise ValueError("UUID déjà associé à une autre charge")
                return existing["command"]  # Consultation uniquement, même incertain.
            if self.pending:
                raise UncertainCommand("Commande active/non résolue : aucun nouvel envoi")
            snapshot = self.synchronize(timeout=self.sync_timeout)
            if (snapshot.flags & (Flags.READY | Flags.REMOTE) != (Flags.READY | Flags.REMOTE)
                    or snapshot.flags & (Flags.BUSY | Flags.FAULT)):
                raise ProtocolError("Automate indisponible, occupé ou en défaut")
            command = self.journal.allocate(request_id, snapshot.boot_id, snapshot.ack_id, payload)
            try:
                self._write(BASE, command.encode())
            except (OSError, ModbusException, CommunicationError) as exc:
                self.journal.update(request_id, "NOT_SENT", f"Préparation échouée : {exc}")
                self.disconnect()
                raise CommunicationError(str(exc)) from exc
            # Cette transaction doit réussir avant l'appel TCP de commit.
            self.journal.update(request_id, "COMMIT_POSSIBLE")
            try:
                self._write(R.COMMIT, [1 - snapshot.consumed_commit])
            except (OSError, ModbusException, CommunicationError) as exc:
                self._uncertain(f"Réponse de commit absente : {exc}")
                self.disconnect()
                raise UncertainCommand("Commit possiblement transmis ; réconcilier sans renvoi") from exc
            self.journal.update(request_id, "TRANSMITTED")
            return command

    def _observe(self, snapshot, command):
        if snapshot.boot_id != command.boot_id:
            self._uncertain("Époque automate changée")
            raise UncertainCommand("Redémarrage PLC : résultat antérieur inconnu")
        if not snapshot.matches(command):
            return False
        if (snapshot.execution == Execution.DONE
                and snapshot.positions[0] != command.target):
            self._uncertain("DONE sans position cible")
            raise ProtocolError("Fin sans position cible détectée")
        pending = self.pending
        if pending and pending["command"] == command:
            self.journal.update(pending["request_id"], snapshot.execution.name)
        return True

    def _wait(self, command, *, terminal, timeout, progress=None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                snapshot = self.read_snapshot(timeout=min(1.0, max(.001, deadline - time.monotonic())))
                # Une lecture commencée à temps peut terminer après l'échéance.
                # Ne pas clôturer le journal ni annoncer un succès tardif : réconcilier ensuite.
                if time.monotonic() >= deadline:
                    self._uncertain("Délai dépassé pendant la lecture")
                    raise UncertainCommand("Délai dépassé ; résultat à réconcilier sans rejeu")
                if self.stale:
                    raise StaleData("Données périmées")
                if self._observe(snapshot, command):
                    if progress:
                        progress(snapshot)
                    if snapshot.execution.terminal or not terminal:
                        return snapshot
            except (CommunicationError, ProtocolError) as exc:
                self._uncertain(str(exc))
                raise UncertainCommand("Suivi interrompu ; aucun rejeu") from exc
            time.sleep(min(self.poll_s, max(0, deadline - time.monotonic())))
        self._uncertain("Délai d'exécution" if terminal else "Délai d'acquittement")
        raise UncertainCommand("Délai dépassé ; résultat inconnu")

    def wait_ack(self, command, timeout=2.0, progress=None):
        return self._wait(command, terminal=False, timeout=timeout, progress=progress)

    def wait_result(self, command, timeout=3.0, progress=None):
        return self._wait(command, terminal=True, timeout=timeout, progress=progress)

    def reconcile(self, timeout=2.0):
        """Lecture seule ; pas de reset, de nouvelle clé ou de nouvel ordre."""
        with self._lock:
            snapshot = self.synchronize(timeout)
            if pending := self.pending:
                self._observe(snapshot, pending["command"])
            return snapshot
