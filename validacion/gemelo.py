"""Gemelo digital basado en un modelo de estados del segmento de servidores.

No ejecuta Windows Server 2022 ni RHEL 9: cada servidor es un objeto que mantiene, para
cada control, el valor de la fuente principal y, si existe, el de la fuente alternativa con
precedencia. Modela ventanas de mantenimiento, caidas del servicio de administracion remota,
fallos aleatorios de lectura, un registro de excepciones y un calendario de inyeccion sellado.

El agente y el proceso manual solo acceden al gemelo mediante leer_efectiva y leer_principal;
ninguno de los dos puede consultar el calendario ni el estado verdadero.
"""
import hashlib, json
import numpy as np
from comun import catalogo
from validacion import reglas

MIN = 1; HORA = 60; DIA = 1440; SEMANA = 7 * DIA; PASO = 15
SEMANAS_SOMBRA = (1, 2); SEMANAS_COMPLETAS = tuple(range(3, 9)); SEMANAS_TOTALES = 11

SERVIDORES = [  # identificador, plataforma, rol, criticidad, expuesto
 ('W1', 'W', 'controlador de dominio', 'alta', False), ('W2', 'W', 'web', 'alta', True),
 ('W3', 'W', 'aplicacion', 'media', False), ('W4', 'W', 'impresion', 'baja', False),
 ('L1', 'L', 'web', 'alta', True), ('L2', 'L', 'base de datos', 'alta', False),
 ('L3', 'L', 'pasarela', 'media', True), ('L4', 'L', 'aplicacion', 'baja', False),
]

def lunes_8(semana):
    return (semana - 1) * SEMANA + 8 * HORA

