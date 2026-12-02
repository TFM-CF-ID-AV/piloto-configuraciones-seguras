"""Modulo de clasificacion de hallazgos (bloque B).

Tres clases: incumplimiento real (IR), excepcion vigente (EV) y falso positivo tecnico (FP).
Decision conservadora: un hallazgo es accionable si P(IR) > tau; si no, se asigna la clase
mas probable entre EV y FP. El nivel de riesgo de los IR lo asigna la regla de contexto
(comun.catalogo.nivel_riesgo), no el modelo.
"""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import f1_score
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier
from comun import catalogo
from comun.generador_sintetico import ROLES

CLASES = ['EV', 'FP', 'IR']; IR = CLASES.index('IR')
CAT = {
 'plataforma': ['W', 'L'],
 'familia': sorted({c['familia'] for c in catalogo.cargar()}),
 'severidad': catalogo.NIVELES,
 'rol': sorted({r for v in ROLES.values() for r, _ in v}),
 'criticidad': ['alta', 'media', 'baja'],
}
NUM = ['expuesto', 'error_lectura', 'ventana_mantenimiento', 'valor_mas_estricto', 'entrada_registro',
       'dias_hasta_caducidad', 'entrada_caducada', 'semanas_consecutivas']
VARIABLES = list(CAT) + NUM            # variables de entrada (Tabla 26)

def matriz(df):
    """Codificacion one-hot con categorias fijas, para que historico y gemelo compartan columnas."""
    cols = {}
    for v, cats in CAT.items():
        for k in cats: cols[f'{v}={k}'] = (df[v].astype(str) == str(k)).astype(float).values
    for v in NUM: cols[v] = df[v].astype(float).values
    return pd.DataFrame(cols)

def grupo_variable(col):
    return col.split('=')[0]

# Rejillas de hiperparametros. Se eligen por validacion cruzada agrupada por pares
# servidor-control sobre los ciclos de desarrollo (1-14), con la perdida logaritmica sobre la
# etiqueta historica como criterio: no se usa la muestra auditada ni la particion de prueba.
REJILLAS = {
 'regresion_logistica': [dict(C=c) for c in (0.1, 1.0, 10.0)],
 'bosque_aleatorio': [dict(min_samples_leaf=k) for k in (1, 5, 20, 50)],
 'xgboost': [dict(max_depth=d, min_child_weight=w) for d in (2, 3, 4) for w in (1, 10)],
}
HIPERPARAMETROS = {n: r[0] for n, r in REJILLAS.items()}   # se sobrescriben con seleccionar_hiperparametros

def crear(nombre, semilla=2026, **hp):
    hp = hp or HIPERPARAMETROS[nombre]
    if nombre == 'regresion_logistica':
        return make_pipeline(StandardScaler(), LogisticRegression(class_weight='balanced', max_iter=3000, C=hp['C']))
    if nombre == 'bosque_aleatorio':
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=hp['min_samples_leaf'],
                                      class_weight='balanced', random_state=semilla, n_jobs=-1)
    if nombre == 'xgboost':
        return XGBClassifier(n_estimators=200, max_depth=hp['max_depth'], min_child_weight=hp['min_child_weight'],
                             learning_rate=0.08, subsample=0.9, colsample_bytree=0.9, random_state=semilla,
                             n_jobs=4, eval_metric='mlogloss')
    raise ValueError(nombre)

