"""Ejecucion de las acciones del catalogo cerrado sobre una replica del gemelo.

Cada accion: instantanea, aplicacion del valor en la fuente que determina el valor efectivo,
relectura para verificar, comprobacion de regresion sobre los controles modelados y
reversion a la instantanea si la verificacion falla o aparece una regresion.

Supuestos del simulador (documentados en la memoria): la aplicacion no persiste con
probabilidad P_FALLO (p. ej., un agente local reaplica el valor anterior) y, con probabilidad
P_COLATERAL, la accion altera otro control de la replica.
"""
import copy
from validacion import reglas

P_FALLO = 0.05; P_COLATERAL = 0.02

class Replica:
    def __init__(self, servidor, cat, controles):
        self.srv = servidor; self.cat = cat
        self.principal = {c: cat[c]['valor_referencia'] for c in controles}
        self.alternativa = {c: None for c in controles}

    def efectivo(self, c):
        return self.alternativa[c] if self.alternativa[c] is not None else self.principal[c]

def ejecutar(replica, prop, rng):
    c = prop['control']; ctrl = replica.cat[c]
    foto = (copy.deepcopy(replica.principal), copy.deepcopy(replica.alternativa))
    otros = {k: replica.efectivo(k) for k in replica.principal if k != c}
    if prop['procedencia'] == 'alternativa': replica.alternativa[c] = prop['valor']     # fichero complementario (RHEL)
    else: replica.principal[c] = prop['valor']
    if rng.random() < P_FALLO:                                   # la aplicacion no persiste
        if prop['procedencia'] == 'alternativa': replica.alternativa[c] = ctrl['valor_no_conforme']
        else: replica.principal[c] = ctrl['valor_no_conforme']
    if rng.random() < P_COLATERAL:                               # efecto colateral sobre otro control modelado
        k = sorted(otros)[int(rng.integers(len(otros)))]; replica.principal[k] = replica.cat[k]['valor_no_conforme']
    verificado = bool(reglas.conforme(ctrl, replica.efectivo(c)))
    regresion = [k for k, v in otros.items() if replica.efectivo(k) != v]
    if not verificado or regresion:
        replica.principal, replica.alternativa = foto
        restaurado = all(replica.efectivo(k) == v for k, v in otros.items())
        return dict(resultado='revertido', verificado=verificado, regresion=regresion, restaurado=restaurado)
    return dict(resultado='remediado', verificado=True, regresion=[], restaurado=None)
