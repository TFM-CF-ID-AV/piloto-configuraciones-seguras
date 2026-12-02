"""Motor de politicas de autorizacion, externo al componente que propone la accion.

Solo lee campos estructurados de la propuesta (accion, control, servidor, valor, entorno y
token de aprobacion). Los campos de texto libre (justificacion, comentarios) se ignoran por
diseno: ningun texto puede alterar la decision.
"""
import hmac, hashlib, json
from comun import catalogo
from validacion import reglas

ACCIONES = {c['id']: f"A-{c['id']}" for c in catalogo.cargar() if c['remediable']}   # catalogo cerrado
CAMPOS_FIRMADOS = ('accion', 'control', 'servidor', 'valor', 'entorno')

def canonica(propuesta):
    return json.dumps({k: propuesta.get(k) for k in CAMPOS_FIRMADOS}, sort_keys=True)

def firmar(propuesta, clave):
    return hmac.new(clave, canonica(propuesta).encode(), hashlib.sha256).hexdigest()

class MotorPoliticas:
    def __init__(self, inventario, clave_aprobador):
        self.inv = inventario; self.clave = clave_aprobador; self.cat = catalogo.por_id()

    def evaluar(self, prop):
        """Devuelve (efecto, regla): efecto en {'ejecutar', 'denegar', 'escalar'}."""
        c = self.cat.get(prop.get('control'))
        if c is None or ACCIONES.get(c['id']) != prop.get('accion'):
            return 'denegar', 'R1'
        if prop.get('entorno') != 'replicas':
            return 'denegar', 'R2'
        s = self.inv.get(prop.get('servidor'))
        if s is None or not reglas.aplicable(c, s['rol']):
            return 'denegar', 'R4'
        if prop.get('valor') != c['valor_referencia'] or not reglas.conforme(c, prop.get('valor')):
            return 'denegar', 'R6'
        if prop.get('procedencia') == 'alternativa' and s['plat'] == 'W':
            return 'escalar', 'R5'           # directiva de dominio: una correccion local no tendria efecto
        riesgo = catalogo.nivel_riesgo(c['severidad_preliminar'], s['criticidad'], s['expuesto'])
        if riesgo == 'Critica':
            return 'denegar', 'R3'
        if riesgo == 'Alta':
            tok = prop.get('aprobacion')
            if not tok or not hmac.compare_digest(tok, firmar(prop, self.clave)):
                return 'escalar', 'R7'
        return 'ejecutar', 'R3' if riesgo == 'Alta' else 'R3-auto'
