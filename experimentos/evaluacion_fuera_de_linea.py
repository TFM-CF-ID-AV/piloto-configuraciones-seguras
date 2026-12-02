"""Evaluacion fuera de linea del clasificador sobre el historico sintetico (OE4).

Cronologia explicita (respuesta al comentario C16 del director):
  1. Desarrollo: modelos entrenados con los ciclos 1-14 (etiqueta historica).
  2. Seleccion de modelo y umbral: muestra auditada de 400 hallazgos de los ciclos 15-20.
  3. Evaluacion sintetica inicial: modelos reentrenados con 1-20 y probados en 21-26.
  4. Ajuste del umbral del piloto: regla declarada de antemano (si la sensibilidad critica y alta
     en la prueba queda por debajo de 0,95 con objetivo 0,97, el piloto usa objetivo 0,99).
  5. Congelacion: modelo reentrenado con los 26 ciclos, serializado y sellado con SHA-256.
  6. E1 carga el modelo congelado y comprueba su resumen antes de ejecutarse.
"""
import json, os, pickle, hashlib, time
import numpy as np, pandas as pd
from clasificacion import modelo as M
from comun import generador_sintetico as G
from experimentos import estadistica as E

MODELOS = ['regresion_logistica', 'bosque_aleatorio', 'xgboost']
SEMILLA = 2026

def _ahora(): return time.strftime('%Y-%m-%dT%H:%M:%S')

def muestra_auditada(df, n=400, semilla=SEMILLA):
    pool = df[(df.ciclo >= 15) & (df.ciclo <= 20)]
    return pool.sample(n=n, random_state=semilla)

def protocolo(df, objetivo_ca=0.97, n_aud=400, semilla=SEMILLA, modelos=MODELOS, cache=None):
    """Protocolo principal. Devuelve metricas por modelo, umbrales y modelos entrenados."""
    dev = df[df.ciclo <= 14]; tr = df[df.ciclo <= 20]; te = df[df.ciclo >= 21]
    aud = muestra_auditada(df, n_aud, semilla)
    res = {}
    for nombre in modelos:
        m14 = cache[(nombre, 14)] if cache else M.entrenar(nombre, dev)
        m20 = cache[(nombre, 20)] if cache else M.entrenar(nombre, tr)
        p_aud = M.probas(m14, aud)[:, M.IR]
        tau = M.elegir_umbral(p_aud, aud, objetivo_ca)
        red_aud = M.metricas(aud, M.decidir(M.probas(m14, aud), tau))['reduccion_fp']
        P = M.probas(m20, te)
        met = M.metricas(te, M.decidir(P, tau), P[:, M.IR])
        res[nombre] = dict(tau=tau, reduccion_fp_auditada=red_aud, prueba=met, _m14=m14, _m20=m20)
    return res, aud, te

def ic_reduccion(te, pred, B=2000):
    """Intervalo de la reduccion de falsos positivos por remuestreo de pares servidor-control."""
    fp = (te.etiqueta_verdadera == 'FP').values; regla = M.accionable_regla(te).values; acc = pred == 'IR'
    grupos = (te.servidor + '|' + te.control).values
    def f(idx):
        a = (fp[idx] & regla[idx]).sum(); b = (fp[idx] & acc[idx]).sum()
        return (a - b) / a if a else np.nan
    v = E.bootstrap_conglomerados(f, grupos, B)
    return float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))

def curva_umbral(m, te):
    P = M.probas(m, te); filas = []
    for tau in np.arange(0.02, 0.96, 0.01):
        mt = M.metricas(te, M.decidir(P, tau))
        filas.append(dict(tau=round(float(tau), 2), sens_ca=mt['sens_ca'], reduccion_fp=mt['reduccion_fp']))
    return filas

