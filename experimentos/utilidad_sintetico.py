"""Salto entre el historico sintetico y el gemelo (Tabla 37) y analisis de la sensibilidad (C17)."""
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
