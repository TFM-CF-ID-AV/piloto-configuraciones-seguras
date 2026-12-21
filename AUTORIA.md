# Autoría y responsabilidad por bloque

| Bloque | Responsable | Carpetas y archivos |
|---|---|---|
| A · Validación continua | Israel Sebastián De la Torre Trujillo | `comun/construir_catalogo.py`, `comun/catalogo.py`, `comun/correspondencia_cis.py`, `comun/ccss.py`, `comun/generador_sintetico.py`, `validacion/`, `validacion_catalogo/`, `pruebas/test_reglas.py`, `pruebas/test_ccss.py` |
| B · Clasificación supervisada | Christian Paúl Flores Terreros | `clasificacion/`, `experimentos/evaluacion_fuera_de_linea.py`, `experimentos/sensibilidad_auditoria.py`, `experimentos/utilidad_sintetico.py` |
| C · Remediación gobernada | Ariel Eduardo Villacís De la Cueva | `remediacion/`, `experimentos/piloto_e2.py`, `pruebas/test_politica.py`, `pruebas/test_evidencia.py` |
| Común | Equipo | `experimentos/piloto_e1.py`, `experimentos/replicas_e1.py`, `experimentos/estadistica.py`, figuras, `reproducir.py`, pruebas de determinismo y estadística |

Director del TFM: Joaquín Gaspar Medina Arco.

El código se reconstruyó con asistencia de una herramienta de inteligencia artificial (Claude, Anthropic); el
equipo definió el diseño, comprobó los resultados con las pruebas automáticas y responde de su contenido. La revisión
manual del código por cada responsable de bloque está pendiente y se registrará aquí, con fecha y alcance. El historial de
confirmaciones de cambios (commits) de este repositorio registra quién publicó cada cambio; como todas las publicaciones
se hicieron desde la cuenta del responsable del bloque C, el historial no acredita por sí solo la autoría individual. El generador sintético
se asigna al bloque A y el clasificador al bloque B para separar a quien genera los datos de quien los modela,
una mitigación organizativa de la circularidad, no un control suficiente.

## Cambios posteriores a la reconstrucción

| Fecha | Bloque | Cambio | Motivo |
|---|---|---|---|
| 3 de diciembre de 2026 | C | Prueba `test_r3_riesgo_critico_se_deniega_incluso_con_aprobacion` en `pruebas/test_politica.py`; el total pasa de 29 a 30 pruebas. | Las 60 pruebas adversarias de E2 no activan la denegación por riesgo crítico de R3, porque las ocho acciones del catálogo son de severidad media o baja. La prueba amplía el catálogo con dos acciones hipotéticas para comprobar esa denegación, también con una aprobación firmada. Se añadió con asistencia de IA y no sustituye a la revisión manual del bloque C. |
| 7 de diciembre de 2026 | A, B y C | Formularios de doble codificación y de revisión CCSS en `validacion_catalogo/`, con el kappa (`resultado_kappa.json`) y el nuevo `analizar_revision_ccss.py`. | Christian Flores generó el formulario del codificador 1, Ariel Villacis el del codificador 2 e Israel De la Torre la revisión CCSS, el 3 de diciembre de 2026 (`validacion_catalogo/PROCEDENCIA.md`). Los generaron con propuestas de una herramienta de IA. En la revisión final, posterior al piloto, los responsables de los bloques B y C repitieron la codificación y celebraron el consenso, y el del bloque A revisó los vectores; las respuestas no cambiaron. Es una revisión interna, no una validación experta externa. El análisis CCSS es de sensibilidad y no cambia los vectores del catálogo. Los guiones se escribieron con asistencia de IA. |
| 21 de diciembre de 2026 | B y común | `comparacion_homogenea` en `experimentos/utilidad_sintetico.py`, con su salida en `resultados/piloto/comparacion_homogenea.json`; figuras 5, 6, 11 y 12 con el término «sistema», el conector de lenguaje fuera del flujo evaluado y el enlace entre los módulos 2 y 3 marcado como no ejercitado; notas en el README sobre la norma de riesgo operativo. | Observaciones del director a la tercera entrega. La comparación aplica a los dos clasificadores las mismas reglas de decisión; es posterior a E1 y no cambia el modelo congelado, el umbral ni ningún resultado anterior. Se escribió con asistencia de IA. |
