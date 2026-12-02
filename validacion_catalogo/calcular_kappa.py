"""Calcula el acuerdo entre los dos codificadores del catalogo.

Uso:  python validacion_catalogo/calcular_kappa.py
Lee formulario_codificador_1.xlsx y formulario_codificador_2.xlsx ya rellenados y escribe
matriz_doble_codificacion.csv y resultado_kappa.json. No inventa valores: si falta alguna
asignacion, se detiene e indica que filas estan incompletas.
"""
import os, json, csv, sys
from collections import Counter
from openpyxl import load_workbook

AQUI = os.path.dirname(os.path.abspath(__file__))

def leer(n):
    wb = load_workbook(os.path.join(AQUI, f'formulario_codificador_{n}.xlsx'), data_only=True)
    nombre = wb['Instrucciones']['B16'].value; fecha = wb['Instrucciones']['B17'].value
    ws = wb['Codificacion']; filas = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0]: filas[row[0]] = ((row[4] or '').strip(), (row[5] or '').strip())
    return nombre, fecha, filas

def kappa_cohen(a, b):
    n = len(a); cats = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in cats) / (n * n)
    return po, pe, (po - pe) / (1 - pe), len(cats)

def main():
    n1, f1, c1 = leer(1); n2, f2, c2 = leer(2)
    ids = sorted(c1)
    vacios = [i for i in ids if not c1[i][0] or not c2.get(i, ('',))[0]]
    if vacios:
        sys.exit(f'Faltan asignaciones en {len(vacios)} controles: {", ".join(vacios)}')
    a = [c1[i][0] for i in ids]; b = [c2[i][0] for i in ids]
    po, pe, k, ncat = kappa_cohen(a, b)
    with open(os.path.join(AQUI, 'matriz_doble_codificacion.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['id', 'codificador_1', 'codificador_2', 'coincide', 'notas_1', 'notas_2'])
        for i in ids: w.writerow([i, c1[i][0], c2[i][0], c1[i][0] == c2[i][0], c1[i][1], c2[i][1]])
    res = {'codificador_1': n1, 'fecha_1': str(f1), 'codificador_2': n2, 'fecha_2': str(f2),
           'controles': len(ids), 'coincidencias': sum(x == y for x, y in zip(a, b)),
           'acuerdo_observado': round(po, 3), 'acuerdo_esperado': round(pe, 3), 'kappa_cohen': round(k, 3),
           'categorias': ncat, 'discrepancias': [i for i, x, y in zip(ids, a, b) if x != y]}
    json.dump(res, open(os.path.join(AQUI, 'resultado_kappa.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
