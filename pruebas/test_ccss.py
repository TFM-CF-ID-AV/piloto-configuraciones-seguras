import os
from comun.ccss import puntuacion, banda, main

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_ecuacion_base_coincide_con_valores_conocidos():
    # Vectores de referencia de la ecuacion base de CVSS v2, que CCSS reutiliza
    assert puntuacion('N', 'L', 'N', 'C', 'C', 'C')[0] == 10.0
    assert puntuacion('N', 'M', 'N', 'P', 'P', 'N')[0] == 5.8
    assert puntuacion('L', 'M', 'S', 'N', 'P', 'N')[0] == 1.5
    assert puntuacion('N', 'L', 'N', 'N', 'N', 'N')[0] == 0.0

def test_bandas_y_concordancia_del_catalogo(tmp_path):
    assert [banda(x) for x in (3.9, 4.0, 5.9, 6.0, 8.9, 9.0)] == ['Baja', 'Media', 'Media', 'Alta', 'Alta', 'Critica']
    r = main(os.path.join(RAIZ, 'comun', 'catalogo_controles_mvp.csv'), str(tmp_path))
    assert r['controles'] == 40 and r['coincidencias'] == 29
    assert all(abs(d['salto']) == 1 for d in r['discrepancias'])
