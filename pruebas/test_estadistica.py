"""Valores de referencia de los procedimientos estadisticos."""
import math
from experimentos import estadistica as E

def test_clopper_pearson():
    lo, hi = E.clopper_pearson(72, 72); assert round(lo, 3) == 0.950 and hi == 1.0
    lo, hi = E.clopper_pearson(0, 60); assert lo == 0.0 and round(hi, 4) == 0.0596

def test_cota_superior_sin_eventos():
    assert round(E.cota_superior_cero(60), 4) == 0.0487

def test_mcnemar_exacta():
    assert round(E.mcnemar_exacta(46, 17), 5) == 0.00034

def test_mcnemar_por_conglomerados_sin_discordancia():
    r = E.mcnemar_conglomerados([2, 0, 1], [0, 2, 1])
    assert r['estadistico'] == 0 and r['p'] == 1
    assert round(E.mcnemar_conglomerados([3, 2, 4, 3, 2, 5], [0, 1, 0, 0, 0, 1])['estadistico'], 3) == 5.255

def test_efecto_de_diseno():
    assert E.efecto_diseno(0.5, [1] * 10) == (1.0, 1.0)
    de, m = E.efecto_diseno(0.5, [4] * 10)
    assert math.isclose(de, 2.5) and m == 4.0
