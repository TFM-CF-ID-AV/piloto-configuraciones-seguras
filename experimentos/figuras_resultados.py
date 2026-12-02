"""Figuras de los capitulos 4 y 5, regeneradas a partir de los resultados."""
import json, os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter, NullFormatter

FUENTE = 'Avenir Next' if any(f.name == 'Avenir Next' for f in fm.fontManager.ttflist) else 'DejaVu Sans'
plt.rcParams.update({'font.family': FUENTE, 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#595959', 'axes.labelcolor': '#262626', 'xtick.color': '#404040', 'ytick.color': '#404040',
                     'savefig.dpi': 220, 'savefig.bbox': 'tight'})
AZUL, VERDE, MORADO, NARANJA, GRIS = '#0098CD', '#2E8B57', '#6B4C9A', '#E08A2E', '#8C8C8C'
def coma(ax, eje='y', dec=1):
    f = FuncFormatter(lambda v, _: f'{v:.{dec}f}'.replace('.', ','))
    (ax.yaxis if eje == 'y' else ax.xaxis).set_major_formatter(f)

HORAS = ([1 / 60, .25, 1, 24, 168], ['1 min', '15 min', '1 h', '1 día', '1 semana'])

def ejes_horas(eje):
    eje.set_ticks(HORAS[0]); eje.set_ticklabels(HORAS[1]); eje.set_minor_formatter(NullFormatter())

COL_ETI = {'IR': '#C0392B', 'EV': NARANJA, 'FP': GRIS}
NOM_ETI = {'IR': 'Incumplimiento real', 'EV': 'Excepcion vigente', 'FP': 'Falso positivo tecnico'}
NOM_MEC = {'fuente_alternativa': 'Fuente alternativa', 'valor_estricto': 'Valor mas estricto', 'lectura': 'Error de lectura',
           'transitorio': 'Estado transitorio', 'no_aplicable': 'No aplicable al rol'}
NOM_VAR = {'semanas_consecutivas': 'Semanas consecutivas', 'familia': 'Familia del control', 'valor_mas_estricto': 'Valor mas estricto',
           'error_lectura': 'Error de lectura', 'criticidad': 'Criticidad', 'entrada_registro': 'Entrada en el registro',
           'entrada_caducada': 'Entrada caducada', 'dias_hasta_caducidad': 'Dias hasta caducidad', 'rol': 'Rol',
           'severidad': 'Severidad', 'ventana_mantenimiento': 'Ventana de mantenimiento', 'expuesto': 'Exposicion a Internet',
           'plataforma': 'Plataforma'}

def _tildes(s):
    rep = {'minimo': 'mínimo', 'Excepcion': 'Excepción', 'tecnico': 'técnico', 'mas ': 'más ', 'Dias': 'Días', 'Exposicion': 'Exposición',
           'Semanas': 'Semanas', 'Criticidad': 'Criticidad'}
    for a, b in rep.items(): s = s.replace(a, b)
    return s

def fig06(eda, out):
    d = eda['v0.2']; pc = pd.DataFrame(d['por_ciclo']).set_index('ciclo')
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw=dict(width_ratios=[1.35, 1], wspace=.55))
    for k in ('FP', 'IR', 'EV'):
        if k in pc: ax[0].plot(pc.index, pc[k], marker='o', ms=3, lw=1.6, color=COL_ETI[k], label=_tildes(NOM_ETI[k]))
    ax[0].set_xlabel('Ciclo semanal'); ax[0].set_ylabel('Hallazgos'); ax[0].set_title('(a) Hallazgos por ciclo (v0.2)', loc='left', fontsize=10)
    ax[0].legend(frameon=False, fontsize=8.5, loc='upper right', bbox_to_anchor=(1, .86))
    m = pd.Series(d['mecanismos_fp']).sort_values()
    ax[1].barh([_tildes(NOM_MEC[k]) for k in m.index], m.values * 100, color=GRIS)
    for i, v in enumerate(m.values): ax[1].text(v * 100 + .6, i, f'{v * 100:.1f} %'.replace('.', ','), va='center', fontsize=8.5)
    ax[1].set_xlabel('% de los falsos positivos técnicos'); ax[1].set_title('(b) Falsos positivos por mecanismo', loc='left', fontsize=10)
    fig.savefig(os.path.join(out, 'exploratorio_v02.png')); plt.close(fig)

