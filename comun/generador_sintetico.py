"""Generador del historico sintetico de hallazgos (version 1.0 y prototipo 0.2).

Simulacion basada en modelos: para cada par servidor-control se simula el estado verdadero
de la configuracion con una cadena de Markov de tiempo discreto (conforme, desviado,
desviado con excepcion vigente) y sobre el se aplica la comprobacion determinista del
proceso manual emulado. Los parametros son los de la Tabla 23 de la memoria.

Cada fuente de aleatoriedad usa un flujo independiente (SeedSequence.spawn), de modo que
cambiar el acierto de la etiqueta historica no altera ningun otro sorteo.

Uso: python -m comun.generador_sintetico --salida resultados/historico --semilla 2026
"""
import argparse, json, os, hashlib
import numpy as np
import pandas as pd
from comun import catalogo

PARAMETROS_V1 = dict(
    version='1.0', servidores_windows=240, servidores_rhel=160, ciclos=26, calentamiento=12,
    desviacion_inicial=0.05, deriva=0.003, correccion=0.15, excepcion_al_desviarse=0.12,
    vigencia_min=8, vigencia_max=30, excepcion_anotada=0.75, depuracion=0.50, deteccion=0.97,
    fuente_alternativa=0.05, valor_estricto=0.06, mantenimiento=0.05, lectura_transitoria=0.60,
    error_lectura=0.01, acierto_etiqueta=0.92, incluir_semanas_desde_cambio=False)

# Prototipo 0.2 presentado en la segunda entrega: sin calentamiento y con registro perfecto
PARAMETROS_V02 = dict(PARAMETROS_V1, version='0.2', calentamiento=0, excepcion_anotada=1.0,
                      depuracion=1.0, incluir_semanas_desde_cambio=True)

ROLES = {
 'W': [('controlador de dominio', .05), ('web', .20), ('aplicacion', .30), ('base de datos', .15),
       ('ficheros', .15), ('impresion', .05), ('gestion', .10)],
 'L': [('web', .30), ('aplicacion', .30), ('base de datos', .20), ('pasarela', .05), ('gestion', .15)],
}
P_CRIT_ALTA = {'controlador de dominio': .6, 'base de datos': .6}
P_EXPUESTO = {'web': .6, 'pasarela': .5}

def _inventario(p, rng):
    filas = []
    for plat, n in (('W', p['servidores_windows']), ('L', p['servidores_rhel'])):
        roles, pr = zip(*ROLES[plat])
        for i in range(n):
            rol = rng.choice(roles, p=np.array(pr) / sum(pr))
            pa = P_CRIT_ALTA.get(rol, .2)
            crit = rng.choice(['alta', 'media', 'baja'], p=[pa, (1 - pa) * .67, (1 - pa) * .33])
            exp = bool(rng.random() < P_EXPUESTO.get(rol, .03))
            filas.append(dict(servidor=f'{plat}{i:03d}', plataforma=plat, rol=rol, criticidad=crit, expuesto=exp))
    return pd.DataFrame(filas)