class GemeloDigital:
    def __init__(self, semilla=2026, n_eventos=120, n_criticos_altos=72, p_fallo_lectura=0.01):
        ss = np.random.SeedSequence(semilla)
        self.r_conf, self.r_cal, self.r_lec, self.r_man = [np.random.default_rng(s) for s in ss.spawn(4)]
        self.p_fallo = p_fallo_lectura
        self.cat = catalogo.por_id()
        self.srv = {s[0]: dict(zip(('id', 'plat', 'rol', 'criticidad', 'expuesto'), s)) for s in SERVIDORES}
        self.pares = [(s, c['id']) for s in self.srv for c in catalogo.de_plataforma(self.srv[s]['plat'])]
        self.principal = {p: self.cat[p[1]]['valor_referencia'] for p in self.pares}
        self.alternativa = {p: None for p in self.pares}
        self.excepciones = {}        # par -> dict(inicio, fin, registrada)
        self.registro = {}           # par -> fecha de caducidad de la entrada (puede estar vencida)
        self.enriquecimiento = {}    # par -> tipo
        self._configurar()
        self._ventanas_y_caidas()
        self.calendario = self._calendario(n_eventos, n_criticos_altos)
        self.sello = hashlib.sha256(json.dumps(self.calendario, sort_keys=True).encode()).hexdigest()
        self.activos = {}            # par -> evento activo
        self.revertidos = {}

    # ---------- configuracion inicial y enriquecimiento controlado ----------
    def _elegir(self, candidatos, k, excluir):
        cand = [p for p in candidatos if p not in excluir]
        idx = self.r_conf.choice(len(cand), size=k, replace=False)
        return [cand[i] for i in sorted(idx)]

    def _configurar(self):
        usados = set()
        # dos pares no aplicables por rol: cola de impresion en el servidor de impresion y reenvio en la pasarela
        for p in self.pares:
            c = self.cat[p[1]]
            if c['no_aplica_rol'] and c['no_aplica_rol'] == self.srv[p[0]]['rol']:
                self.principal[p] = c['valor_no_conforme']; self.enriquecimiento[p] = 'no_aplicable'; usados.add(p)
        alt = self._elegir([p for p in self.pares if 'A' in self.cat[p[1]]['mec']], 4, usados)
        for p in alt:     # valor efectivo conforme por la fuente alternativa; la principal muestra otro valor
            self.alternativa[p] = self.cat[p[1]]['valor_referencia']
            self.principal[p] = self.cat[p[1]]['valor_no_conforme']; self.enriquecimiento[p] = 'fuente_alternativa'; usados.add(p)
        estr = self._elegir([p for p in self.pares if 'E' in self.cat[p[1]]['mec']], 4, usados)
        for p in estr:
            self.principal[p] = self.cat[p[1]]['valor_estricto']; self.enriquecimiento[p] = 'valor_estricto'; usados.add(p)
        exc = self._elegir([p for p in self.pares if not self.cat[p[1]]['remediable']], 8, usados)
        for i, p in enumerate(exc):     # 8 excepciones vigentes durante todo el piloto, 6 registradas y 2 no
            self.principal[p] = self.cat[p[1]]['valor_no_conforme']
            self.excepciones[p] = dict(inicio=-30 * DIA, fin=(SEMANAS_TOTALES + 8) * SEMANA, registrada=i < 6)
            if i < 6: self.registro[p] = self.excepciones[p]['fin']
            self.enriquecimiento[p] = 'excepcion_registrada' if i < 6 else 'excepcion_sin_registrar'; usados.add(p)
        cad = self._elegir([p for p in self.pares if not self.cat[p[1]]['remediable']], 2, usados)
        for p in cad:     # 2 incumplimientos reales con una entrada de excepcion caducada en el registro
            self.principal[p] = self.cat[p[1]]['valor_no_conforme']; self.registro[p] = -10 * DIA
            self.enriquecimiento[p] = 'entrada_caducada'; usados.add(p)
        self.no_inyectables = usados

    def _ventanas_y_caidas(self):
        """Dos ventanas de 4 h por servidor (3 de las 16 cubren un barrido) y una caida de 2-6 h.
        Las caidas se situan fuera de los barridos, decision conservadora que no favorece al agente."""
        self.ventanas = {s: [] for s in self.srv}; self.caidas = {s: [] for s in self.srv}
        ids = list(self.srv); coincidentes = set(self.r_man.choice(16, size=3, replace=False))
        k = 0
        for s in ids:
            for _ in range(2):
                sem = int(self.r_man.integers(3, 9))
                if k in coincidentes:
                    ini = lunes_8(sem) - int(self.r_man.integers(1, 4)) * HORA
                else:
                    while True:
                        ini = (sem - 1) * SEMANA + int(self.r_man.integers(0, SEMANA // PASO)) * PASO
                        if not any(ini <= lunes_8(w) < ini + 4 * HORA for w in range(1, 12)): break
                transit = {c: bool(self.r_man.random() < 0.6) for c in self._controles_servicio(s)}
                self.ventanas[s].append((ini, ini + 4 * HORA, transit)); k += 1
            while True:
                sem = int(self.r_man.integers(3, 9)); dur = int(self.r_man.integers(2, 7)) * HORA
                ini = (sem - 1) * SEMANA + int(self.r_man.integers(0, SEMANA // PASO)) * PASO
                if not any(ini - 2 * HORA <= lunes_8(w) < ini + dur + 2 * HORA for w in range(1, 12)): break
            self.caidas[s].append((ini, ini + dur))

    def _controles_servicio(self, s):
        return [c['id'] for c in catalogo.de_plataforma(self.srv[s]['plat']) if c['depende_servicio']]

    def _calendario(self, n, n_ca):
        """Calendario de inyeccion: instantes uniformes en las seis semanas completas."""
        inyectables = [p for p in self.pares if p not in self.no_inyectables]
        riesgo = {p: catalogo.nivel_riesgo(self.cat[p[1]]['severidad_preliminar'], self.srv[p[0]]['criticidad'],
                                           self.srv[p[0]]['expuesto']) for p in inyectables}
        grupos = {True: [p for p in inyectables if catalogo.es_critico_o_alto(riesgo[p])],
                  False: [p for p in inyectables if not catalogo.es_critico_o_alto(riesgo[p])]}
        cuotas = [True] * n_ca + [False] * (n - n_ca)
        instantes = np.sort(self.r_cal.uniform(2 * SEMANA, 8 * SEMANA, size=n)).astype(int)
        self.r_cal.shuffle(cuotas)
        ocupado = {}; ev = []
        for i, (t, ca) in enumerate(zip(instantes, cuotas)):
            for _ in range(200):
                p = grupos[ca][int(self.r_cal.integers(len(grupos[ca])))]
                if ocupado.get(p, -1) < t: break
            via_alt = 'A' in self.cat[p[1]]['mec'] and self.r_cal.random() < 0.25
            ocupado[p] = t + 14 * DIA
            ev.append(dict(evento=f'E{i + 1:03d}', servidor=p[0], control=p[1], instante=int(t), via_alternativa=bool(via_alt),
                           riesgo=riesgo[p]))
        return ev

    # ---------- reloj del gemelo ----------
    def avanzar(self, t, decisiones):
        """Aplica inyecciones y reversiones en el instante t. decisiones(evento) -> True si ambos procesos decidieron."""
        for e in self.calendario:
            p = (e['servidor'], e['control'])
            if e['instante'] <= t and e['evento'] not in self.revertidos and p not in self.activos:
                if e['instante'] > t - PASO:   # inyeccion en este paso
                    c = self.cat[p[1]]
                    if e['via_alternativa']: self.alternativa[p] = c['valor_no_conforme']
                    else: self.principal[p] = c['valor_no_conforme']
                    self.activos[p] = e
        for p, e in list(self.activos.items()):
            if t - e['instante'] >= 14 * DIA or decisiones(e):
                c = self.cat[p[1]]
                if e['via_alternativa']: self.alternativa[p] = None
                else: self.principal[p] = c['valor_referencia']
                self.revertidos[e['evento']] = t; del self.activos[p]

    def en_caida(self, s, t):
        return any(a <= t < b for a, b in self.caidas[s])

    def ventana(self, s, t):
        for a, b, tr in self.ventanas[s]:
            if a <= t < b: return tr
        return None

    def _valor(self, p, t, efectivo):
        tr = self.ventana(p[0], t)
        if tr and tr.get(p[1]): return reglas.VALOR_TRANSITORIO, 'servicio'
        if efectivo and self.alternativa[p] is not None: return self.alternativa[p], 'alternativa'
        return self.principal[p], 'principal'

    def leer_efectiva(self, p, t):
        """Lectura del colector del agente: resuelve la precedencia de fuentes. None si falla."""
        if self.en_caida(p[0], t) or self.r_lec.random() < self.p_fallo: return None, None
        return self._valor(p, t, True)

    def leer_principal(self, p, t):
        """Lectura de los scripts del proceso manual emulado: solo la fuente principal."""
        if self.en_caida(p[0], t) or self.r_lec.random() < self.p_fallo: return None, None
        return self._valor(p, t, False)

    def entrada_registro(self, p, t):
        """Lo que ve cualquier proceso en el registro de excepciones: (existe, dias hasta caducidad, caducada)."""
        if p not in self.registro: return 0, 0, 0
        fin = self.registro[p]; return 1, int((fin - t) / DIA), int(fin <= t)

    # ---------- verdad de referencia (solo para la evaluacion) ----------
    def estado_verdadero(self, p, t):
        """'C' conforme, 'D' incumplimiento real, 'X' desviacion cubierta por excepcion vigente."""
        c = self.cat[p[1]]
        if not reglas.aplicable(c, self.srv[p[0]]['rol']): return 'C'
        val = self.alternativa[p] if self.alternativa[p] is not None else self.principal[p]
        if reglas.conforme(c, val): return 'C'
        ex = self.excepciones.get(p)
        return 'X' if ex and ex['inicio'] <= t < ex['fin'] else 'D'
