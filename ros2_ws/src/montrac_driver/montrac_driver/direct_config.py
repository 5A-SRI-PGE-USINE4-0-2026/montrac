"""Contrat direct : validation sans réseau, adresses exclusivement dans le YAML."""
from copy import deepcopy
import math
import re
import yaml

SWITCHES = ('a1', 'a2', 'a11', 'a12')
INDEXERS = ('pi1', 'pi2', 'pi7', 'pi8')
STOPS = tuple(f'st{x}' for x in (1, 2, 3, 4, 5, 20, 21, 22, 23, 24))
SENSORS = (tuple(f'ps{x}' for x in (1, 2, 3, 4, 5, 20, 21, 22, 23, 24))
           + ('cp1', 'cp2', 'cp9', 'cp10', 'cpi1', 'cpi2', 'cpi7', 'cpi8')
           + tuple(f'{s}/{d}' for s in SWITCHES for d in ('right', 'left')))


def load_config(path, *, executable=True):
    with open(path) as stream:
        return validate(yaml.safe_load(stream), executable=executable)


def validate(raw, *, executable=True):
    c = deepcopy(raw)
    if not isinstance(c, dict) or c.get('profile') not in ('mock', 'hardware_provisional'):
        raise ValueError('Profil inconnu')
    mock = c['profile'] == 'mock'
    if executable and not mock:
        raise ValueError('Profil matériel interdit : contrat et protections non validés')
    if mock and (c.get('host') != '127.0.0.1' or c.get('command_mode') != 'one_hot_latched'):
        raise ValueError('Boucle locale et convention one_hot_latched obligatoires')
    for key, lo, hi in [('port',1024,65535), ('unit_id',1,247)]:
        if type(c.get(key)) is not int or not lo <= c[key] <= hi:
            raise ValueError(key)
    for key in ('poll_hz','timeout','stale_s'):
        v = c.get(key)
        if type(v) not in (int,float) or not math.isfinite(v) or not 0 < v <= 100:
            raise ValueError(key)
    if not isinstance(c.get('namespace'), str) or not re.fullmatch(r'/(?:[A-Za-z_][A-Za-z_0-9]*)(?:/[A-Za-z_][A-Za-z_0-9]*)*', c['namespace']):
        raise ValueError('Namespace absolu invalide')
    delta = c.get('mw_to_pdu_delta')
    if delta is not None and type(delta) is not int:
        raise ValueError('Décalage PDU invalide')
    if mock and delta is None:
        raise ValueError('Décalage PDU requis')
    c.setdefault('indexers', {})
    if c['indexers'] and set(c['indexers']) != set(INDEXERS):
        raise ValueError('Inventaire indexers invalide')
    used = set()
    for group, names, fields in [('switches', SWITCHES, ('right_mw','left_mw')), ('stops', STOPS, ('command_mw',)), ('indexers', tuple(c['indexers']), ('command_mw',)), ('sensors', SENSORS, ('feedback_mw',))]:
        if not isinstance(c.get(group),dict) or set(c[group]) != set(names):
            raise ValueError(f'Inventaire {group} invalide')
        for name, item in c[group].items():
            if not isinstance(item,dict) or type(item.get('active_high')) is not bool:
                raise ValueError(f'Polarité {name}')
            for field in fields:
                if field not in item:
                    raise ValueError(f'Champ absent {name}/{field}')
                v = item[field]
                if v is None:
                    if group != 'sensors': raise ValueError('Commande sans adresse')
                    continue
                if type(v) is not int or not 0 <= v <= 65535 or (delta is not None and not 0 <= v+delta <= 65535) or v in used:
                    raise ValueError(f'Adresse invalide/dupliquée {name}')
                used.add(v)
            if group == 'switches' and item['left_mw'] != item['right_mw'] + 1:
                raise ValueError('Paire contiguë requise pour écriture FC16 atomique')
    return c


def services(c):
    return {**{f'{s}/set_direction': ('switches',s) for s in c['switches']},
            **{f'{s}/set_release': ('stops',s) for s in c['stops']},
            **{f'{s}/set_index': ('indexers',s) for s in c.get('indexers', {})}}


def blocks(addresses):
    result=[]
    for addr in sorted(set(addresses)):
        if result and addr == result[-1][0]+result[-1][1] and result[-1][1] < 125:
            start,count=result[-1]; result[-1]=(start,count+1)
        else: result.append((addr,1))
    return result


def observations(c):
    """Capteurs et valeurs relues des registres de commande, jamais positions ST/PI."""
    return {**c['sensors'], **{
        f'{name}/{suffix}': dict(feedback_mw=item['command_mw'], active_high=item['active_high'])
        for group, suffix in (('stops', 'release_commanded'), ('indexers', 'index_commanded'))
        for name, item in c.get(group, {}).items()}}