def generar(semilla=2026, **cambios):
    p = dict(PARAMETROS_V1); p.update(cambios)
    ss = np.random.SeedSequence(semilla)
    r_inv, r_par, r_est, r_det, r_lec, r_man, r_eti = [np.random.default_rng(s) for s in ss.spawn(7)]
    inv = _inventario(p, r_inv)
    cat = catalogo.cargar()

    # ---- pares servidor-control y sus propiedades fijas ----
    pares = []
    for s in inv.itertuples():
        for c in cat:
            if c['plat'] != s.plataforma: continue
            pares.append((s.servidor, c['id'], s.Index))
    P = len(pares)
    srv_idx = np.array([x[2] for x in pares]); ctrl = [catalogo.por_id()[x[1]] for x in pares]
    tiene = lambda m: np.array([m in c['mec'] for c in ctrl])
    alt = tiene('A') & (r_par.random(P) < p['fuente_alternativa'])
    estr = tiene('E') & (r_par.random(P) < p['valor_estricto'])
    noap = np.array([bool(c['no_aplica_rol']) and c['no_aplica_rol'] == inv.rol.iloc[i] for c, i in zip(ctrl, srv_idx)])
    dep = tiene('T')

    # ---- dinamica del estado verdadero ----
    C, D, X = 0, 1, 2
    T = p['calentamiento'] + p['ciclos']
    estado = np.where(r_est.random(P) < p['desviacion_inicial'], D, C)
    fin_exc = np.full(P, -1); entrada = np.zeros(P, bool); fin_entrada = np.full(P, -1)
    ultimo_cambio = np.full(P, -10**6); racha = np.zeros(P, int)
    cont = dict(semanas_conformes=0, derivas=0, semanas_corregibles=0, correcciones=0, desviaciones_nuevas=0,
                excepciones=0, excepciones_anotadas=0, obs_desviadas=0, detectadas=0, pares_desviados_ciclo1=0)
    registros = []
    for t in range(T):
        if t > 0:
            u = r_est.random((P, 5))
            caduca = (estado == X) & (fin_exc <= t)
            estado[caduca] = D; ultimo_cambio[caduca] = t
            depurar = caduca & entrada & (u[:, 0] < p['depuracion']); entrada[depurar] = False
            corregible = (estado == D) & ~caduca
            corr = corregible & (u[:, 1] < p['correccion'])
            exportado = t >= p['calentamiento']
            if exportado: cont['semanas_corregibles'] += int(corregible.sum()); cont['correcciones'] += int(corr.sum())
            estado[corr] = C; ultimo_cambio[corr] = t
            dep2 = corr & entrada & (u[:, 2] < p['depuracion']); entrada[dep2] = False
            conf = (estado == C) & ~corr
            der = conf & (u[:, 3] < p['deriva'])
            if exportado: cont['semanas_conformes'] += int(conf.sum()); cont['derivas'] += int(der.sum())
            estado[der] = D; ultimo_cambio[der] = t
            exc = der & (u[:, 4] < p['excepcion_al_desviarse'])
            if exportado: cont['desviaciones_nuevas'] += int(der.sum()); cont['excepciones'] += int(exc.sum())
            if exc.any():
                dur = r_est.integers(p['vigencia_min'], p['vigencia_max'] + 1, size=int(exc.sum()))
                fin_exc[exc] = t + dur; estado[exc] = X
                anota = r_est.random(int(exc.sum())) < p['excepcion_anotada']
                idx = np.where(exc)[0]
                entrada[idx[anota]] = True; fin_entrada[idx[anota]] = fin_exc[idx[anota]]
                if exportado: cont['excepciones_anotadas'] += int(anota.sum())
        # ---- comprobacion determinista del proceso manual emulado ----
        lect = r_lec.random(P) < p['error_lectura']
        mant_srv = r_man.random(len(inv)) < p['mantenimiento']; mant = mant_srv[srv_idx]
        trans = dep & mant & (r_man.random(P) < p['lectura_transitoria'])
        det = r_det.random(P) < p['deteccion']
        desviado = estado != C
        notif = np.where(desviado, lect | det, lect | alt | estr | noap | trans)
        racha = np.where(notif, racha + 1, 0)
        if t < p['calentamiento']: continue
        ciclo = t - p['calentamiento'] + 1
        if ciclo == 1: cont['pares_desviados_ciclo1'] = int(desviado.sum())
        cont['obs_desviadas'] += int(desviado.sum()); cont['detectadas'] += int((desviado & (lect | det)).sum())
        for i in np.where(notif)[0]:
            c = ctrl[i]; s = inv.iloc[srv_idx[i]]
            if estado[i] == C:
                eti = 'FP'
                mec = ('no_aplicable' if noap[i] else 'fuente_alternativa' if alt[i] else 'valor_estricto' if estr[i]
                       else 'transitorio' if trans[i] else 'lectura')
            else:
                eti = 'IR' if estado[i] == D else 'EV'; mec = ''
            riesgo = catalogo.nivel_riesgo(c['severidad_preliminar'], s.criticidad, s.expuesto) if eti == 'IR' else ''
            con_entrada = bool(entrada[i])
            registros.append(dict(
                servidor=s.servidor, control=c['id'], ciclo=ciclo, plataforma=s.plataforma, familia=c['familia'],
                severidad=c['severidad_preliminar'], rol=s.rol, criticidad=s.criticidad, expuesto=int(s.expuesto),
                error_lectura=int(lect[i]), ventana_mantenimiento=int(mant[i]),
                valor_mas_estricto=int(estr[i] and estado[i] == C and not lect[i] and not trans[i]),
                entrada_registro=int(con_entrada),
                dias_hasta_caducidad=int((fin_entrada[i] - t) * 7) if con_entrada else 0,
                entrada_caducada=int(con_entrada and fin_entrada[i] <= t),
                semanas_consecutivas=int(racha[i]),
                semanas_desde_cambio=(int(t - ultimo_cambio[i]) if ultimo_cambio[i] > -10**5 else np.nan),
                mecanismo_fp=mec, etiqueta_verdadera=eti, nivel_riesgo_verdadero=riesgo))
    df = pd.DataFrame(registros)
    # ---- etiqueta historica ruidosa (flujo propio: no altera los demas sorteos) ----
    u1 = r_eti.random(len(df)); u2 = r_eti.random(len(df))
    conf_ir = np.where(u2 < .5, 'FP', 'EV')
    df['etiqueta_historica'] = np.where(u1 < p['acierto_etiqueta'], df.etiqueta_verdadera,
                                        np.where(df.etiqueta_verdadera == 'IR', conf_ir, 'IR'))
    if not p['incluir_semanas_desde_cambio']:
        df = df.drop(columns='semanas_desde_cambio')
    df.insert(0, 'hallazgo', [f'H{i:06d}' for i in range(len(df))])
    cont['hallazgos'] = len(df); cont['observaciones'] = P * p['ciclos']
    cont['acierto_etiqueta_observado'] = float((df.etiqueta_historica == df.etiqueta_verdadera).mean())
    return inv, df, p, cont

