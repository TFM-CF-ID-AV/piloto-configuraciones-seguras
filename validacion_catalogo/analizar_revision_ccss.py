"""Analisis de sensibilidad de la puntuacion CCSS con los vectores del formulario de revision.

Uso:  python validacion_catalogo/analizar_revision_ccss.py
Lee revision_ccss.xlsx (hoja Vectores). Las propuestas de ese formulario se generaron con una
herramienta de IA (vease PROCEDENCIA.md), asi que no sustituyen a los vectores del catalogo: se
recalcula la puntuacion con los vectores revisados y se compara la banda con la severidad
preliminar, como hace comun/ccss.py con los vectores originales. Escribe
revision_ccss_puntuaciones.csv y resultado_revision_ccss.json en esta carpeta.
"""
import csv, json, os, sys
from collections import Counter
from openpyxl import load_workbook

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
from comun.ccss import puntuacion, banda, kappa_ponderado_cuadratico, NIVELES, AV, AC, AU, CIA

METRICAS = ('av', 'ac', 'au', 'c', 'i', 'a')
VALIDOS = (AV, AC, AU, CIA, CIA, CIA)

def leer_revision():
    ws = load_workbook(os.path.join(AQUI, 'revision_ccss.xlsx'), data_only=True)['Vectores']
    filas = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        original = tuple(str(v).strip() for v in r[2:8])
        acuerdo = str(r[8] or '').strip()
        revisado = tuple(str(v or '').strip() for v in r[9:15])
        if acuerdo not in ('Si', 'No'):
            sys.exit(f'{r[0]}: "De acuerdo" debe ser Si o No')
        if acuerdo == 'No':
            if any(v not in d for v, d in zip(revisado, VALIDOS)):
                sys.exit(f'{r[0]}: vector revisado incompleto o con valores no validos: {revisado}')
        else:
            revisado = original
        filas[r[0]] = dict(original=original, acuerdo=acuerdo, revisado=revisado, motivo=r[15] or '')
    return filas

def main():
    catalogo = {r['id']: r for r in csv.DictReader(open(os.path.join(RAIZ, 'comun', 'catalogo_controles_mvp.csv'), encoding='utf-8'))}
    rev = leer_revision()
    if set(rev) != set(catalogo):
        sys.exit('El formulario no cubre exactamente los 40 controles del catalogo')
    out = []
    for cid, r in rev.items():
        en_catalogo = tuple(catalogo[cid][f'ccss_{m}'] for m in METRICAS)
        if r['original'] != en_catalogo:
            sys.exit(f'{cid}: el vector del formulario no coincide con el del catalogo')
        p0 = puntuacion(*r['original'])[0]; p1 = puntuacion(*r['revisado'])[0]
        out.append(dict(id=cid, de_acuerdo=r['acuerdo'],
                        vector_original='/'.join(r['original']), vector_revisado='/'.join(r['revisado']),
                        metricas_cambiadas=sum(a != b for a, b in zip(r['original'], r['revisado'])),
                        puntuacion_original=p0, puntuacion_revisada=p1,
                        banda_original=banda(p0), banda_revisada=banda(p1),
                        severidad_preliminar=catalogo[cid]['severidad_preliminar'], motivo=r['motivo']))
    with open(os.path.join(AQUI, 'revision_ccss_puntuaciones.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    pre = [o['severidad_preliminar'] for o in out]
    b0 = [o['banda_original'] for o in out]; b1 = [o['banda_revisada'] for o in out]
    res = dict(
        controles=len(out),
        vectores_revisados=sum(o['de_acuerdo'] == 'No' for o in out),
        metricas_cambiadas=sum(o['metricas_cambiadas'] for o in out),
        bandas_cambiadas=[dict(id=o['id'], original=o['banda_original'], revisada=o['banda_revisada'],
                               puntuacion_original=o['puntuacion_original'], puntuacion_revisada=o['puntuacion_revisada'])
                          for o in out if o['banda_original'] != o['banda_revisada']],
        coincidencias_preliminar_original=sum(a == b for a, b in zip(pre, b0)),
        coincidencias_preliminar_revisada=sum(a == b for a, b in zip(pre, b1)),
        kappa_ponderado_original=round(kappa_ponderado_cuadratico(pre, b0), 3),
        kappa_ponderado_revisado=round(kappa_ponderado_cuadratico(pre, b1), 3),
        distribucion_revisada={n: Counter(b1)[n] for n in NIVELES},
        discrepancias_revisadas=[dict(id=o['id'], preliminar=o['severidad_preliminar'], ccss=o['banda_revisada'],
                                      puntuacion=o['puntuacion_revisada'],
                                      salto=NIVELES.index(o['banda_revisada']) - NIVELES.index(o['severidad_preliminar']))
                                 for o in out if o['banda_revisada'] != o['severidad_preliminar']],
    )
    json.dump(res, open(os.path.join(AQUI, 'resultado_revision_ccss.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
