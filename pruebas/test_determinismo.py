"""La misma semilla produce los mismos datos; semillas distintas, datos distintos."""
import hashlib
from comun import generador_sintetico as G
from validacion.gemelo import GemeloDigital

PEQ = dict(servidores_windows=12, servidores_rhel=8, ciclos=4, calentamiento=2)

def huella(df):
    return hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()

def test_generador_determinista():
    a = G.generar(7, **PEQ)[1]; b = G.generar(7, **PEQ)[1]; c = G.generar(8, **PEQ)[1]
    assert huella(a) == huella(b) and huella(a) != huella(c)

def test_calendario_del_gemelo_sellado_y_reproducible():
    g1, g2 = GemeloDigital(2026), GemeloDigital(2026)
    assert g1.sello == g2.sello and len(g1.calendario) == 120
    assert GemeloDigital(2027).sello != g1.sello