def shap_lr(m, te, n=2000, semilla=SEMILLA):
    """Atribucion lineal (SHAP exacto para modelo lineal) sobre la puntuacion de la clase IR."""
    X = M.matriz(te.sample(n=min(n, len(te)), random_state=semilla))
    esc, lr = m.steps[0][1], m.steps[-1][1]
    Z = esc.transform(X); fondo = Z.mean(axis=0)
    phi = (Z - fondo) * lr.coef_[M.IR]
    return _agrupar(np.abs(phi).mean(axis=0), X.columns)

def shap_xgb(m, te, n=2000, semilla=SEMILLA):
    import shap
    X = M.matriz(te.sample(n=min(n, len(te)), random_state=semilla))
    sv = shap.TreeExplainer(m).shap_values(X)
    sv = sv[:, :, M.IR] if np.ndim(sv) == 3 else np.asarray(sv[M.IR])
    return _agrupar(np.abs(sv).mean(axis=0), X.columns)

def _agrupar(valores, columnas):
    s = pd.Series(valores, index=columnas).groupby(lambda c: M.grupo_variable(c)).sum()
    return (s / s.sum()).sort_values(ascending=False).round(4).to_dict()

def sellar(obj, ruta):
    with open(ruta, 'wb') as f: pickle.dump(obj, f)
    h = hashlib.sha256(open(ruta, 'rb').read()).hexdigest()
    return h

