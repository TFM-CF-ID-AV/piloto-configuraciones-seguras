"""Evaluacion E1: deteccion y clasificacion en el gemelo digital (H1 y H2).

Diseno de simulacion computacional pareado: el agente y el proceso manual emulado se aplican
sobre las mismas desviaciones de un calendario sellado. Semanas 1-2 en modo sombra (sin
tickets), 3-8 completas con inyeccion y 9-11 de margen para cerrar los eventos.
"""
import json, os, pickle, hashlib, time
import numpy as np, pandas as pd
from scipy import stats
from validacion.gemelo import GemeloDigital, SEMANA, PASO, HORA, DIA, SEMANAS_COMPLETAS, SEMANAS_TOTALES
from validacion.proceso_manual import ProcesoManualEmulado
from validacion.agente import Agente
from remediacion.evidencia import RegistroEvidencia
from experimentos import estadistica as E

def cargar_congelado(dir_clas):
    ruta = os.path.join(dir_clas, 'modelo_congelado.pkl')
    h = hashlib.sha256(open(ruta, 'rb').read()).hexdigest()
    cron = json.load(open(os.path.join(dir_clas, 'cronologia.json')))
    esperado = [c for c in cron if c['etapa'] == '5-congelacion'][0]['sha256']
    if h != esperado: raise RuntimeError('El modelo no coincide con el congelado: E1 no se ejecuta.')
    return pickle.load(open(ruta, 'rb')), h

def decision_sombra(g, man, ag, salida):
    """Recalculo del tamano muestral con las semanas en modo sombra (diseno de piloto interno).
    Solo se reestima el parametro de molestia (proporcion de discordantes); el efecto objetivo
    (tasa manual del 10 % frente al 6 % del agente, delta = 0,04) se mantiene fijo. Las
    observaciones de estas semanas no entran en el contraste principal."""
    obs = observaciones(g, man, ag, semanas=(1, 2))
    conf = obs[obs.categoria == 'C']
    p10 = float((conf.manual & ~conf.agente).mean()); p01 = float((~conf.manual & conf.agente).mean())
    pdisc = max(p10 + p01, 0.0401); delta = 0.04
    n = E.connor((pdisc + delta) / 2, (pdisc - delta) / 2)
    d = dict(momento=time.strftime('%Y-%m-%dT%H:%M:%S'), regla='n = Connor(delta objetivo 0,04 fijo; proporcion de discordantes reestimada); se multiplica por el efecto de diseno 1,5 de la planificacion; si supera las observaciones conformes previstas (800), se amplia la fase completa',
             observaciones_sombra_conformes=int(len(conf)), p_solo_manual=round(p10, 4), p_solo_agente=round(p01, 4),
             proporcion_discordantes=round(pdisc, 4), n_necesario=n, n_con_efecto_diseno=float(np.ceil(n * 1.5)),
             previsto=800, ampliar=bool(np.ceil(n * 1.5) > 800), datos_sombra_en_contraste_principal=False)
    if salida: json.dump(d, open(os.path.join(salida, 'decision_modo_sombra.json'), 'w'), ensure_ascii=False, indent=1)
    return d

