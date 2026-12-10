"""PLC fictif direct PyModbus. Fichier JSON = injection locale hors interface métier."""
import argparse
import asyncio
from contextlib import suppress
import json
from pathlib import Path
import time
from pymodbus.constants import ExcCodes
from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice
from .direct_config import load_config, validate


class DirectServer:
    def __init__(self,config,*,sensor_file=None,port=None,movement_s=.3,drop_write_response=False):
        self.config=validate(config)
        if port is not None and (type(port) is not int or not (port == 0 or 1024 <= port <= 65535)):
            raise ValueError('Port test invalide')
        self.port=self.config['port'] if port is None else port
        self.sensor_file=Path(sensor_file) if sensor_file else None
        self.movement_s=movement_s; self.drop_write_response=drop_write_response
        self.registers={}; self.pending={}; self.requests=[]; self.frames=[]; self.server=None; self.task=None
        self.commands={}; self.sensors={}
        delta=self.config['mw_to_pdu_delta']
        for name,item in self.config['sensors'].items():
            if item['feedback_mw'] is not None:
                self.sensors[name]=item['feedback_mw']+delta
                self.registers[self.sensors[name]]=int(not item['active_high'])
        for name,item in self.config['switches'].items():
            addr=item['right_mw']+delta
            self.commands[addr]=('switches',name)
            self.registers[addr]=self.registers[addr+1]=int(not item['active_high'])
            self.set_sensor(name+'/left',True)
        for group in ('stops', 'indexers'):
            for name,item in self.config.get(group, {}).items():
                addr=item['command_mw']+delta
                self.commands[addr]=(group,name); self.registers[addr]=int(not item['active_high'])

    def set_sensor(self,name,value):
        if name not in self.sensors or type(value) is not bool: raise ValueError('Capteur/valeur invalide')
        self.registers[self.sensors[name]]=int(value == self.config['sensors'][name]['active_high'])

    def tick(self):
        for name,(due,direction) in list(self.pending.items()):
            if time.monotonic() >= due:
                self.set_sensor(name+'/'+direction,True); del self.pending[name]

    def trace(self, sending, pdu):
        self.frames.append(dict(sending=sending, function=pdu.function_code,
                                address=getattr(pdu,"address",None),
                                registers=list(getattr(pdu,"registers",[]))))
        return pdu

    async def access(self,function,start,address,count,current,values):
        self.tick()
        if values is not None:
            self.requests.append((function,address,list(values)))
            if function != 16 or address not in self.commands: return ExcCodes.ILLEGAL_ADDRESS
            group,name=self.commands[address]; item=self.config[group][name]
            active=int(item['active_high']); inactive=1-active
            if group == 'switches':
                if count != 2 or list(values) not in ([active,inactive],[inactive,active]): return ExcCodes.ILLEGAL_VALUE
                self.set_sensor(name+'/right',False); self.set_sensor(name+'/left',False)
                self.pending[name]=(time.monotonic()+self.movement_s,'right' if values[0] == active else 'left')
            elif count != 1 or values[0] not in (0,1): return ExcCodes.ILLEGAL_VALUE
            self.registers.update(zip(range(address,address+count),values))
            if self.drop_write_response:
                self.drop_write_response=False
                for connection in list(self.server.active_connections.values()): connection.close()
        elif function != 3 or any(a not in self.registers for a in range(address,address+count)):
            return ExcCodes.ILLEGAL_ADDRESS
        for addr,value in self.registers.items(): current[addr-start]=value
        return None

    async def _ticks(self):
        previous=None
        while True:
            self.tick()
            if self.sensor_file and self.sensor_file.exists():
                try:
                    text=self.sensor_file.read_text()
                    if text != previous:
                        data=json.loads(text)
                        if not isinstance(data,dict): raise ValueError('Objet JSON requis')
                        for name,value in data.items(): self.set_sensor(name,value)
                        previous=text
                except (ValueError,OSError) as exc: print(f'Injection refusée : {exc}',flush=True)
            await asyncio.sleep(.01)

    async def start(self):
        end=max(self.registers)+1
        device=SimDevice(id=self.config['unit_id'],simdata=SimData(address=0,values=[0]*end,datatype=DataType.REGISTERS),action=self.access)
        self.server=ModbusTcpServer(device,address=('127.0.0.1',self.port),trace_pdu=self.trace)
        try:
            await self.server.serve_forever(background=True)
            self.port=self.server.transport.sockets[0].getsockname()[1]
            self.task=asyncio.create_task(self._ticks())
        except BaseException:
            await self.stop(); raise

    async def stop(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError): await self.task
        if self.server: await self.server.shutdown()

    async def run(self):
        await self.start()
        print(f'PLC DIRECT FICTIF 127.0.0.1:{self.port}',flush=True)
        try: await asyncio.Event().wait()
        finally: await self.stop()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',required=True); parser.add_argument('--sensor-file',required=True)
    args=parser.parse_args()
    try: asyncio.run(DirectServer(load_config(args.config),sensor_file=args.sensor_file).run())
    except KeyboardInterrupt: pass
