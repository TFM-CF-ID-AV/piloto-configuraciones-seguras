"""Agente del piloto: validador continuo (bloque A) y clasificador congelado (bloque B).

El colector resuelve la configuracion efectiva con su procedencia, el motor aplica el
predicado del control y omite los controles no aplicables por rol. Una lectura fallida no
produce un hallazgo: tras cuatro fallos seguidos se emite una alerta de cobertura.
"""
import math
import pandas as pd
from validacion import reglas
from validacion.gemelo import SEMANA, lunes_8
from clasificacion import modelo as M
from remediacion.evidencia import trazabilidad

class Agente:
    def __init__(self, gemelo, congelado, evidencia, fin_sombra):
        self.g = gemelo; self.m = congelado['estimador']; self.tau = congelado['tau']
        self.ev = evidencia; self.fin_sombra = fin_sombra
        self.fallos = {p: 0 for p in gemelo.pares}; self.alertas = []
        self.abiertos = {}; self.episodios = []; self.decisiones = []
        self.evaluaciones = 0; self.concordantes = 0
        self.evaluados_semana = {}

    def _clasificar(self, ep, t, valor):
        p = ep['par']; c = self.g.cat[p[1]]; s = self.g.srv[p[0]]
        ent, dias, cad = self.g.entrada_registro(p, t)
        fila = pd.DataFrame([dict(plataforma=s['plat'], familia=c['familia'], severidad=c['severidad_preliminar'],
                                  rol=s['rol'], criticidad=s['criticidad'], expuesto=int(s['expuesto']), error_lectura=0,
                                  ventana_mantenimiento=int(self.g.ventana(p[0], t) is not None),
                                  valor_mas_estricto=int(reglas.mas_estricto(c, valor)), entrada_registro=ent,
                                  dias_hasta_caducidad=dias, entrada_caducada=cad,
                                  semanas_consecutivas=max(1, math.ceil((t - ep['abierto']) / SEMANA + 1e-9)))])
        P = self.m.predict_proba(M.matriz(fila))
        pred = M.decidir(P, self.tau)[0]
        d = dict(t=t, par=p, episodio=ep['id'], clase=pred, p_ir=float(P[0, M.IR]), accionable=pred == 'IR',
                 sombra=t < self.fin_sombra)
        self.decisiones.append(d); ep['decisiones'].append(d)

    def paso(self, t, reevaluacion_semanal):
        for p in self.g.pares:
            val, proc = self.g.leer_efectiva(p, t)
            if val is None:
                self.fallos[p] += 1
                if self.fallos[p] == 4: self.alertas.append(dict(t=t, par=p))
                continue
            self.fallos[p] = 0
            c = self.g.cat[p[1]]
            if not reglas.aplicable(c, self.g.srv[p[0]]['rol']): continue
            self.evaluaciones += 1; semana = t // SEMANA + 1
            self.evaluados_semana.setdefault(semana, set()).add(p)
            conf = reglas.conforme(c, val)
            self.concordantes += (conf == (self.g.estado_verdadero(p, t) == 'C'))
            ep = self.abiertos.get(p)
            if not conf and ep is None:
                ep = dict(id=f'EP{len(self.episodios) + 1:04d}', par=p, abierto=t, cerrado=None, valor=val,
                          procedencia=proc, decisiones=[])
                self.episodios.append(ep); self.abiertos[p] = ep; self._clasificar(ep, t, val)
            elif not conf and (val != ep['valor'] or reevaluacion_semanal):
                ep['valor'] = val; ep['procedencia'] = proc; self._clasificar(ep, t, val)
            elif conf and ep is not None:
                ep['cerrado'] = t; self._cerrar(ep); del self.abiertos[p]

    def _cerrar(self, ep):
        c = self.g.cat[ep['par'][1]]; ult = ep['decisiones'][-1]
        self.ev.anadir(dict(tipo='E1', episodio=ep['id'], servidor=ep['par'][0], control=ep['par'][1],
                            valor_observado=ep['valor'], procedencia=ep['procedencia'], clasificacion=ult['clase'],
                            p_ir=round(ult['p_ir'], 4), decision='solo lectura: notificacion' if ult['accionable'] else 'solo lectura: sin accion',
                            abierto=ep['abierto'], cerrado=ep['cerrado'], trazabilidad=trazabilidad(c)))

    def cerrar_pendientes(self, t):
        for p, ep in list(self.abiertos.items()):
            ep['cerrado'] = None; self._cerrar(ep)
