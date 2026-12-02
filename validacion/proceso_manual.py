"""Proceso manual emulado (protocolo de referencia del escenario).

Cada lunes a las 08:00 los scripts deterministas leen la fuente principal de los 160 pares y
comparan el valor con la referencia exacta. Los hallazgos con una excepcion registrada y no
vencida se filtran. El informe se publica a las 17:00 del tercer, cuarto o quinto dia habil,
sorteado por ciclo. No hay operador humano: no se modela la duracion de tareas ni el juicio.
"""
import numpy as np
from validacion import reglas
from validacion.gemelo import DIA, HORA

class ProcesoManualEmulado:
    def __init__(self, gemelo, semilla=2026):
        self.g = gemelo; self.rng = np.random.default_rng(np.random.SeedSequence(semilla).spawn(6)[5])
        self.barridos = []; self.racha = {p: 0 for p in gemelo.pares}

    def barrido(self, semana, t):
        hallazgos = []; leidos = 0; concord = 0
        for p in self.g.pares:
            c = self.g.cat[p[1]]
            val, _ = self.g.leer_principal(p, t)
            fallo = val is None
            if not fallo:
                leidos += 1
                verdad_conf = self.g.estado_verdadero(p, t) == 'C'
                concord += (reglas.coincide_referencia(c, val) == verdad_conf)
            if fallo or not reglas.coincide_referencia(c, val):
                ent, dias, cad = self.g.entrada_registro(p, t)
                self.racha[p] += 1
                hallazgos.append(dict(par=p, error_lectura=int(fallo), accionable=not (ent and not cad),
                                      ventana=int(self.g.ventana(p[0], t) is not None),
                                      estricto=int(not fallo and reglas.mas_estricto(c, val)),
                                      entrada_registro=ent, dias_hasta_caducidad=dias, entrada_caducada=cad,
                                      semanas_consecutivas=self.racha[p]))
            else:
                self.racha[p] = 0
        k = int(self.rng.integers(3, 6))                 # dia habil de publicacion
        publicacion = t - 8 * HORA + (k - 1) * DIA + 17 * HORA
        self.barridos.append(dict(semana=semana, t=t, publicacion=publicacion, dia_habil=k, hallazgos=hallazgos,
                                  leidos=leidos, concordantes=concord))

    def publicados(self, t):
        return [b for b in self.barridos if b['publicacion'] <= t]