def seleccionar_hiperparametros(dev, semilla=2026, pliegues=3):
    """Validacion cruzada agrupada por pares servidor-control (ciclos de desarrollo)."""
    from sklearn.model_selection import GroupKFold
    from sklearn.metrics import log_loss
    X = matriz(dev); y = dev['etiqueta_historica'].map(CLASES.index).values
    g = (dev.servidor + '|' + dev.control).values
    informe = {}
    for nombre, rejilla in REJILLAS.items():
        puntos = []
        for hp in rejilla:
            pl = []
            for tr, va in GroupKFold(n_splits=pliegues).split(X, y, g):
                m = crear(nombre, semilla, **hp)
                if nombre == 'xgboost': m.fit(X.iloc[tr], y[tr], sample_weight=compute_sample_weight('balanced', y[tr]))
                else: m.fit(X.iloc[tr], y[tr])
                pl.append(log_loss(y[va], m.predict_proba(X.iloc[va]), labels=[0, 1, 2]))
            puntos.append((float(np.mean(pl)), hp))
        mejor = min(puntos, key=lambda x: x[0])
        HIPERPARAMETROS[nombre] = mejor[1]
        informe[nombre] = dict(elegido=mejor[1], perdida_log=round(mejor[0], 4),
                               rejilla=[dict(hp=h, perdida_log=round(v, 4)) for v, h in puntos])
    return informe

def entrenar(nombre, df, etiqueta='etiqueta_historica', semilla=2026):
    X = matriz(df); y = df[etiqueta].map(CLASES.index).values
    m = crear(nombre, semilla)
    if nombre == 'xgboost':
        m.fit(X, y, sample_weight=compute_sample_weight('balanced', y))
    else:
        m.fit(X, y)
    return m

def probas(m, df):
    return m.predict_proba(matriz(df))

def decidir(P, tau):
    """Clase predicha con la regla conservadora."""
    resto = np.where(P[:, CLASES.index('EV')] >= P[:, CLASES.index('FP')], 'EV', 'FP')
    return np.where(P[:, IR] > tau, 'IR', resto)

def accionable_regla(df):
    """Regla de referencia del proceso manual: accionable salvo excepcion registrada y no vencida."""
    return ~((df.entrada_registro == 1) & (df.entrada_caducada == 0))

def metricas(df, pred, p_ir=None):
    v = df.etiqueta_verdadera.values; acc = pred == 'IR'
    ir = v == 'IR'; ca = ir & df.nivel_riesgo_verdadero.isin(['Alta', 'Critica']).values
    fp = v == 'FP'; ev = v == 'EV'
    fp_regla = (fp & accionable_regla(df).values).sum(); fp_mod = (fp & acc).sum()
    out = dict(
        f1_macro=f1_score(v, pred, average='macro', labels=CLASES),
        sens_ca=(acc & ca).sum() / max(ca.sum(), 1), n_ca=int(ca.sum()), tp_ca=int((acc & ca).sum()),
        recall_ir=(acc & ir).sum() / max(ir.sum(), 1),
        fp_regla=int(fp_regla), fp_accionables=int(fp_mod),
        reduccion_fp=(fp_regla - fp_mod) / fp_regla if fp_regla else float('nan'),
        tenf=(acc & ev).sum() / max(ev.sum(), 1),
        pa=(acc & ir).sum() / max(acc.sum(), 1),
        n=len(df), n_fp=int(fp.sum()), n_ir=int(ir.sum()), n_ev=int(ev.sum()))
    if p_ir is not None:
        out['brier'] = float(np.mean((p_ir - ir.astype(float)) ** 2))
    return out

def elegir_umbral(p_ir, df_aud, objetivo_ca, objetivo_total=0.95):
    """Mayor tau que en la muestra auditada mantiene ambas sensibilidades."""
    v = df_aud.etiqueta_verdadera.values; ir = v == 'IR'
    ca = ir & df_aud.nivel_riesgo_verdadero.isin(['Alta', 'Critica']).values
    mejor = 0.0
    for tau in np.arange(0.005, 0.995, 0.005):
        acc = p_ir > tau
        s_ca = (acc & ca).sum() / max(ca.sum(), 1); s_all = (acc & ir).sum() / max(ir.sum(), 1)
        if s_ca >= objetivo_ca and s_all >= objetivo_total: mejor = tau
        else: break                     # la sensibilidad no crece al subir tau
    return round(float(mejor), 3)
