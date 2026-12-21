"""Salto entre el historico sintetico y el gemelo (Tabla 38), comparacion homogenea y analisis de la sensibilidad (C17)."""
import json, os
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score
from comun import catalogo
from clasificacion import modelo as M
from validacion.gemelo import SEMANAS_COMPLETAS

def hallazgos_gemelo(r):
    g = r['gemelo']; filas = []
    for b in r['manual'].barridos:
        if b['semana'] not in SEMANAS_COMPLETAS: continue
        for h in b['hallazgos']:
            p = h['par']; c = g.cat[p[1]]; s = g.srv[p[0]]
            eti = {'C': 'FP', 'D': 'IR', 'X': 'EV'}[h['verdad']]
            filas.append(dict(servidor=p[0], control=p[1], semana=b['semana'], plataforma=s['plat'], familia=c['familia'],
                              severidad=c['severidad_preliminar'], rol=s['rol'], criticidad=s['criticidad'], expuesto=int(s['expuesto']),
                              error_lectura=h['error_lectura'], ventana_mantenimiento=h['ventana'], valor_mas_estricto=h['estricto'],
                              entrada_registro=h['entrada_registro'], dias_hasta_caducidad=h['dias_hasta_caducidad'],
                              entrada_caducada=h['entrada_caducada'], semanas_consecutivas=h['semanas_consecutivas'],
                              etiqueta_verdadera=eti,
                              nivel_riesgo_verdadero=catalogo.nivel_riesgo(c['severidad_preliminar'], s['criticidad'], s['expuesto']) if eti == 'IR' else ''))
    return pd.DataFrame(filas)

def evaluar(gem, congelado):
    out = {}
    regla = np.where(M.accionable_regla(gem), 'IR', 'EV')
    def resumen(pred):
        v = gem.etiqueta_verdadera.values; acc = pred == 'IR'
        return dict(f1_macro=f1_score(v, pred, average='macro', labels=M.CLASES),
                    recall_ir=float((acc & (v == 'IR')).sum() / max((v == 'IR').sum(), 1)),
                    fp_accionables=int((acc & (v == 'FP')).sum()), fp_total=int((v == 'FP').sum()))
    out['regla_referencia'] = resumen(regla)
    P = congelado['estimador'].predict_proba(M.matriz(gem)); out['historico_a_gemelo'] = resumen(M.decidir(P, congelado['tau']))
    g = (gem.servidor + '|' + gem.control).values; pred = np.empty(len(gem), dtype=object)
    for tr, te in GroupKFold(n_splits=5).split(gem, gem.etiqueta_verdadera, g):
        m = M.entrenar('regresion_logistica', gem.iloc[tr], etiqueta='etiqueta_verdadera')
        pred[te] = np.array(M.CLASES)[M.probas(m, gem.iloc[te]).argmax(1)]
    out['gemelo_validacion_cruzada'] = resumen(pred)
    out['composicion'] = gem.etiqueta_verdadera.value_counts().to_dict(); out['n'] = len(gem)
    return out