def fig07(cal, barr, out):
    from validacion.gemelo import SEMANA, DIA
    fig, ax = plt.subplots(figsize=(11, 3.4))
    ax.axvspan(0, 14, color='#F2F2F2', label='Modo sombra'); ax.axvspan(14, 56, color='#E1F2F9', label='Operación completa')
    ax.axvspan(56, 77, color='#FAFAFA', label='Margen de cierre')
    dias = np.array([e['instante'] for e in cal]) / DIA
    cnt = np.bincount(dias.astype(int), minlength=77)
    ax.bar(np.arange(77) + .5, cnt, width=.8, color=NARANJA, label='Desviaciones inyectadas por día')
    for _, b in barr.iterrows():
        ax.axvline(b.barrido / DIA, color='#404040', lw=.8, ls='--')
        ax.plot([b.publicacion / DIA], [cnt.max() + 1.2], marker='v', color=AZUL, ms=6)
    ax.plot([], [], ls='--', color='#404040', lw=.8, label='Barrido semanal (lunes 08:00)')
    ax.plot([], [], marker='v', ls='', color=AZUL, label='Publicación del informe')
    ax.set_xlim(0, 77); ax.set_xlabel('Día de la simulación'); ax.set_ylabel('Desviaciones')
    ax.legend(frameon=False, fontsize=8, ncol=3, loc='upper center', bbox_to_anchor=(.5, -.22))
    ax.set_title('Calendario simulado del piloto E1 (no es una cronología de operación real)', loc='left', fontsize=10)
    fig.savefig(os.path.join(out, 'calendario_e1.png')); plt.close(fig)

def fig08(off, out):
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for n, col, nom in (('regresion_logistica', AZUL, 'Regresión logística'), ('xgboost', VERDE, 'XGBoost')):
        c = pd.DataFrame(off['curvas'][n]); ax.plot(c.reduccion_fp * 100, c.sens_ca, color=col, lw=1.8, label=nom)
    pp = off['punto_piloto']
    ax.scatter([pp['reduccion_fp'] * 100], [pp['sens_ca']], s=60, color=AZUL, edgecolor='k', zorder=5,
               label=f"Punto del piloto (τ = {pp['tau']:.3f})".replace('.', ','))
    px = next((r for r in off['tabla_protocolo_principal'] if r['modelo'] == 'xgboost'), None)
    if px: ax.scatter([px['reduccion_fp'] * 100], [px['sens_ca']], s=50, color=VERDE, edgecolor='k', zorder=5, marker='s',
                      label=f"XGBoost con su umbral (τ = {px['tau']:.3f})".replace('.', ','))
    ax.axhline(.95, color='#C0392B', lw=1, ls='--'); ax.text(2, .953, 'Meta de sensibilidad 0,95', color='#C0392B', fontsize=8.5)
    ax.axvline(40, color=GRIS, lw=1, ls=':'); ax.text(41, .62, 'Reducción mínima 40 %', color='#595959', fontsize=8.5, rotation=90)
    ax.set_xlabel('Reducción de falsos positivos técnicos (%)'); ax.set_ylabel('Sensibilidad crítica y alta')
    ax.set_ylim(.6, 1.01); coma(ax, 'y', 2); ax.legend(frameon=False, fontsize=8.5, loc='lower left')
    fig.savefig(os.path.join(out, 'umbral_clasificador.png')); plt.close(fig)

def fig09(off, out):
    s = pd.Series(off['shap']['regresion_logistica']).sort_values()
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.barh([_tildes(NOM_VAR.get(k, k)) for k in s.index], s.values * 100, color=AZUL)
    for i, v in enumerate(s.values): ax.text(v * 100 + .4, i, f'{v * 100:.1f} %'.replace('.', ','), va='center', fontsize=8.5)
    ax.set_xlabel('Contribución media absoluta a la puntuación de la clase IR (%)')
    ax.set_title('Atribución de variables del clasificador (no indica causalidad)', loc='left', fontsize=10)
    fig.savefig(os.path.join(out, 'atribucion_variables.png')); plt.close(fig)

