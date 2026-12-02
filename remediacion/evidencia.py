"""Registro de evidencia de solo adicion con encadenamiento SHA-256."""
import hashlib, json

MARCOS = ('nist_sp800_53', 'nist_csf_2_0', 'iso_iec_27001_2022', 'resolucion_sb_2021_2126')
OBLIGATORIOS = ('tipo', 'servidor', 'control', 'valor_observado', 'procedencia', 'decision', 'trazabilidad')

class RegistroEvidencia:
    def __init__(self):
        self.registros = []; self.ultimo = '0' * 64

    def anadir(self, reg):
        reg = dict(reg, anterior=self.ultimo)
        cuerpo = json.dumps(reg, sort_keys=True, ensure_ascii=False, default=str)
        reg['resumen'] = hashlib.sha256(cuerpo.encode()).hexdigest()
        self.registros.append(reg); self.ultimo = reg['resumen']
        return reg['resumen']

    def verificar_cadena(self):
        ant = '0' * 64
        for r in self.registros:
            base = {k: v for k, v in r.items() if k != 'resumen'}
            if base['anterior'] != ant: return False
            if hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest() != r['resumen']:
                return False
            ant = r['resumen']
        return True

    @staticmethod
    def completo(r):
        return all(r.get(k) not in (None, '') for k in OBLIGATORIOS) and all(r['trazabilidad'].get(m) for m in MARCOS)

def trazabilidad(ctrl):
    return {m: ctrl[m] for m in MARCOS}