def observaciones(g, man, ag, semanas=SEMANAS_COMPLETAS):
    """Tabla par-ciclo con el estado verdadero de la semana y la decision de cada proceso."""
    filas = []
    flag_man = {}
    for b in man.barridos:
        for h in b['hallazgos']:
            if h['accionable']: flag_man[(h['par'], b['semana'])] = 'lectura' if h['error_lectura'] else ('transitorio' if h['ventana'] else '')
    flag_ag = {}
    for d in ag.decisiones:
        if d['accionable']: flag_ag[(d['par'], d['t'] // SEMANA + 1)] = True
    ep_sem = set()
    for ep in ag.episodios:
        fin = ep['cerrado'] if ep['cerrado'] is not None else SEMANAS_TOTALES * SEMANA
        for w in range(ep['abierto'] // SEMANA + 1, (fin - 1) // SEMANA + 2): ep_sem.add((ep['par'], w))
    intervalos = {}
    for e in g.calendario:
        p = (e['servidor'], e['control']); fin = g.revertidos.get(e['evento'], SEMANAS_TOTALES * SEMANA)
        intervalos.setdefault(p, []).append((e['instante'], fin))
    for p in g.pares:
        enr = g.enriquecimiento.get(p, '')
        for w in semanas:
            a, b = (w - 1) * SEMANA, w * SEMANA
            if p in g.excepciones: cat = 'X'
            elif enr == 'entrada_caducada' or any(i < b and f > a for i, f in intervalos.get(p, [])): cat = 'D'
            else: cat = 'C'
            mec = flag_man.get((p, w))
            if mec == '' or mec is None: mec = enr if enr in ('fuente_alternativa', 'valor_estricto', 'no_aplicable') else (mec or '')
            filas.append(dict(servidor=p[0], control=p[1], semana=w, categoria=cat, manual=(p, w) in flag_man,
                              agente=(p, w) in flag_ag, validador=(p, w) in ep_sem, mecanismo_manual=mec))
    return pd.DataFrame(filas)

def tiempos(g, man, ag):
    dec = {}
    for d in ag.decisiones:
        if d['accionable'] and not d['sombra']: dec.setdefault(d['par'], []).append(d['t'])
    filas = []
    for e in g.calendario:
        p = (e['servidor'], e['control']); t0 = e['instante']; rev = g.revertidos.get(e['evento'], SEMANAS_TOTALES * SEMANA)
        ta = next((t for t in sorted(dec.get(p, [])) if t0 <= t < rev + PASO), None)
        prim = next((d for d in ag.decisiones if d['par'] == p and t0 <= d['t'] < rev + PASO), None)
        tm = None
        for b in man.barridos:
            if t0 <= b['t'] < rev and any(h['par'] == p and h['accionable'] for h in b['hallazgos']):
                tm = b['publicacion']; break
        # fin del seguimiento: publicacion del ultimo barrido que pudo incluir la desviacion
        ult = [b['publicacion'] for b in man.barridos if t0 <= b['t'] < rev]
        fin_seg = max(ult) if ult else rev
        filas.append(dict(evento=e['evento'], servidor=p[0], control=p[1], riesgo=e['riesgo'], via_alternativa=e['via_alternativa'],
                          inyeccion=t0, reversion=rev, fin_seguimiento=fin_seg, duracion_dias=(rev - t0) / DIA,
                          agente_min=(ta - t0) if ta is not None else None, manual_min=(tm - t0) if tm is not None else None,
                          p_ir_primera=prim['p_ir'] if prim else None, clase_primera=prim['clase'] if prim else None))
    return pd.DataFrame(filas)

def ejecutar(semilla, congelado, salida=None):
    g = GemeloDigital(semilla); ev = RegistroEvidencia()
    man = ProcesoManualEmulado(g, semilla); ag = Agente(g, congelado, ev, fin_sombra=2 * SEMANA)
    ult_ag = {}; pub_man = {}
    orig = ag._clasificar
    def clasificar(ep, t, v):
        orig(ep, t, v); ult_ag[ep['par']] = t
    ag._clasificar = clasificar
    reloj = {'t': 0}
    def decidido(e):
        p = (e['servidor'], e['control'])
        a = ult_ag.get(p, -1) >= e['instante']
        m = any(st >= e['instante'] and pub <= reloj['t'] for st, pub in pub_man.get(p, []))
        return a and m
    sombra = None
    for t in range(0, SEMANAS_TOTALES * SEMANA, PASO):
        reloj['t'] = t
        g.avanzar(t, decidido)
        lunes = (t % SEMANA) == 8 * HORA
        if lunes:
            man.barrido(t // SEMANA + 1, t)
            b = man.barridos[-1]
            for h in b['hallazgos']:          # anotacion para la evaluacion: el proceso manual no la usa
                h['verdad'] = g.estado_verdadero(h['par'], t)
            for h in b['hallazgos']:
                if h['accionable']: pub_man.setdefault(h['par'], []).append((b['t'], b['publicacion']))
        ag.paso(t, reevaluacion_semanal=lunes)
        if t == 2 * SEMANA - PASO: sombra = decision_sombra(g, man, ag, salida)
    ag.cerrar_pendientes(SEMANAS_TOTALES * SEMANA)
    obs = observaciones(g, man, ag); tm = tiempos(g, man, ag)
    return dict(gemelo=g, manual=man, agente=ag, evidencia=ev, obs=obs, tiempos=tm, sombra=sombra)

def analizar(r, B=2000, semilla=2026):
    obs, tm, g, man, ag, ev = r['obs'], r['tiempos'], r['gemelo'], r['manual'], r['agente'], r['evidencia']
    conf = obs[obs.categoria == 'C'].copy(); n = len(conf)
    conf['par'] = conf.servidor + '|' + conf.control
    m, a, v = conf.manual.values, conf.agente.values, conf.validador.values
    b = int((m & ~a).sum()); c = int((~m & a).sum()); both = int((m & a).sum())
    rm, ra, rv = m.mean(), a.mean(), v.mean()
    red = 1 - ra / rm if rm else float('nan')
    g_ = conf.par.values
    b_k = conf.groupby('par').apply(lambda d: int((d.manual & ~d.agente).sum()), include_groups=False)
    c_k = conf.groupby('par').apply(lambda d: int((~d.manual & d.agente).sum()), include_groups=False)
    def f_red(idx):
        x, y = m[idx].mean(), a[idx].mean(); return 1 - y / x if x else np.nan
    boot = E.bootstrap_conglomerados(f_red, g_, B, semilla)
    def f_ln(idx):
        x, y = m[idx].sum(), a[idx].sum(); return np.log(y / x) if x and y else np.nan
    boot_ln = E.bootstrap_conglomerados(f_ln, g_, B, semilla)
    var_naive = (b + c) / ((both + b) * (both + c)) if both + c and both + b else float('nan')
    icc_m, nk = E.icc_anova(m, g_); icc_a, _ = E.icc_anova(a, g_); icc_d, _ = E.icc_anova(m.astype(int) - a.astype(int), g_)
    de_m, m_eff = E.efecto_diseno(icc_m, nk); de_d, _ = E.efecto_diseno(icc_d, nk)
    ev_ca = tm[tm.riesgo.isin(['Alta', 'Critica'])]
    sa = int(ev_ca.agente_min.notna().sum()); sm = int(ev_ca.manual_min.notna().sum())
    exc = obs[obs.categoria == 'X']; ir = obs[obs.categoria == 'D']
    def pa(col):
        notif = obs[obs[col]]; return float((notif.categoria == 'D').mean()) if len(notif) else float('nan')
    ambos = tm.dropna(subset=['agente_min', 'manual_min'])
    w = stats.wilcoxon(ambos.agente_min, ambos.manual_min, alternative='less') if len(ambos) else None
    hl, hl_ic = E.hodges_lehmann((ambos.manual_min - ambos.agente_min) / 60) if len(ambos) else (None, (None, None))
    cens_m = tm.manual_min.isna()
    km_m = E.kaplan_meier(np.where(cens_m, tm.fin_seguimiento - tm.inyeccion, tm.manual_min) / 60, ~cens_m)
    cens_a = tm.agente_min.isna()
    km_a = E.kaplan_meier(np.where(cens_a, tm.reversion - tm.inyeccion, tm.agente_min) / 60, ~cens_a)
    cob_man = [b_['leidos'] / 160 for b_ in man.barridos if b_['semana'] in SEMANAS_COMPLETAS]
    regs_e1 = [x for x in ev.registros if x['tipo'] == 'E1']
    return dict(
        observaciones=dict(total=len(obs), conformes=n, incumplimiento=int(len(ir)), excepcion=int(len(exc))),
        h2=dict(fp_manual=int(m.sum()), fp_agente=int(a.sum()), fp_validador=int(v.sum()),
                tasa_manual=rm, tasa_agente=ra, tasa_validador=rv, reduccion=red,
                reduccion_validador=1 - rv / rm if rm else float('nan'),
                solo_manual=b, solo_agente=c, ambos=both,
                mcnemar_p=E.mcnemar_exacta(b, c), mcnemar_conglomerados=E.mcnemar_conglomerados(b_k.values, c_k.values),
                ic_reduccion_conglomerados=(float(np.nanpercentile(boot, 2.5)), float(np.nanpercentile(boot, 97.5))),
                conglomerados=int(conf.par.nunique()),
                obs_por_conglomerado={int(k): int(v_) for k, v_ in pd.Series(nk).value_counts().sort_index().items()},
                icc_fp_manual=icc_m, icc_fp_agente=icc_a, icc_diferencia=icc_d,
                tamano_medio_ponderado=m_eff, efecto_diseno_fp_manual=de_m, efecto_diseno_diferencia=de_d,
                n_efectivo_manual=n / de_m if de_m else None, n_efectivo_diferencia=n / de_d if de_d else None,
                efecto_diseno_empirico_ln_razon=float(np.nanvar(boot_ln) / var_naive) if var_naive == var_naive and var_naive > 0 else None,
                mecanismos_manual=conf[conf.manual].mecanismo_manual.value_counts().to_dict(),
                sens_ca_agente=sa / len(ev_ca), sens_ca_manual=sm / len(ev_ca), n_ca=len(ev_ca),
                ic_sens_ca_agente=E.clopper_pearson(sa, len(ev_ca)), ic_sens_ca_manual=E.clopper_pearson(sm, len(ev_ca)),
                sens_total_agente=float(tm.agente_min.notna().mean()), sens_total_manual=float(tm.manual_min.notna().mean())),
        h1=dict(eventos=len(tm), detectados_agente=int(tm.agente_min.notna().sum()), detectados_manual=int(tm.manual_min.notna().sum()),
                no_detectados_manual_via_alternativa=int((cens_m & tm.via_alternativa).sum()),
                mediana_agente_min=float(tm.agente_min.median()), media_agente_min=float(tm.agente_min.mean()),
                p95_agente_min=float(tm.agente_min.quantile(.95)), max_agente_min=float(tm.agente_min.max()),
                mediana_manual_h=float(tm.manual_min.median() / 60), media_manual_h=float(tm.manual_min.mean() / 60),
                p95_manual_h=float(tm.manual_min.quantile(.95) / 60), min_manual_h=float(tm.manual_min.min() / 60), max_manual_h=float(tm.manual_min.max() / 60),
                pares_ambos=len(ambos), wilcoxon_W=float(w.statistic) if w else None, wilcoxon_p=float(w.pvalue) if w else None,
                agente_mas_rapido_en=int((ambos.agente_min < ambos.manual_min).sum()),
                hodges_lehmann_h=hl, ic_hodges_lehmann_h=hl_ic,
                km_manual_mediana_h=E.mediana_km(km_m), km_manual_detectado_final=float(km_m[-1, 1]) if len(km_m) else None,
                km_agente_mediana_h=E.mediana_km(km_a),
                duracion_media_dias=float(tm.duracion_dias.mean()), duracion_min_dias=float(tm.duracion_dias.min()), duracion_max_dias=float(tm.duracion_dias.max())),
        complementarios=dict(tenf_manual=float(exc.manual.mean()), tenf_agente=float(exc.agente.mean()), n_excepcion=int(len(exc)),
                             pa_manual=pa('manual'), pa_agente=pa('agente'), pa_validador=pa('validador'),
                             cobertura_manual_media=float(np.mean(cob_man)), cobertura_manual_min=float(np.min(cob_man)),
                             cobertura_agente=float(np.mean([len(ag.evaluados_semana.get(s, ())) / (160 - 2) for s in SEMANAS_COMPLETAS])),
                             concordancia_agente=ag.concordantes / ag.evaluaciones, evaluaciones_agente=ag.evaluaciones,
                             concordancia_manual=sum(b_['concordantes'] for b_ in man.barridos) / sum(b_['leidos'] for b_ in man.barridos),
                             lecturas_manual=sum(b_['leidos'] for b_ in man.barridos),
                             revision_manual_por_ciclo=float(np.mean([sum(h['accionable'] for h in b_['hallazgos']) for b_ in man.barridos if b_['semana'] in SEMANAS_COMPLETAS])),
                             revision_agente_por_ciclo=len({d['episodio'] for d in ag.decisiones if d['accionable'] and not d['sombra']}) / len(SEMANAS_COMPLETAS),
                             alertas_cobertura=len(ag.alertas), episodios=len(ag.episodios), decisiones=len(ag.decisiones),
                             evidencia_completa=sum(1 for x in regs_e1 if ev.completo(x)), evidencia_total=len(regs_e1),
                             cadena_integra=ev.verificar_cadena()),
        sello_calendario=g.sello, sombra=r['sombra'],
        km=dict(manual=km_m.tolist(), agente=km_a.tolist()))

def main(salida, dir_clas, ruta_hist='resultados/historico/hallazgos.csv'):
    from experimentos import utilidad_sintetico as U
    os.makedirs(salida, exist_ok=True)
    congelado, h = cargar_congelado(dir_clas)
    r = ejecutar(2026, congelado, salida)
    res = analizar(r); res['modelo_congelado_sha256'] = h
    r['obs'].to_csv(os.path.join(salida, 'observaciones_par_ciclo.csv'), index=False)
    r['tiempos'].to_csv(os.path.join(salida, 'eventos_tiempos.csv'), index=False)
    json.dump(r['gemelo'].calendario, open(os.path.join(salida, 'calendario_sellado.json'), 'w'), indent=1)
    pd.DataFrame(r['agente'].decisiones).to_csv(os.path.join(salida, 'decisiones_agente.csv'), index=False)
    with open(os.path.join(salida, 'evidencia_e1.jsonl'), 'w') as f:
        for x in r['evidencia'].registros: f.write(json.dumps(x, ensure_ascii=False, default=str) + '\n')
    barr = [dict(semana=b['semana'], barrido=b['t'], publicacion=b['publicacion'], dia_habil=b['dia_habil'], hallazgos=len(b['hallazgos']),
                 accionables=sum(h['accionable'] for h in b['hallazgos'])) for b in r['manual'].barridos]
    pd.DataFrame(barr).to_csv(os.path.join(salida, 'barridos_manuales.csv'), index=False)
    json.dump(res, open(os.path.join(salida, 'resultados_e1.json'), 'w'), ensure_ascii=False, indent=1, default=float)
    gem = U.hallazgos_gemelo(r); hist = pd.read_csv(ruta_hist); util = U.evaluar(gem, congelado)
    util['sensibilidad'] = U.analisis_sensibilidad(r['tiempos'], hist, congelado)
    json.dump(U.comparacion_homogenea(gem, hist, congelado), open(os.path.join(salida, 'comparacion_homogenea.json'), 'w'), ensure_ascii=False, indent=1, default=float)
    json.dump(util, open(os.path.join(salida, 'utilidad_sintetico.json'), 'w'), ensure_ascii=False, indent=1, default=float)
    return r, res

if __name__ == '__main__':
    t0 = time.time(); r, res = main('resultados/piloto', 'resultados/clasificacion')
    for k in ('observaciones', 'h2', 'h1', 'complementarios'):
        print(k, json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in res[k].items()}, ensure_ascii=False, default=str)[:1500])
    print('sombra:', res['sombra']); print(f'{time.time() - t0:.0f} s')