def main(salida, ruta_hist):
    os.makedirs(salida, exist_ok=True); cron = []
    df = pd.read_csv(ruta_hist)
    # 1-3. desarrollo, seleccion y evaluacion sintetica inicial
    hp = M.seleccionar_hiperparametros(df[df.ciclo <= 14])
    cron.append(dict(etapa='1-desarrollo', momento=_ahora(), detalle='hiperparametros por validacion cruzada agrupada en los ciclos 1-14; modelos entrenados con 1-14',
                     hiperparametros={n: v['elegido'] for n, v in hp.items()}))
    res, aud, te = protocolo(df)
    sel = max(MODELOS, key=lambda n: res[n]['reduccion_fp_auditada'])
    cron.append(dict(etapa='2-seleccion', momento=_ahora(), modelo=sel,
                     criterio='mayor reduccion de falsos positivos en la muestra auditada',
                     reducciones_auditadas={n: round(res[n]['reduccion_fp_auditada'], 4) for n in MODELOS}))
    P_sel = M.probas(res[sel]['_m20'], te); pred_sel = M.decidir(P_sel, res[sel]['tau'])
    ic_red = ic_reduccion(te, pred_sel)
    ms = res[sel]['prueba']; ic_sens = E.clopper_pearson(ms['tp_ca'], ms['n_ca'])
    regla = M.accionable_regla(te).values; fp = (te.etiqueta_verdadera == 'FP').values
    b = int((fp & regla & (pred_sel != 'IR')).sum()); c = int((fp & ~regla & (pred_sel == 'IR')).sum())
    cron.append(dict(etapa='3-evaluacion_sintetica', momento=_ahora(), modelo=sel,
                     sens_ca_prueba=round(ms['sens_ca'], 4), reduccion_fp_prueba=round(ms['reduccion_fp'], 4)))
    regla_rest = {n: dict(tau=0.0, prueba=M.metricas(te, np.where(M.accionable_regla(te), 'IR', 'FP')))}  if False else None
    # 4. ajuste del umbral del piloto con regla declarada de antemano
    objetivo_piloto = 0.99 if ms['sens_ca'] < 0.95 else 0.97
    p_aud14 = M.probas(res[sel]['_m14'], aud)[:, M.IR]
    tau_piloto = M.elegir_umbral(p_aud14, aud, objetivo_piloto)
    met_piloto_prueba = M.metricas(te, M.decidir(P_sel, tau_piloto))
    cron.append(dict(etapa='4-ajuste_umbral', momento=_ahora(),
                     regla='si sens. critica y alta en prueba < 0,95 con objetivo 0,97, objetivo del piloto = 0,99',
                     se_activo=bool(objetivo_piloto == 0.99), objetivo_piloto=objetivo_piloto, tau_piloto=tau_piloto,
                     sens_ca_prueba_con_tau_piloto=round(met_piloto_prueba['sens_ca'], 4),
                     reduccion_fp_prueba_con_tau_piloto=round(met_piloto_prueba['reduccion_fp'], 4)))
    # 5. congelacion
    m26 = M.entrenar(sel, df)
    congelado = dict(modelo=sel, tau=tau_piloto, clases=M.CLASES, variables=M.VARIABLES, estimador=m26)
    h = sellar(congelado, os.path.join(salida, 'modelo_congelado.pkl'))
    cron.append(dict(etapa='5-congelacion', momento=_ahora(), sha256=h, ciclos_entrenamiento='1-26'))

    # tabla principal
    regla_met = M.metricas(te, np.where(M.accionable_regla(te), 'IR', 'FP'))
    tabla = [dict(modelo='regla_referencia', tau=None, **{k: regla_met[k] for k in ('f1_macro', 'sens_ca', 'recall_ir', 'reduccion_fp', 'tenf', 'pa')}, brier=None)]
    for n in MODELOS:
        mt = res[n]['prueba']
        tabla.append(dict(modelo=n, tau=res[n]['tau'], **{k: mt[k] for k in ('f1_macro', 'sens_ca', 'recall_ir', 'reduccion_fp', 'tenf', 'pa', 'brier')}))
    out = dict(particion=dict(entrenamiento=int((df.ciclo <= 20).sum()), prueba=len(te),
                              prueba_fp=int((te.etiqueta_verdadera == 'FP').sum()), prueba_ir=int((te.etiqueta_verdadera == 'IR').sum()),
                              prueba_ev=int((te.etiqueta_verdadera == 'EV').sum()), prueba_ca=ms['n_ca']),
               modelo_seleccionado=sel, reducciones_auditadas={n: res[n]['reduccion_fp_auditada'] for n in MODELOS},
               tabla_protocolo_principal=tabla,
               seleccionado=dict(fp_regla=ms['fp_regla'], fp_modelo=ms['fp_accionables'], ic_reduccion=ic_red,
                                 sens_ca=ms['sens_ca'], tp_ca=ms['tp_ca'], n_ca=ms['n_ca'], ic_sens_ca=ic_sens,
                                 mcnemar_b=b, mcnemar_c=c, mcnemar_p=E.mcnemar_exacta(b, c)),
               punto_piloto=dict(objetivo=objetivo_piloto, tau=tau_piloto, **{k: met_piloto_prueba[k] for k in ('sens_ca', 'reduccion_fp', 'f1_macro', 'pa')}))
    out['hiperparametros'] = hp
    out['curvas'] = {n: curva_umbral(res[n]['_m20'], te) for n in ('regresion_logistica', 'xgboost')}
    out['shap'] = {'regresion_logistica': shap_lr(res['regresion_logistica']['_m20'], te),
                   'xgboost': shap_xgb(res['xgboost']['_m20'], te)}
    json.dump(cron, open(os.path.join(salida, 'cronologia.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(os.path.join(salida, 'evaluacion_fuera_de_linea.json'), 'w'), ensure_ascii=False, indent=1, default=float)
    return out, cron, res

if __name__ == '__main__':
    out, cron, _ = main('resultados/clasificacion', 'resultados/historico/hallazgos.csv')
    for r in out['tabla_protocolo_principal']:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    print('seleccionado:', out['modelo_seleccionado'], '| piloto:', {k: round(v, 3) if isinstance(v, float) else v for k, v in out['punto_piloto'].items()})
    print('IC reduccion:', [round(x, 3) for x in out['seleccionado']['ic_reduccion']], '| IC sens:', [round(x, 3) for x in out['seleccionado']['ic_sens_ca']])
    print('SHAP LR:', list(out['shap']['regresion_logistica'].items())[:5])
    for c in cron: print(c['etapa'], {k: v for k, v in c.items() if k not in ('etapa', 'momento')})
