"""Analisis de sensibilidad del clasificador: tamano de la muestra auditada (Tabla 31),
acierto de la etiqueta historica (Tabla 32) y analisis exploratorio de la version 0.2."""
import json, os
import numpy as np, pandas as pd
from clasificacion import modelo as M
from comun import generador_sintetico as G
from experimentos import evaluacion_fuera_de_linea as F

CONFIGS = [('regresion_logistica', .97, n) for n in (200, 400, 800, 1600)] + \
          [('regresion_logistica', .99, n) for n in (400, 800)] + \
          [('xgboost', .97, 400), ('xgboost', .99, 400), ('xgboost', .99, 800)]

def tamano_auditoria(df, reps=20):
    dev = df[df.ciclo <= 14]; tr = df[df.ciclo <= 20]; te = df[df.ciclo >= 21]
    mods = {n: (M.entrenar(n, dev), M.entrenar(n, tr)) for n in ('regresion_logistica', 'xgboost')}
    Pte = {n: M.probas(m20, te) for n, (m14, m20) in mods.items()}
    filas = []
    for nombre, obj, n in CONFIGS:
        res = []
        for r in range(reps):
            aud = F.muestra_auditada(df, n, semilla=1000 + r)
            tau = M.elegir_umbral(M.probas(mods[nombre][0], aud)[:, M.IR], aud, obj)
            mt = M.metricas(te, M.decidir(Pte[nombre], tau)); res.append((tau, mt['sens_ca'], mt['reduccion_fp']))
        a = np.array(res)
        filas.append(dict(modelo=nombre, objetivo=obj, muestra=n, tau_medio=a[:, 0].mean(), sens_media=a[:, 1].mean(),
                          sens_min=a[:, 1].min(), reduccion_media=a[:, 2].mean(), reps_sens_095=float((a[:, 1] >= .95).mean())))
    return pd.DataFrame(filas)

def acierto_etiqueta(semilla=2026):
    filas = []
    for acierto in (0.85, 0.92, 1.00):
        _, df, _, _ = G.generar(semilla, acierto_etiqueta=acierto)
        res, _, _ = F.protocolo(df, modelos=['regresion_logistica'])
        mt = res['regresion_logistica']['prueba']
        filas.append(dict(acierto=acierto, tau=res['regresion_logistica']['tau'], f1_macro=mt['f1_macro'], sens_ca=mt['sens_ca'],
                          reduccion_fp=mt['reduccion_fp'], tenf=mt['tenf'], pa=mt['pa']))
    return pd.DataFrame(filas)

def exploratorio(semilla=2026):
    """Comparacion v0.2 frente a v1.0 (apartado 4.2.4)."""
    out = {}
    for nombre, params in (('v0.2', G.PARAMETROS_V02), ('v1.0', G.PARAMETROS_V1)):
        _, df, p, c = G.generar(semilla, **params)
        por_ciclo = df.groupby(['ciclo', 'etiqueta_verdadera']).size().unstack(fill_value=0)
        tr, te = df[df.ciclo <= 20], df[df.ciclo >= 21]
        d = dict(hallazgos=len(df), ir_ciclo1=int(por_ciclo.loc[1, 'IR']), ir_media_21_26=float(por_ciclo.loc[21:26, 'IR'].mean()),
                 ev_ciclo1=int(por_ciclo.loc[1].get('EV', 0)), ev_media_21_26=float(por_ciclo.loc[21:26].get('EV', pd.Series([0])).mean()),
                 ir_min_ciclo=int(por_ciclo.IR.min()), ir_max_ciclo=int(por_ciclo.IR.max()),
                 pct_ir_entrenamiento=float((tr.etiqueta_verdadera == 'IR').mean()), pct_ir_prueba=float((te.etiqueta_verdadera == 'IR').mean()),
                 pct_ev_entrenamiento=float((tr.etiqueta_verdadera == 'EV').mean()), pct_ev_prueba=float((te.etiqueta_verdadera == 'EV').mean()),
                 ev_con_entrada=float(df[df.etiqueta_verdadera == 'EV'].entrada_registro.mean()),
                 ir_con_entrada=float(df[df.etiqueta_verdadera == 'IR'].entrada_registro.mean()),
                 mecanismos_fp=(df[df.etiqueta_verdadera == 'FP'].mecanismo_fp.value_counts(normalize=True).round(4).to_dict()),
                 mediana_racha={k: float(v) for k, v in df.groupby('etiqueta_verdadera').semanas_consecutivas.median().items()},
                 por_ciclo=por_ciclo.reset_index().to_dict('records'))
        if 'semanas_desde_cambio' in df:
            d['fp_sin_semanas_desde_cambio'] = float(df[df.etiqueta_verdadera == 'FP'].semanas_desde_cambio.isna().mean())
        out[nombre] = d
    return out

def main(salida, ruta_hist):
    os.makedirs(salida, exist_ok=True); df = pd.read_csv(ruta_hist)
    t31 = tamano_auditoria(df); t31.to_csv(os.path.join(salida, 'tabla_tamano_auditoria.csv'), index=False)
    t32 = acierto_etiqueta(); t32.to_csv(os.path.join(salida, 'tabla_acierto_etiqueta.csv'), index=False)
    eda = exploratorio(); json.dump(eda, open(os.path.join(salida, 'exploratorio_v02_v10.json'), 'w'), ensure_ascii=False, indent=1, default=float)
    return t31, t32, eda

if __name__ == '__main__':
    t31, t32, eda = main('resultados/clasificacion', 'resultados/historico/hallazgos.csv')
    print(t31.round(3).to_string()); print(t32.round(3).to_string())
    for k, v in eda.items(): print(k, {a: b for a, b in v.items() if a not in ('por_ciclo',)})
