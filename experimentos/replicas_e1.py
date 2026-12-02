"""Diez replicas de E1 con otras semillas del gemelo, con el mismo modelo congelado y umbral.
Miden la sensibilidad de los resultados a la semilla DENTRO del mismo simulador: comparten
generador, mecanismos, catalogo, modelo, logica del gemelo y politica. No son muestras
independientes del fenomeno real."""
import json, os
import pandas as pd
from experimentos import piloto_e1 as P1

SEMILLAS = list(range(2027, 2037))

def main(salida, dir_clas):
    congelado, _ = P1.cargar_congelado(dir_clas); filas = []
    for s in SEMILLAS:
        r = P1.ejecutar(s, congelado, None); a = P1.analizar(r, B=500, semilla=s)
        h1, h2, c = a['h1'], a['h2'], a['complementarios']
        filas.append(dict(semilla=s, mediana_agente_min=h1['mediana_agente_min'], mediana_manual_h=h1['mediana_manual_h'],
                          tasa_fp_manual=h2['tasa_manual'], tasa_fp_agente=h2['tasa_agente'], tasa_fp_validador=h2['tasa_validador'],
                          reduccion=h2['reduccion'], reduccion_validador=h2['reduccion_validador'],
                          ic_inf=h2['ic_reduccion_conglomerados'][0], ic_sup=h2['ic_reduccion_conglomerados'][1],
                          p_mcnemar_conglomerados=h2['mcnemar_conglomerados']['p'], icc_fp_manual=h2['icc_fp_manual'],
                          efecto_diseno=h2['efecto_diseno_fp_manual'], sens_ca_agente=h2['sens_ca_agente'],
                          sens_ca_manual=h2['sens_ca_manual'], pa_agente=c['pa_agente'], pa_manual=c['pa_manual'],
                          detectados_manual=h1['detectados_manual']))
        print(s, round(h2['reduccion'], 3), round(h2['ic_reduccion_conglomerados'][0], 3), round(h2['mcnemar_conglomerados']['p'], 4), flush=True)
    df = pd.DataFrame(filas); os.makedirs(salida, exist_ok=True)
    df.to_csv(os.path.join(salida, 'replicas_e1.csv'), index=False)
    return df

if __name__ == '__main__':
    df = main('resultados/piloto', 'resultados/clasificacion')
    print(df.describe().T[['mean', 'min', 'max']].round(3).to_string())