def verificacion(p, c):
    """Tabla de verificacion: parametro configurado frente a frecuencia observada."""
    f = lambda a, b: a / b if b else float('nan')
    return [
     ('Deriva semanal', p['deriva'], f(c['derivas'], c['semanas_conformes']), c['semanas_conformes'], 'semanas conformes'),
     ('Correccion semanal', p['correccion'], f(c['correcciones'], c['semanas_corregibles']), c['semanas_corregibles'], 'semanas corregibles'),
     ('Excepcion al desviarse', p['excepcion_al_desviarse'], f(c['excepciones'], c['desviaciones_nuevas']), c['desviaciones_nuevas'], 'desviaciones nuevas'),
     ('Excepcion anotada en el registro', p['excepcion_anotada'], f(c['excepciones_anotadas'], c['excepciones']), c['excepciones'], 'excepciones aprobadas'),
     ('Deteccion de desviaciones', p['deteccion'], f(c['detectadas'], c['obs_desviadas']), c['obs_desviadas'], 'observaciones desviadas'),
     ('Acierto de la etiqueta historica', p['acierto_etiqueta'], c['acierto_etiqueta_observado'], c['hallazgos'], 'hallazgos'),
    ]

def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def main(salida, semilla, version):
    os.makedirs(salida, exist_ok=True)
    params = PARAMETROS_V1 if version == '1.0' else PARAMETROS_V02
    inv, df, p, cont = generar(semilla, **{k: v for k, v in params.items()})
    inv.to_csv(os.path.join(salida, 'inventario_servidores.csv'), index=False)
    df.to_csv(os.path.join(salida, 'hallazgos.csv'), index=False)
    res = dict(semilla=semilla, parametros=p, contadores=cont,
               composicion=df.etiqueta_verdadera.value_counts().to_dict(),
               verificacion=[dict(parametro=a, configurado=b, observado=round(c, 4), base=d, unidad=e)
                             for a, b, c, d, e in verificacion(p, cont)])
    with open(os.path.join(salida, 'resumen_generacion.json'), 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=float)
    return df, res

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--salida', default='resultados/historico')
    a.add_argument('--semilla', type=int, default=2026); a.add_argument('--version', default='1.0')
    x = a.parse_args(); df, res = main(x.salida, x.semilla, x.version)
    print(json.dumps({k: res[k] for k in ('composicion', 'contadores')}, indent=1, ensure_ascii=False))