def fig10(tm, e1, out):
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw=dict(width_ratios=[1.3, 1]))
    a = tm.agente_min.dropna() / 60; m = tm.manual_min.dropna() / 60
    bp = ax[0].boxplot([a.clip(lower=1 / 120), m], tick_labels=['Agente', 'Proceso manual\nemulado'], widths=.5, patch_artist=True, showfliers=True,
                       medianprops=dict(color='#262626', lw=1.6))
    for p, c in zip(bp['boxes'], (AZUL, GRIS)): p.set_facecolor(c); p.set_alpha(.35)
    ax[0].set_yscale('log'); ejes_horas(ax[0].yaxis); ax[0].set_ylim(1 / 120, 600)
    ax[0].set_ylabel('Tiempo hasta la notificación (escala logarítmica)')
    ax[0].set_title('(a) Tiempo de detección en la simulación', loc='left', fontsize=10)
    ax[0].text(.98, .02, 'Sondeo cada 15 min frente a barrido semanal', transform=ax[0].transAxes, ha='right', fontsize=8, color='#595959')
    h2 = e1['h2']; vals = [h2['tasa_manual'], h2['tasa_validador'], h2['tasa_agente']]
    cols = [GRIS, '#7FC8E6', AZUL]; noms = ['Proceso manual\nemulado', 'Validador\nsin clasificador', 'Sistema\ncompleto']
    ax[1].bar(noms, np.array(vals) * 100, color=cols)
    coma(ax[1], 'y', 0)
    for i, v in enumerate(vals): ax[1].text(i, v * 100 + .25, f'{v * 100:.1f} %'.replace('.', ','), ha='center', fontsize=9)
    ax[1].set_ylabel('Tasa de falsos positivos técnicos (%)')
    ax[1].set_title(f"(b) Falsos positivos sobre {e1['observaciones']['conformes']} observaciones conformes", loc='left', fontsize=10)
    fig.savefig(os.path.join(out, 'resultados_e1.png')); plt.close(fig)

def fig11(e1, out):
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for k, col, nom in (('agente', AZUL, 'Agente'), ('manual', GRIS, 'Proceso manual emulado')):
        c = np.array(e1['km'][k])
        if not len(c): continue
        t = np.concatenate([[1 / 120], np.maximum(c[:, 0], 1 / 120)]); F = np.concatenate([[0], c[:, 1]])
        lo = np.concatenate([[0], c[:, 2]]); hi = np.concatenate([[0], c[:, 3]])
        ax.step(t, F, where='post', color=col, lw=1.8, label=nom); ax.fill_between(t, lo, hi, step='post', color=col, alpha=.15)
    ax.set_xscale('log'); ejes_horas(ax.xaxis); ax.set_xlim(1 / 120, 600); coma(ax, 'y', 1)
    ax.set_xlabel('Tiempo desde la inyección (escala logarítmica)'); ax.set_ylabel('Proporción de desviaciones notificadas')
    ax.set_ylim(0, 1.02); ax.legend(frameon=False, fontsize=8.5, loc='center', bbox_to_anchor=(.58, .55))
    ax.set_title('Curva de Kaplan-Meier del tiempo hasta la detección (eventos no detectados censurados)', loc='left', fontsize=9.5)
    fig.savefig(os.path.join(out, 'kaplan_meier_e1.png')); plt.close(fig)

def main(dir_res, out):
    os.makedirs(out, exist_ok=True)
    eda = json.load(open(os.path.join(dir_res, 'clasificacion', 'exploratorio_v02_v10.json')))
    off = json.load(open(os.path.join(dir_res, 'clasificacion', 'evaluacion_fuera_de_linea.json')))
    e1 = json.load(open(os.path.join(dir_res, 'piloto', 'resultados_e1.json')))
    cal = json.load(open(os.path.join(dir_res, 'piloto', 'calendario_sellado.json')))
    barr = pd.read_csv(os.path.join(dir_res, 'piloto', 'barridos_manuales.csv'))
    tm = pd.read_csv(os.path.join(dir_res, 'piloto', 'eventos_tiempos.csv'))
    fig06(eda, out); fig07(cal, barr, out); fig08(off, out); fig09(off, out); fig10(tm, e1, out); fig11(e1, out)
    return sorted(os.listdir(out))

if __name__ == '__main__':
    print(main('resultados', 'resultados/figuras'))
