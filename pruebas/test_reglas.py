"""Predicados del validador frente a la comprobacion exacta del proceso manual emulado."""
from comun import catalogo
from validacion import reglas

CAT = catalogo.por_id()

def test_catalogo_tiene_40_controles_y_8_remediables():
    assert len(CAT) == 40
    assert sum(c['remediable'] for c in CAT.values()) == 8

def test_rango_admite_valor_mas_estricto():
    w04 = CAT['W04']                       # rango 1..5, referencia 5
    assert reglas.conforme(w04, '3') and not reglas.coincide_referencia(w04, '3')
    assert reglas.mas_estricto(w04, '3')
    assert not reglas.conforme(w04, '9')

def test_maximo_y_minimo():
    assert reglas.conforme(CAT['L03'], '3') and not reglas.conforme(CAT['L03'], '6')
    assert reglas.conforme(CAT['W16'], '200000') and not reglas.conforme(CAT['W16'], '1024')

def test_valor_transitorio_no_es_conforme_en_controles_numericos():
    assert reglas.conforme(CAT['W04'], reglas.VALOR_TRANSITORIO) is False

def test_lectura_fallida_no_produce_veredicto():
    assert reglas.conforme(CAT['W04'], None) is None

def test_aplicabilidad_por_rol():
    l14 = CAT['L14']
    assert not reglas.aplicable(l14, 'pasarela') and reglas.aplicable(l14, 'web')

def test_nivel_de_riesgo_contextual():
    assert catalogo.nivel_riesgo('Media', 'alta', False) == 'Alta'
    assert catalogo.nivel_riesgo('Media', 'baja', False) == 'Baja'
    assert catalogo.nivel_riesgo('Alta', 'media', True) == 'Critica'
    assert catalogo.nivel_riesgo('Critica', 'alta', True) == 'Critica'
