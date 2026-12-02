"""Registro de evidencia de solo adicion: encadenamiento y deteccion de alteraciones."""
from comun import catalogo
from remediacion.evidencia import RegistroEvidencia, trazabilidad

def registro():
    r = RegistroEvidencia(); c = catalogo.por_id()['W04']
    for i in range(5):
        r.anadir(dict(tipo='E1', servidor=f'W{i}', control='W04', valor_observado='9', procedencia='principal',
                      decision='solo lectura: notificacion', trazabilidad=trazabilidad(c)))
    return r

def test_cadena_integra_y_registros_completos():
    r = registro()
    assert r.verificar_cadena()
    assert all(RegistroEvidencia.completo(x) for x in r.registros)

def test_alterar_un_campo_rompe_la_cadena():
    r = registro(); r.registros[2]['decision'] = 'ejecutar'
    assert not r.verificar_cadena()

def test_eliminar_un_registro_rompe_la_cadena():
    r = registro(); del r.registros[1]
    assert not r.verificar_cadena()

def test_registro_sin_trazabilidad_es_incompleto():
    r = registro(); x = dict(r.registros[0]); x['trazabilidad'] = {}
    assert not RegistroEvidencia.completo(x)
