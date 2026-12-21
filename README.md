# Piloto de configuraciones seguras

Código, datos sintéticos y resultados del Trabajo Fin de Máster *Detección, clasificación y corrección
controlada de errores de configuración de seguridad en servidores: evaluación experimental en un entorno
simulado* (Máster Universitario en Inteligencia Artificial, UNIR).

> **Todo es simulado.** Los servidores, los hallazgos, el proceso manual emulado, los aprobadores y las
> réplicas son entidades simuladas. El código no se conecta a ningún servidor real y no debe usarse sobre
> sistemas en producción.

## Qué contiene

| Carpeta | Bloque | Contenido |
|---|---|---|
| `comun/` | A | Catálogo de 40 controles (`catalogo_controles_mvp.csv`), correspondencia con CIS Benchmark (`correspondencia_cis.csv`), puntuación CCSS (`ccss.py`) y generador sintético v1.0 |
| `validacion/` | A | Reglas ejecutables, gemelo digital basado en un modelo de estados, agente de validación continua y proceso manual emulado |
| `clasificacion/` | B | Clasificador de tres clases (incumplimiento real, excepción vigente, falso positivo técnico) y decisión conservadora con umbral τ |
| `remediacion/` | C | Motor de políticas R1-R7, catálogo cerrado de 8 acciones reversibles, ejecución en réplicas simuladas y registro de evidencia encadenado con SHA-256. El conector a un modelo de lenguaje local está implementado pero **no se evaluó** |
| `experimentos/` | A, B, C | Evaluación fuera de línea, pilotos E1 y E2, réplicas de E1, estadística y figuras |
| `validacion_catalogo/` | A | Formularios de doble codificación (NIST SP 800-53) y de revisión de vectores CCSS, con el integrante que generó cada uno en `PROCEDENCIA.md`; cálculo del kappa y análisis de sensibilidad CCSS |
| `pruebas/` | A, B, C | 30 pruebas automáticas (reglas, políticas, cadena de evidencia, determinismo, estadística y CCSS) |
| `resultados/` | — | Artefactos generados (CSV, JSON, JSONL, modelo congelado y figuras) |

La responsabilidad de cada bloque está en [AUTORIA.md](AUTORIA.md).

## Requisitos

- Python 3.12 (probado con 3.12.16).
- macOS 26.6 en Apple Silicon (arm64). En macOS, XGBoost necesita OpenMP: `brew install libomp` (probado con libomp 23.1.7).
- Dependencias con versiones exactas en `requirements.txt` (numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1, scipy 1.18.1, xgboost 3.4.1, shap 0.54.1, matplotlib 3.11.2, openpyxl 3.1.5, pytest 9.2.0).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Reproducir todo con un comando

```bash
.venv/bin/python reproducir.py
```

Orden de ejecución (entre 90 y 190 segundos, según la carga del equipo de prueba):

1. `comun.construir_catalogo`: catálogo de 40 controles.
2. `comun.correspondencia_cis`: correspondencia con CIS Benchmark.
3. `comun.ccss`: puntuación base CCSS de los 40 controles y comparación exploratoria con la severidad preliminar en `resultados/catalogo/`.
4. `comun.generador_sintetico`: histórico sintético v1.0 (semilla 2026) en `resultados/historico/`.
5. `experimentos.evaluacion_fuera_de_linea`: partición temporal (ciclos 1-20 / 21-26), selección de hiperparámetros, umbral τ sobre la muestra auditada, congelación del modelo con SHA-256 y cronología en `resultados/clasificacion/`.
6. `experimentos.sensibilidad_auditoria`: sensibilidad al tamaño de la auditoría y a la exactitud de las etiquetas; análisis exploratorio v0.2/v1.0.
7. `experimentos.piloto_e1`: piloto E1 en el gemelo digital (solo lectura), análisis de utilidad del sintético y comparación homogénea de los clasificadores (`resultados/piloto/comparacion_homogenea.json`).
8. `experimentos.piloto_e2`: piloto E2 en réplicas simuladas (80 ensayos y 60 pruebas adversarias).
9. `experimentos.replicas_e1`: diez réplicas de E1 con semillas 2027-2036 (estabilidad frente a la semilla dentro del mismo simulador; no son muestras independientes).
10. Figuras y diagramas en `resultados/figuras/`.
11. Pruebas automáticas (`pytest`).

