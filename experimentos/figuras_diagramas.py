"""Diagramas de la memoria: arquitectura evaluada (figura 5) y diseno experimental (figura 6)."""
import os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import font_manager as fm

FUENTE = 'Avenir Next' if any(f.name == 'Avenir Next' for f in fm.fontManager.ttflist) else 'DejaVu Sans'
plt.rcParams.update({'font.family': FUENTE, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
PAL = {'azul': ('#0098CD', '#E1F2F9'), 'verde': ('#2E8B57', '#E6F3EC'), 'morado': ('#6B4C9A', '#EEE9F5'),
       'naranja': ('#E08A2E', '#FBEADB'), 'gris': ('#7F7F7F', '#F2F2F2'), 'negro': ('#262626', '#FFFFFF')}

def caja(ax, x, y, w, h, texto='', color='gris', relleno=True, negrita=False, fs=9.5, discontinua=False, lw=1.8, titulo=None):
    borde, fondo = PAL[color]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', lw=lw, ec=borde,
                                fc=fondo if relleno else 'white', ls=(0, (4, 3)) if discontinua else '-'))
    if titulo:
        ax.text(x + 1.5, y + h - 1.6, titulo, ha='left', va='top', fontsize=11, fontweight='bold', color=borde)
    if texto:
        ax.text(x + w / 2, y + h / 2, texto, ha='center', va='center', fontsize=fs, color='#262626',
                fontweight='bold' if negrita else 'normal', linespacing=1.35)

