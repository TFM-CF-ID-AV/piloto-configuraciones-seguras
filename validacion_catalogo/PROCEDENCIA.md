# Procedencia de los formularios de validación del catálogo

- `formulario_codificador_1.xlsx`, `formulario_codificador_2.xlsx` y `revision_ccss.xlsx` contienen
  propuestas generadas con una herramienta de inteligencia artificial generativa el 3 de diciembre de 2026.
  La versión inicial de cada archivo llevaba la nota «Borrador generado con IA; pendiente de revisión y
  validación personal». No consta qué herramienta ni qué modelo se usó.
- Los integrantes que figuran en cada formulario (Christian Paúl Flores Terreros, codificador 1; Ariel Eduardo
  Villacís De la Cueva, codificador 2; Israel Sebastián De la Torre Trujillo, revisión CCSS) adoptaron esas
  propuestas sin modificarlas: las versiones entregadas coinciden con los borradores en todas sus respuestas,
  notas y motivos.
- Por tanto, no constituyen una doble codificación humana independiente ni una revisión experta de los
  vectores. `resultado_kappa.json` mide la coincidencia entre dos codificaciones generadas con IA. En las siete
  discrepancias, la segunda opción anotada en el formulario 2 es la primera del formulario 1, y en seis de ellas
  ocurre también a la inversa, lo que indica que ambas proceden de un mismo proceso de generación. No hubo sesión
  de consenso.
- La revisión CCSS se analiza solo como sensibilidad con `analizar_revision_ccss.py`; los vectores del
  catálogo (`comun/catalogo_controles_mvp.csv`) y los resultados de `comun/ccss.py` no se modifican.
