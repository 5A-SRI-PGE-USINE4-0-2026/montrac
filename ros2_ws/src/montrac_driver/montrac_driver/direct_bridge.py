"""Worker direct sérialisé ; lecture seule après une écriture incertaine."""
from concurrent.futures import Future
import fcntl
import json
import os
from pathlib import Path
from threading import Event, Lock, Thread
import time
from pymodbus.client import ModbusTcpClient
from .direct_config import blocks, services, validate, observations


class DirectBridge:
    def __init__(self, config, uncertainty_path, client_factory=ModbusTcpClient):
        self.config=validate(config)
        self.path=Path(uncertainty_path)
        if not self.path.is_absolute(): raise ValueError('Chemin incertitude absolu obligatoire')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.guard=self.path.with_suffix(self.path.suffix+'.lock').open('a')
        try: fcntl.flock(self.guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            self.guard.close(); raise
        self.factory=client_factory
        self.client=None
        self.lock=Lock(); self.stop_event=Event(); self.job=None; self.busy=False
        self.values={}; self.sample_at=0.; self.connected=False; self.error='Initialisation'
        self.uncertain=self.path.exists()
        self.thread=Thread(target=self._run,name='montrac-direct',daemon=False)

    def start(self): self.thread.start()

    def submit(self, service, value):
        future=Future()
        with self.lock:
            if service not in services(self.config) or type(value) is not bool:
                future.set_result((False,'Requête invalide'))
            elif self.busy or self.uncertain or self.stop_event.is_set():
                future.set_result((False,'Occupé, arrêté ou commande incertaine ; aucune écriture'))
            else:
                self.busy=True; self.job=(service,value,future)
        return future

    def snapshot(self):
        with self.lock:
            age=time.monotonic()-self.sample_at
            valid=self.connected and age <= self.config['stale_s']
            return (dict(self.values) if valid else {}, dict(connected=self.connected,
                    fresh=valid,age_s=age if self.sample_at else None,simulated=True,
                    uncertain=self.uncertain,error=self.error))

    def _checked(self, response):
        if response is None or response.isError(): raise IOError(f'Erreur Modbus : {response}')
        return response

    def _mark(self, payload):
        # État durable AVANT tout appel susceptible de transmettre l'ordre.
        with self.path.open('x') as stream:
            json.dump(payload,stream); stream.flush(); os.fsync(stream.fileno())
        self._sync_dir()
        with self.lock: self.uncertain=True

    def _sync_dir(self):
        fd=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)

    def _command(self, service, value):
        group,name=services(self.config)[service]; item=self.config[group][name]
        active=int(item['active_high']); inactive=1-active
        delta=self.config['mw_to_pdu_delta']
        if group == 'switches':
            address=item['right_mw']+delta
            words=[active,inactive] if value else [inactive,active]
        else:
            address=item['command_mw']+delta; words=[active if value else inactive]
        self._mark(dict(service=service,value=value,address=address,words=words))
        # Un seul FC16 : aucun effacement séparé, impulsion ou répétition implicite.
        response=self._checked(self.client.write_registers(address,words,device_id=self.config['unit_id']))
        if response.address != address or response.count != len(words):
            raise IOError('Écho écriture invalide ; résultat incertain')
        self.path.unlink(); self._sync_dir()
        with self.lock: self.uncertain=False
        return True,'Transmission Modbus confirmée ; acceptation automate et exécution physique inconnues'

    def _poll(self):
        observed_at=time.monotonic()  # Âge conservateur du début du cycle multibloc.
        c=self.config; delta=c['mw_to_pdu_delta']; observed=observations(c)
        addresses={n:i['feedback_mw']+delta for n,i in observed.items() if i['feedback_mw'] is not None}
        raw={}
        for start,count in blocks(addresses.values()):
            response=self._checked(self.client.read_holding_registers(start,count=count,device_id=c['unit_id']))
            if len(response.registers) != count: raise IOError('Lecture tronquée')
            raw.update(zip(range(start,start+count),response.registers))
        values={}; invalid=[]
        for name,addr in addresses.items():
            if raw[addr] not in (0,1): invalid.append(name); continue
            values[name]=bool(raw[addr]) == observed[name]['active_high']
        for name in c['switches']:
            if values.get(name+'/right') and values.get(name+'/left'):
                invalid.append(name+': capteurs droite/gauche incohérents')
                values.pop(name+'/right'); values.pop(name+'/left')
        with self.lock:
            self.values=values; self.sample_at=observed_at; self.connected=True
            self.error='; '.join(invalid)

    def _run(self):
        try:
            c=self.config
            self.client=self.factory(c['host'],port=c['port'],timeout=c['timeout'],retries=0)
            while not self.stop_event.is_set():
                with self.lock: job=self.job; self.job=None
                result=None
                try:
                    if not self.client.connected and not self.client.connect(): raise IOError('Connexion indisponible')
                    if job:
                        result=self._command(job[0],job[1])
                    self._poll()
                except Exception as exc:
                    self.client.close()
                    with self.lock:
                        self.connected=False; self.values={}; self.error=str(exc)
                        self.uncertain=self.uncertain or self.path.exists()
                    if job and result is None:
                        result=(False,f'Erreur communication/état ; résultat potentiellement incertain : {exc}')
                finally:
                    if job:
                        with self.lock: self.busy=False
                        # Libérer la réservation avant de répondre au service, afin
                        # qu’un appel explicite suivant ne soit pas refusé par la lecture.
                        job[2].set_result(result)
                self.stop_event.wait(1/c['poll_hz'])
        finally:
            self.stop_event.set()
            if self.client: self.client.close()
            with self.lock:
                self.connected=False; self.values={}
                if self.job:
                    self.job[2].set_result((False,'Arrêt avant transmission')); self.job=None
                self.busy=False

    def stop(self):
        self.stop_event.set()
        if self.thread.ident is not None:
            self.thread.join(timeout=3+30*self.config['timeout'])
            if self.thread.is_alive(): raise RuntimeError('Worker encore actif')
        self.guard.close()
