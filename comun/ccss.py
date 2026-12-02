"""Puntuacion base CCSS de los 40 controles y comparacion con la severidad preliminar.

Aplica la ecuacion base del Common Configuration Scoring System (NISTIR 7502; Scarfone y
Mell, 2010), que reutiliza la de CVSS v2, a los seis vectores base de cada control guardados
en catalogo_controles_mvp.csv (AV, AC, Au, C, I, A). Escribe ccss_puntuaciones.csv y
ccss_resumen.json en resultados/catalogo/.

Las bandas cualitativas son propias del trabajo (la especificacion no las define), por lo que
la comparacion con la severidad preliminar es una comprobacion exploratoria interna y no una
validacion independiente de la severidad.
"""
import csv, json, os
from collections import Counter

AV = {'L': 0.395, 'A': 0.646, 'N': 1.0}
AC = {'H': 0.35, 'M': 0.61, 'L': 0.71}
AU = {'M': 0.45, 'S': 0.56, 'N': 0.704}
CIA = {'N': 0.0, 'P': 0.275, 'C': 0.660}
NIVELES = ['Baja', 'Media', 'Alta', 'Critica']

def puntuacion(av, ac, au, c, i, a):
    impacto = 10.41 * (1 - (1 - CIA[c]) * (1 - CIA[i]) * (1 - CIA[a]))
    explotabilidad = 20 * AV[av] * AC[ac] * AU[au]
    f = 0 if impacto == 0 else 1.176
    base = ((0.6 * impacto) + (0.4 * explotabilidad) - 1.5) * f
    return round(base + 1e-9, 1), round(impacto, 2), round(explotabilidad, 2)

def banda(p):
    if p >= 9.0: return 'Critica'
    if p >= 6.0: return 'Alta'
    if p >= 4.0: return 'Media'
    return 'Baja'

def kappa_ponderado_cuadratico(a, b, cats=NIVELES):
    k = len(cats); idx = {c: n for n, c in enumerate(cats)}; n = len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b): obs[idx[x]][idx[y]] += 1
    fa = [sum(obs[r]) for r in range(k)]; fb = [sum(obs[r][s] for r in range(k)) for s in range(k)]
    w = lambda r, s: ((r - s) ** 2) / ((k - 1) ** 2)
    do = sum(w(r, s) * obs[r][s] for r in range(k) for s in range(k)) / n
    de = sum(w(r, s) * fa[r] * fb[s] for r in range(k) for s in range(k)) / (n * n)
    return 1 - do / de

def main(catalogo, salida):
    os.makedirs(salida, exist_ok=True)
    filas = list(csv.DictReader(open(catalogo, encoding='utf-8')))
    out = []
    for r in filas:
        v = [r[f'ccss_{m}'] for m in ('av', 'ac', 'au', 'c', 'i', 'a')]
        p, imp, exp = puntuacion(*v)
        out.append(dict(id=r['id'], vector=f'AV:{v[0]}/AC:{v[1]}/Au:{v[2]}/C:{v[3]}/I:{v[4]}/A:{v[5]}',
                        impacto=imp, explotabilidad=exp, puntuacion=p, banda_ccss=banda(p),
                        severidad_preliminar=r['severidad_preliminar'],
                        coincide=banda(p) == r['severidad_preliminar']))
    with open(os.path.join(salida, 'ccss_puntuaciones.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    a = [o['severidad_preliminar'] for o in out]; b = [o['banda_ccss'] for o in out]
    dif = [o for o in out if not o['coincide']]
    res = dict(controles=len(out), coincidencias=len(out) - len(dif),
               acuerdo=round((len(out) - len(dif)) / len(out), 3),
               kappa_ponderado_cuadratico=round(kappa_ponderado_cuadratico(a, b), 3),
               bandas={'Baja': '< 4,0', 'Media': '4,0-5,9', 'Alta': '6,0-8,9', 'Critica': '>= 9,0'},
               distribucion_ccss=dict(Counter(b)), distribucion_preliminar=dict(Counter(a)),
               discrepancias=[dict(id=o['id'], preliminar=o['severidad_preliminar'], ccss=o['banda_ccss'],
                                   puntuacion=o['puntuacion'],
                                   salto=NIVELES.index(o['banda_ccss']) - NIVELES.index(o['severidad_preliminar']))
                              for o in dif],
               rango=[min(o['puntuacion'] for o in out), max(o['puntuacion'] for o in out)])
    json.dump(res, open(os.path.join(salida, 'ccss_resumen.json'), 'w'), ensure_ascii=False, indent=1)
    return res

if __name__ == '__main__':
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = main(os.path.join(raiz, 'comun', 'catalogo_controles_mvp.csv'), os.path.join(raiz, 'resultados', 'catalogo'))
    print(json.dumps(r, ensure_ascii=False, indent=1))