def comparacion_homogenea(gem, hist, congelado, ruta_cron='resultados/clasificacion/cronologia.json', B=2000, semilla=2026):
    """Tabla 38: los dos modelos con las mismas reglas de decision.

    La comparacion original enfrentaba el modelo entrenado con el historico (umbral conservador
    del piloto) con el entrenado en el gemelo (clase mas probable), de modo que mezclaba el origen
    de los datos con la regla de decision. Aqui se cruzan ambos factores y se anaden dos controles:
    el umbral elegido dentro de los pliegues de entrenamiento del gemelo con el mismo objetivo de
    sensibilidad que en el piloto, y el modelo del historico entrenado con la etiqueta verdadera
    (el del gemelo aprende de ella). Los intervalos remuestrean pares servidor-control con las
    predicciones fijas. Es un analisis posterior a E1: no cambia el modelo congelado ni su umbral.
    """
    C = np.array(M.CLASES); tau = congelado['tau']; v = gem.etiqueta_verdadera.values
    hp = [c for c in json.load(open(ruta_cron)) if c['etapa'] == '1-desarrollo'][0]['hiperparametros']['regresion_logistica']
    M.HIPERPARAMETROS['regresion_logistica'] = hp
    f1 = lambda y, p: f1_score(y, p, average='macro', labels=M.CLASES, zero_division=0)
    def resumen(y, pred):
        acc = pred == 'IR'
        return dict(f1_macro=f1(y, pred), recall_ir=float((acc & (y == 'IR')).sum() / (y == 'IR').sum()),
                    fp_accionables=int((acc & (y == 'FP')).sum()), fp_total=int((y == 'FP').sum()))
    reglas = {'umbral_piloto': lambda P: M.decidir(P, tau), 'clase_mas_probable': lambda P: C[P.argmax(1)]}
    g = (gem.servidor + '|' + gem.control).values
    P_h = congelado['estimador'].predict_proba(M.matriz(gem)); P_g = np.zeros((len(gem), 3))
    interno = np.empty(len(gem), dtype=object); taus = []
    for tr, te in GroupKFold(n_splits=5).split(gem, v, g):
        dtr = gem.iloc[tr]; m = M.entrenar('regresion_logistica', dtr, etiqueta='etiqueta_verdadera'); P_g[te] = M.probas(m, gem.iloc[te])
        P_i = np.zeros((len(tr), 3))
        for a, b in GroupKFold(n_splits=4).split(dtr, v[tr], g[tr]):
            P_i[b] = M.probas(M.entrenar('regresion_logistica', dtr.iloc[a], etiqueta='etiqueta_verdadera'), dtr.iloc[b])
        t = M.elegir_umbral(P_i[:, M.IR], dtr, 0.97); taus.append(t); interno[te] = M.decidir(P_g[te], t)
    te_s = hist[hist.ciclo >= 21]; y_s = te_s.etiqueta_verdadera.values
    P_s = M.probas(M.entrenar('regresion_logistica', hist[hist.ciclo <= 20]), te_s)
    P_hv = M.probas(M.entrenar('regresion_logistica', hist, etiqueta='etiqueta_verdadera'), gem)
    grupos = [np.flatnonzero(g == k) for k in np.unique(g)]; rng = np.random.default_rng(semilla)
    muestras = [np.concatenate([grupos[i] for i in rng.integers(0, len(grupos), len(grupos))]) for _ in range(B)]
    out = dict(tau_piloto=tau, n=len(gem), pares=len(grupos), regla={})
    for k, r in reglas.items():
        ph, pg = r(P_h), r(P_g); d = [f1(v[i], pg[i]) - f1(v[i], ph[i]) for i in muestras]
        out['regla'][k] = dict(particion_sintetica=resumen(y_s, r(P_s)), historico_a_gemelo=resumen(v, ph), gemelo_validacion_cruzada=resumen(v, pg),
                               historico_etiqueta_verdadera_a_gemelo=resumen(v, r(P_hv)),
                               ventaja_f1_entrenar_en_gemelo=f1(v, pg) - f1(v, ph), ic_ventaja_f1=[float(np.percentile(d, q)) for q in (2.5, 97.5)],
                               salto_f1_sintetico_a_gemelo=f1(y_s, r(P_s)) - f1(v, ph))
    ph = reglas['umbral_piloto'](P_h); d = [f1(v[i], interno[i]) - f1(v[i], ph[i]) for i in muestras]
    out['gemelo_umbral_interno'] = dict(umbrales=taus, **resumen(v, interno), ventaja_f1_frente_al_historico=f1(v, interno) - f1(v, ph),
                                        ic_ventaja_f1=[float(np.percentile(d, q)) for q in (2.5, 97.5)])
    return out

def analisis_sensibilidad(tiempos, hist, congelado, ruta_cron='resultados/clasificacion/cronologia.json'):
    """Por que E1 alcanza sensibilidad 1,000 si fuera de linea no llega: perfil de los casos.

    Fuera de linea se usa el mismo modelo que en la evaluacion del apartado 5.1 (regresion
    logistica entrenada con los ciclos 1-20, hiperparametros de la etapa de desarrollo y umbral
    del piloto), no el modelo congelado, que ya vio los ciclos de prueba.
    """
    ca = tiempos[tiempos.riesgo.isin(['Alta', 'Critica'])]
    cron = [json.loads(l) for l in open(ruta_cron)] if ruta_cron.endswith('l') else json.load(open(ruta_cron))
    hp = [c for c in cron if c['etapa'] == '1-desarrollo'][0]['hiperparametros']['regresion_logistica']
    M.HIPERPARAMETROS['regresion_logistica'] = hp
    m20 = M.entrenar('regresion_logistica', hist[hist.ciclo <= 20])
    te = hist[hist.ciclo >= 21]; ir = te[(te.etiqueta_verdadera == 'IR') & te.nivel_riesgo_verdadero.isin(['Alta', 'Critica'])]
    P = M.probas(m20, ir)[:, M.IR]; omit = ir[P <= congelado['tau']]
    return dict(e1_p_ir_min=float(ca.p_ir_primera.min()), e1_p_ir_mediana=float(ca.p_ir_primera.median()),
                e1_semanas_consecutivas='1 (desviaciones recien inyectadas)',
                fuera_de_linea_modelo='regresion logistica, ciclos 1-20, tau del piloto',
                fuera_de_linea_ir_ca=len(ir), fuera_de_linea_omitidos=len(omit),
                omitidos_semanas_consecutivas_mediana=float(omit.semanas_consecutivas.median()) if len(omit) else None,
                todos_semanas_consecutivas_mediana=float(ir.semanas_consecutivas.median()),
                omitidos_con_8_o_mas_semanas=int((omit.semanas_consecutivas >= 8).sum()) if len(omit) else 0,
                omitidos_con_entrada_registro=int((omit.entrada_registro == 1).sum()) if len(omit) else 0,
                omitidos_con_error_lectura=int((omit.error_lectura == 1).sum()) if len(omit) else 0,
                omitidos_por_familia=omit.familia.value_counts().to_dict(),
                p_ir_omitidos_mediana=float(np.median(P[P <= congelado['tau']])) if len(omit) else None)
