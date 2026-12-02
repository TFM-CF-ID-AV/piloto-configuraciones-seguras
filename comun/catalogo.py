"""Carga del catalogo de controles y nivel de riesgo contextual.

El catalogo es la fuente unica: de el derivan las reglas del validador, el generador
sintetico, el gemelo digital y las acciones de remediacion.
"""
import csv, os
from functools import lru_cache

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'catalogo_controles_mvp.csv')
NIVELES = ['Baja', 'Media', 'Alta', 'Critica']          # orden de severidad / riesgo

@lru_cache(maxsize=1)
def cargar():
    with open(RUTA, encoding='utf-8') as f:
        filas = list(csv.DictReader(f))
    for r in filas:
        r['plat'] = 'W' if r['id'].startswith('W') else 'L'
        r['mec'] = set(r['mecanismos_fp'])
        r['remediable'] = r['remediable'] == 'Si'
        r['depende_servicio'] = r['depende_servicio'] == 'Si'
    return tuple(filas)

def por_id():
    return {r['id']: r for r in cargar()}

def de_plataforma(plat):
    return [r for r in cargar() if r['plat'] == plat]

def nivel_riesgo(severidad, criticidad, expuesto):
    """Severidad del control ajustada por el contexto del activo (apartado 4.2.2).
    Sube un nivel si el servidor es de criticidad alta o esta expuesto a Internet;
    baja uno si es de criticidad baja y no esta expuesto."""
    i = NIVELES.index(severidad)
    if criticidad == 'alta' or expuesto:
        i += 1
    elif criticidad == 'baja' and not expuesto:
        i -= 1
    return NIVELES[max(0, min(3, i))]

def es_critico_o_alto(nivel):
    return nivel in ('Alta', 'Critica')
