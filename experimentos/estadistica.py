"""Pruebas e intervalos usados en la evaluacion (apartado 3.3.6 y respuesta a la segunda revision).

Incluye las piezas que exige la dependencia entre observaciones de un mismo par
servidor-control: McNemar ajustado por conglomerados (Durkalski et al., 2003),
correlacion intraclase, efecto de diseno empirico y tamano efectivo, y la curva de
Kaplan-Meier para tiempos de deteccion censurados.
"""
import numpy as np
from scipy import stats

Z975 = stats.norm.ppf(0.975); Z80 = stats.norm.ppf(0.80)

def clopper_pearson(k, n, nivel=0.95):
    if n == 0: return (float('nan'), float('nan'))
    ci = stats.binomtest(int(k), int(n)).proportion_ci(confidence_level=nivel, method='exact')
    return (float(ci.low), float(ci.high))

def cota_superior_cero(n, nivel=0.95):
    """Cota superior exacta de una proporcion cuando se observan 0 sucesos en n pruebas."""
    return 1 - (1 - nivel) ** (1 / n)

def mcnemar_exacta(b, c):
    """b: solo el proceso 1 positivo; c: solo el proceso 2 positivo. Supone pares independientes."""
    if b + c == 0: return 1.0
    return float(stats.binomtest(int(b), int(b + c), 0.5).pvalue)

def mcnemar_conglomerados(b_k, c_k):
    """McNemar para datos pareados agrupados (Durkalski et al., 2003).
    b_k y c_k son los discordantes de cada conglomerado. Chi-cuadrado con 1 g.l."""
    b_k = np.asarray(b_k, float); c_k = np.asarray(c_k, float)
    num = (b_k.sum() - c_k.sum()) ** 2; den = ((b_k - c_k) ** 2).sum()
    if den == 0: return dict(estadistico=0.0, p=1.0)
    x2 = num / den
    return dict(estadistico=float(x2), p=float(stats.chi2.sf(x2, 1)))

def connor(p10, p01, alfa=0.05, potencia=0.80):
    """Tamano muestral de McNemar con la aproximacion de Connor (1987)."""
    pd_ = p10 + p01; d = p10 - p01
    za = stats.norm.ppf(1 - alfa / 2); zb = stats.norm.ppf(potencia)
    return float(np.ceil((za * np.sqrt(pd_) + zb * np.sqrt(pd_ - d ** 2)) ** 2 / d ** 2))

def icc_anova(y, grupos):
    """Correlacion intraclase de una variable binaria con el estimador ANOVA de un factor."""
    y = np.asarray(y, float); g = np.asarray(grupos)
    ids, inv = np.unique(g, return_inverse=True); K = len(ids); N = len(y)
    n_k = np.bincount(inv); m_k = np.bincount(inv, weights=y) / n_k; m = y.mean()
    msb = (n_k * (m_k - m) ** 2).sum() / (K - 1)
    msw = ((y - m_k[inv]) ** 2).sum() / (N - K)
    n0 = (N - (n_k ** 2).sum() / N) / (K - 1)
    if msb + (n0 - 1) * msw == 0: return 0.0, n_k
    return float((msb - msw) / (msb + (n0 - 1) * msw)), n_k

def efecto_diseno(icc, n_k):
    """Efecto de diseno con tamanos de conglomerado desiguales: 1 + (sum n_k^2 / N - 1) * ICC."""
    n_k = np.asarray(n_k, float); m_eff = (n_k ** 2).sum() / n_k.sum()
    return float(1 + (m_eff - 1) * icc), float(m_eff)

def bootstrap_conglomerados(func, grupos, B=2000, semilla=2026):
    """Remuestreo de conglomerados con reposicion; func recibe la mascara de indices remuestreados."""
    rng = np.random.default_rng(semilla); g = np.asarray(grupos)
    ids, inv = np.unique(g, return_inverse=True); miembros = [np.where(inv == i)[0] for i in range(len(ids))]
    vals = []
    for _ in range(B):
        sel = rng.integers(0, len(ids), len(ids))
        idx = np.concatenate([miembros[i] for i in sel])
        vals.append(func(idx))
    return np.array(vals, float)

def hodges_lehmann(d, nivel=0.95):
    """Estimador de Hodges-Lehmann de la diferencia pareada e intervalo asociado a Wilcoxon."""
    d = np.asarray(d, float); n = len(d)
    w = np.sort(np.add.outer(d, d)[np.triu_indices(n)] / 2)
    N = len(w); z = stats.norm.ppf(1 - (1 - nivel) / 2)
    k = int(np.floor(n * (n + 1) / 4 - z * np.sqrt(n * (n + 1) * (2 * n + 1) / 24)))
    k = max(k, 0)
    return float(np.median(w)), (float(w[k]), float(w[N - k - 1]))

def kaplan_meier(t, evento):
    """Curva de Kaplan-Meier con varianza de Greenwood e intervalo log(-log).
    Devuelve tiempos, proporcion detectada (1 - S) y limites."""
    t = np.asarray(t, float); e = np.asarray(evento, bool)
    orden = np.argsort(t); t, e = t[orden], e[orden]
    tiempos = np.unique(t[e]); S = 1.0; var = 0.0; out = []
    for ti in tiempos:
        n_riesgo = (t >= ti).sum(); d = ((t == ti) & e).sum()
        S *= 1 - d / n_riesgo
        if n_riesgo > d: var += d / (n_riesgo * (n_riesgo - d))
        if 0 < S < 1:
            se = np.sqrt(var) / abs(np.log(S)); lo = S ** np.exp(Z975 * se); hi = S ** np.exp(-Z975 * se)
        else:
            lo = hi = S
        out.append((ti, 1 - S, 1 - hi, 1 - lo))
    return np.array(out) if out else np.zeros((0, 4))

def mediana_km(curva):
    """Primer tiempo en que la proporcion detectada alcanza 0,5 (None si no se alcanza)."""
    for ti, F, *_ in curva:
        if F >= 0.5: return float(ti)
    return None