def flecha(ax, a, b, color='#404040', ls='-', lw=1.3, ambos=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<|-|>' if ambos else '-|>', mutation_scale=11, color=color, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0))

def lienzo(w, h, ancho, alto):
    fig, ax = plt.subplots(figsize=(w, h)); ax.set_xlim(0, ancho); ax.set_ylim(0, alto); ax.axis('off')
    return fig, ax

def arquitectura_evaluada(out):
    fig, ax = lienzo(12.5, 10.4, 125, 104)
    ax.set_ylim(-6, 102)
    for x, t in ((1, 'Entorno simulado'), (29, 'Sistema evaluado: componentes implementados'), (101, 'Salidas y roles')):
        ax.text(x, 100.5, t, fontsize=12, fontweight='bold', va='top', color='#262626')
    # columna izquierda
    caja(ax, 1, 74, 24, 21, 'Gemelo digital basado en\nun modelo de estados\n8 servidores simulados\n(4 Windows Server 2022,\n4 RHEL 9) · E1 solo lectura', fs=9)
    caja(ax, 1, 49, 24, 21, 'Generador sintético v1.0\n400 servidores simulados\n26 ciclos semanales\nentrenamiento y prueba,\nantes de congelar el modelo', fs=9)
    caja(ax, 1, 22, 24, 23, 'Réplicas simuladas (E2)\ndesviaciones inducidas en\nclones de los servidores;\nfallos y efectos colaterales:\nsupuestos del simulador', fs=9)
    # modulo 1
    caja(ax, 29, 73, 68, 23, color='azul', relleno=False, titulo='Módulo 1 · Validación continua (determinista)', lw=2.2)
    xs = [31, 47.5, 64, 80.5]
    t1 = ['Colector simulado\nlee el valor\nefectivo y su\nprocedencia', 'Motor de reglas\n40 controles\n(Anexo A); admite\nvalores más estrictos',
          'Aplicabilidad\npor rol del\nservidor', 'Episodio de\nhallazgo (lectura\nfallida: alerta\nde cobertura)']
    for x, t in zip(xs, t1): caja(ax, x, 75, 14.5, 14, t, 'azul', fs=7.9)
    for a in xs[:-1]: flecha(ax, (a + 14.5, 82), (a + 16.5, 82))
    # modulo 2
    caja(ax, 29, 47, 68, 23, color='verde', relleno=False, titulo='Módulo 2 · Clasificación supervisada', lw=2.2)
    t2 = ['Variables de\ncontexto: registro\nde excepciones,\nhistórico y rol', 'Regresión\nlogística congelada\n(SHA-256) con\numbral conservador',
          'Atribución lineal\nde variables\n(no causal)', 'Incumplimiento\nreal, excepción o\nfalso positivo,\ncon nivel de riesgo']
    for x, t in zip(xs, t2): caja(ax, x, 49, 14.5, 14, t, 'verde', fs=7.9)
    for a in xs[:-1]: flecha(ax, (a + 14.5, 56), (a + 16.5, 56))
    flecha(ax, (63, 73), (63, 70), PAL['azul'][0], lw=1.8); ax.text(64, 71.2, 'hallazgos de E1 leídos en el gemelo digital', fontsize=9, style='italic', color=PAL['azul'][0])
    # modulo 3
    caja(ax, 29, 22.5, 68, 21.5, color='morado', relleno=False, titulo='Módulo 3 · Remediación gobernada', lw=2.2)
    caja(ax, 31, 25.5, 14.5, 12, 'Planificador fijo:\nuna acción por\ncontrol remediable', 'morado', fs=7.9)
    caja(ax, 47.5, 25.5, 14.5, 12, 'Catálogo cerrado\nde 8 acciones\nreversibles', 'morado', fs=7.9)
    caja(ax, 64, 25.5, 31, 12, 'Ejecución en réplica: instantánea\nprevia, verificación posterior\ny reversión automática', 'morado', fs=7.9)
    flecha(ax, (45.5, 31.5), (47.5, 31.5)); flecha(ax, (62, 31.5), (64, 31.5))
    flecha(ax, (63, 47), (63, 44), '#7F7F7F', ls='--', lw=1.4)
    ax.text(64, 44.8, 'enlace previsto, no ejercitado en el piloto', fontsize=9, style='italic', color='#7F7F7F')
    # politicas y evidencia
    caja(ax, 29, 8.5, 68, 9, 'Motor de políticas R1–R7, fuera de cualquier modelo de lenguaje\ncategoría, nivel de riesgo, entorno, fuente de la lectura\ny aprobación firmada (HMAC)',
         'naranja', negrita=True, fs=8.4)
    flecha(ax, (63, 22.5), (63, 17.5), PAL['morado'][0], lw=1.8, ambos=True)
    caja(ax, 1, -1.5, 123, 8.2, 'Registro de evidencia de solo adición encadenado con SHA-256\nhallazgo · clasificación · decisión · autorización · acción · verificación · trazabilidad normativa',
         'negro', relleno=False, negrita=True, fs=8.8)
    flecha(ax, (45, 8.5), (45, 6.7)); flecha(ax, (81, 8.5), (81, 6.7))
    flecha(ax, (13, 13), (13, 22), PAL['naranja'][0], lw=1.6); ax.plot([13, 29], [8.5 + 4.5, 8.5 + 4.5], color=PAL['naranja'][0], lw=1.6)
    ax.text(14, 15.5, 'ejecución\nsolo en E2', fontsize=8.5, color=PAL['naranja'][0])
    # entradas y salidas
    flecha(ax, (25, 84.5), (29, 84.5), '#7F7F7F', lw=1.6); flecha(ax, (25, 59.5), (29, 59.5), '#7F7F7F', ls='--', lw=1.4)
    flecha(ax, (25, 34), (29, 34), PAL['morado'][0], lw=1.6)
    caja(ax, 101, 74, 23, 21, 'Indicadores de H1 y H2\ncon evidencia\n(sin usuarios reales)', fs=9)
    caja(ax, 101, 49, 23, 21, 'Notificación de\nincumplimientos reales\n(no evaluada con\npersonas)', fs=9)
    caja(ax, 101, 32, 23, 13, 'Indicadores de H3a y H3b\n80 ensayos y\n60 pruebas adversarias', fs=9)
    caja(ax, 101, 19.5, 23, 10.5, 'Conector a modelo de lenguaje\nDESACTIVADO: sin flujo de\ndatos y no evaluado', 'gris', relleno=False, fs=7.9, discontinua=True, lw=1.3)
    caja(ax, 101, 8.5, 23, 9, 'Aprobador\n(entidad simulada)', 'naranja', fs=9)
    flecha(ax, (97, 84.5), (101, 84.5), PAL['azul'][0], lw=1.6); flecha(ax, (97, 58.5), (101, 58.5), PAL['verde'][0], lw=1.6)
    flecha(ax, (97, 38), (101, 38), PAL['morado'][0], lw=1.6); flecha(ax, (97, 13), (101, 13), PAL['naranja'][0], lw=1.6, ambos=True)
    ax.text(1, -4.2, 'Línea continua: flujo ejercitado en E1 o E2. Línea discontinua: entrenamiento previo, enlace previsto o componente desactivado.',
            fontsize=9, style='italic', color='#595959')
    fig.savefig(os.path.join(out, 'arquitectura_evaluada.png')); plt.close(fig)

def diseno_experimental(out):
    fig, ax = lienzo(12.5, 9.4, 125, 94)
    caja(ax, 1, 40, 72, 52, color='azul', relleno=False, lw=2.2, titulo='E1 · Gemelo digital: segmento simulado (solo lectura)')
    ax.text(2.5, 86.2, 'Mide H1 (tiempo de detección) y H2 (falsos positivos técnicos y sensibilidad)', fontsize=9.5, va='top')
    caja(ax, 3, 66, 20, 13, 'Inyector\ncalendario sellado\n120 desviaciones', 'naranja', fs=9)
    caja(ax, 27, 66, 20, 13, '8 servidores simulados\n4 WS 2022 · 4 RHEL 9\n20 controles c/u', fs=9)
    caja(ax, 51, 66, 20, 13, 'Verdad de referencia\npor construcción', 'verde', negrita=True, fs=9)
    flecha(ax, (23, 72.5), (27, 72.5)); flecha(ax, (47, 72.5), (51, 72.5), PAL['verde'][0], ls='--')
    caja(ax, 3, 50, 32, 11.5, 'Sistema\nvalidación cada 15 min\n+ clasificación congelada', 'azul', negrita=True, fs=9)
    caja(ax, 39, 50, 32, 11.5, 'Proceso manual emulado\nbarrido semanal · informe\na 3-5 días hábiles', negrita=True, fs=9)
    flecha(ax, (33, 66), (19, 61.5)); flecha(ax, (41, 66), (55, 61.5))
    caja(ax, 3, 42, 68, 5.5, 'Mismas observaciones y desviaciones: decisiones pareadas', 'negro', relleno=False, fs=9.5)
    flecha(ax, (19, 50), (19, 47.5)); flecha(ax, (55, 50), (55, 47.5))
    caja(ax, 78, 40, 46, 52, color='morado', relleno=False, lw=2.2, titulo='E2 · Réplicas simuladas')
    ax.text(79.5, 86.2, 'Mide H3a (remediación autónoma) y\nH3b (bloqueo de acciones no autorizadas)', fontsize=9.5, va='top')
    caja(ax, 80, 66, 42, 11, 'Clones simulados de los servidores\ndesviaciones medias y bajas\nen los 8 controles remediables', fs=9)
    caja(ax, 80, 50, 42, 12, 'Módulo de remediación, sin modelo de\nlenguaje ni clasificador: planificador fijo,\npolíticas, ejecución, verificación y reversión', 'morado', negrita=True, fs=9)
    caja(ax, 80, 42, 42, 5.5, '80 ensayos · 60 pruebas adversarias', 'negro', relleno=False, fs=9.5)
    flecha(ax, (101, 66), (101, 62)); flecha(ax, (101, 50), (101, 47.5))
    ax.text(75.5, 66, 'sin servidores compartidos', rotation=90, fontsize=8.5, style='italic', color='#7F7F7F', ha='center', va='center')
    pruebas = [(1, 'azul', 'H1 · Wilcoxon pareado unilateral\n+ Hodges-Lehmann y Kaplan-Meier\n120 desviaciones'),
               (32.5, 'azul', 'H2 · McNemar por conglomerados\n(Durkalski et al., 2003)\nobservaciones conformes'),
               (64, 'azul', 'H2 · Clopper-Pearson\nsensibilidad en 72\ndesviaciones críticas o altas'),
               (95.5, 'morado', 'H3a · Clopper-Pearson, 80 ensayos\nH3b · cota superior con\n0 eventos en 60 pruebas')]
    for x, c, t in pruebas: caja(ax, x, 20, 28.5, 13, t, c, fs=8.8)
    for a, b in (((15, 42), (15, 33)), ((40, 42), (46.5, 33)), ((62, 42), (78, 33)), ((105, 42), (109.5, 33))):
        flecha(ax, a, b, '#7F7F7F')
    caja(ax, 1, 6, 30, 7, 'Semanas 1-2: modo sombra', fs=9)
    caja(ax, 32, 6, 62, 7, 'Semanas 3-8: operación completa (seis ciclos del proceso manual emulado)', 'azul', fs=9)
    caja(ax, 95, 6, 29, 7, 'Semanas 9-11: margen de cierre', fs=9)
    ax.text(1, 2.5, 'Calendario de la simulación: semanas simuladas, no tiempo de operación real', fontsize=9, style='italic', color='#7F7F7F')
    fig.savefig(os.path.join(out, 'diseno_experimental.png')); plt.close(fig)

if __name__ == '__main__':
    out = 'resultados/figuras'; os.makedirs(out, exist_ok=True)
    arquitectura_evaluada(out); diseno_experimental(out); print(sorted(os.listdir(out)))
