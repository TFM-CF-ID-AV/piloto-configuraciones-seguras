"""Reglas ejecutables derivadas del catalogo.

Cada control tiene dos formas de comprobarse:
- coincide_referencia: lo que hace el proceso manual emulado (igualdad exacta con la referencia).
- conforme: lo que hace el validador del agente (predicado de conformidad).
La diferencia entre ambas es una de las fuentes de falsos positivos del proceso manual.
"""

def _num(v):
    return int(v)

def conforme(ctrl, valor):
    """Predicado de conformidad del validador."""
    if valor is None:
        return None
    t = ctrl['tipo_predicado']
    try:
        if t == 'igual':
            return valor == ctrl['valor_referencia']
        if t == 'min':
            return _num(valor) >= _num(ctrl['valor_referencia'])
        if t == 'max':
            return _num(valor) <= _num(ctrl['valor_referencia'])
        if t.startswith('rango'):
            _, lo, hi = t.split(':')
            return int(lo) <= _num(valor) <= int(hi)
        if t.startswith('distinto'):
            return valor != t.split(':')[1]
    except ValueError:
        return False          # valor no numerico (p. ej., estado transitorio): no conforme
    raise ValueError(f'tipo de predicado desconocido: {t}')

def coincide_referencia(ctrl, valor):
    """Comprobacion exacta del proceso manual emulado."""
    return valor == ctrl['valor_referencia']

def mas_estricto(ctrl, valor):
    """El valor es conforme pero distinto de la referencia (mas estricto)."""
    return bool(conforme(ctrl, valor)) and not coincide_referencia(ctrl, valor)

def aplicable(ctrl, rol):
    return not (ctrl['no_aplica_rol'] and ctrl['no_aplica_rol'] == rol)

VALOR_TRANSITORIO = '<transitorio>'     # lectura de un servicio durante una ventana de mantenimiento