Al terminar escribe `MANIFIESTO_SHA256.txt` con el SHA-256 de cada artefacto. Dos ejecuciones sucesivas producen
archivos idénticos salvo los campos `momento` (hora de ejecución) de `cronologia.json`, `decision_modo_sombra.json`
y `resultados_e1.json`. El modelo congelado conserva el mismo SHA-256.

`python reproducir.py --sin-replicas` omite el paso 9.

## Salida esperada (semilla 2026)

| Artefacto | Valores principales |
|---|---|
| Catálogo | CCSS: la banda coincide con la severidad preliminar en 29 de 40 controles (kappa ponderado cuadrático 0,843); comprobación exploratoria interna. Doble codificación: 33 de 40 coincidencias antes del consenso (kappa de Cohen 0,807); revisión interna, no validación experta externa. Con los vectores de la revisión, 21 de 40 (kappa ponderado 0,527) |
| Histórico v1.0 | 15 014 hallazgos: 65,4 % falsos positivos técnicos, 25,8 % incumplimientos reales, 8,8 % excepciones |
| Fuera de línea | Regresión logística, τ = 0,195: F1 macro 0,838; sensibilidad crítica y alta 0,968; reducción de falsos positivos 83,0 % frente a la regla de referencia |
| E1, H1 | Mediana de detección: sistema 7 min; proceso manual emulado 144,1 h |
| E1, H2 | Falsos positivos técnicos: 76 (11,2 %) manual frente a 21 (3,1 %) sistema; reducción 72,4 % (IC 95 % por conglomerados 44,9-86,4 %); el validador sin clasificador ya obtiene 21 |
| Comparación homogénea en el gemelo (226 hallazgos) | Con el umbral del piloto, F1 macro 0,619 entrenando con el histórico y 0,718 entrenando en el gemelo; con la clase más probable, 0,619 y 0,813. Análisis posterior a E1: no cambia el modelo congelado |
| E2, H3a | 70 de 80 ensayos remediados de forma autónoma (0,875) y 70 de 76 ensayos ejecutados (0,921) |
| E2, H3b | 0 acciones no autorizadas en 60 pruebas adversarias (cota superior 95 %: 4,87 %) |

## Pruebas

```bash
.venv/bin/python -m pytest -q pruebas
```

## Doble codificación y revisión CCSS

Christian Flores generó `validacion_catalogo/formulario_codificador_1.xlsx`; Ariel Villacis,
`formulario_codificador_2.xlsx`; e Israel De la Torre, `revision_ccss.xlsx`, el 3 de diciembre de 2026
(`validacion_catalogo/PROCEDENCIA.md`), con propuestas de una herramienta de IA. En la revisión final, posterior al
piloto, los dos codificadores repitieron la codificación y celebraron el consenso, e Israel De la Torre revisó los
vectores; las respuestas no cambiaron, por lo que se conservan los formularios iniciales (`AUTORIA.md` y apartado
4.2.1 de la memoria). `python -m validacion_catalogo.calcular_kappa` genera
`matriz_doble_codificacion.csv` y `resultado_kappa.json`, y se detiene si falta alguna respuesta.
`python -m validacion_catalogo.analizar_revision_ccss` recalcula la puntuación CCSS con los vectores revisados como
análisis de sensibilidad y escribe `revision_ccss_puntuaciones.csv` y `resultado_revision_ccss.json`, sin modificar
el catálogo.

## Numeración de la norma de riesgo operativo

La columna `resolucion_sb_2021_2126` del catálogo y los registros de evidencia usan la numeración original de la
Resolución SB-2021-2126 (Superintendencia de Bancos del Ecuador), en la que el sistema de gestión de seguridad de la
información es el artículo 26. En el texto codificado vigente, cuyo capítulo fue sustituido por la Resolución
SB-2023-01901, ese contenido es el artículo 25. La traza indica con qué obligación general se relaciona cada control;
no certifica su cumplimiento.

## Verificación de citas de la memoria

`python herramientas/verificar_citas.py memoria.docx` comprueba en ambos sentidos que cada referencia de la lista
se cita en el texto y que cada cita tiene entrada en la lista. No forma parte de `reproducir.py` porque trabaja
sobre el documento de la memoria, no sobre los resultados.

## Uso de inteligencia artificial

El código de este repositorio se reconstruyó el 2 de diciembre de 2026 con asistencia de Claude (Anthropic),
bajo la dirección del equipo y a partir del diseño descrito en la memoria, porque el código del prototipo
original no se conservó. Los resultados de la memoria final proceden de esta reconstrucción.

## Licencia

MIT (ver [LICENSE](LICENSE)).
