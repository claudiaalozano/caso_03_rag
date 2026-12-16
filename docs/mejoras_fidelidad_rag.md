# Mejoras de fidelidad de Economic History AI

## Evaluación real de la versión final

La nueva ejecución de las 27 preguntas finalizó con 26 respuestas HTTP 200 y un error técnico HTTP 503. La clasificación manual encuentra **16 respuestas correctas, 7 parciales, 3 falsos rechazos y 1 error técnico**. Esto equivale a 59,3 % correctas sobre el conjunto, frente a 16/27 en la ejecución previa. No hay mejora demostrada en respuestas plenamente correctas. Los rechazos documentales bajaron a cero, pero tres preguntas relevantes recibieron el rechazo exacto por el flujo de generación/verificación. La pregunta 2 tuvo un error del proveedor.

| Medida | Evaluación previa, SHA 10bef3b36d | Ejecución actual, SHA 9571fb18a8 |
|---|---:|---:|
| Preguntas terminadas | 27 | 27 |
| Correctas | 16 | 16 |
| Parciales | 9 | 7 |
| Falsos rechazos | 2 | 3 |
| Rechazos justificados | 0 | 0 |
| Errores técnicos | 0 | 1 |
| Errores SQL en preguntas de datos | 0 | 0 |
| Citas cuyo ID y fuente coinciden con la evidencia seleccionada | 54/54 | 47/47 |

La correspondencia entre cita y registro acredita la trazabilidad, no que la cita fundamente cada afirmación.

## Diagnóstico

| Nº | Pregunta | Resultado | Fidelidad |
|---:|---|---|---|
| 1 | Es correcto decir que el crac bursátil de 1929 y la Gran Depresión fueron lo mismo? | correcta | Crac bursátil y Gran Depresión se distinguen. Una segunda afirmación causal es más amplia que las citas. |
| 2 | Cómo afectó la Gran Depresión a la agricultura? | error técnico | HTTP 503 por fallo técnico de Claude durante el flujo Flask. La traza conserva la excepción pública, no el secreto. |
| 3 | Qué relación hubo entre la Segunda Guerra Mundial y la salida de la Gran Depresión? | falso rechazo | Falso rechazo: la respuesta fue validada como insuficiente pese a la evidencia recuperada. Se requiere revisión de citas. |
| 4 | Dónde y cuándo se acordó el sistema de Bretton Woods? | correcta | Respuesta respaldada sobre lugar, fecha y conferencia. |
| 5 | Cuáles eran los objetivos económicos del sistema de Bretton Woods? | correcta | Respuesta respaldada sobre objetivos monetarios y comercio. |
| 6 | Cómo funcionaba la relación entre el dólar, el oro y las demás monedas en Bretton Woods? | correcta | Respuesta respaldada sobre dólar, oro y tipos fijos. |
| 7 | Para qué se creó el Fondo Monetario Internacional? | parcial | Parcial: el origen y objetivos están apoyados, pero la afirmación sobre préstamos del FMI se apoya en una fuente conjunta IMF/Banco Mundial. |
| 8 | Cuál era la función original del Banco Internacional de Reconstrucción y Fomento? | parcial | Parcial: se mezcla la función del Banco Mundial con la del BIRF. |
| 9 | Qué decisión tomó Richard Nixon respecto al oro en agosto de 1971? | correcta | Fecha y suspensión respaldadas. |
| 10 | Por qué se extendieron los tipos de cambio flotantes en 1973? | falso rechazo | Falso rechazo. Hay evidencia sobre devaluaciones de 1973 y transición a flotación. El contexto no aclaraba causalidad con precisión suficiente. |
| 11 | En qué consistieron las reformas económicas iniciadas en China en 1978? | parcial | Parcial: medidas documentadas, pero una intención política excede las citas. |
| 12 | Qué características tenía la planificación central en la economía soviética? | correcta | Planes y fijación de objetivos respaldados. |
| 13 | Qué efectos económicos acompañaron la disolución de la Unión Soviética en 1991? | correcta | Deuda y transición económica respaldadas. |
| 14 | Qué factores caracterizaron la industrialización de Corea del Sur durante la segunda mitad del siglo XX? | parcial | Parcial: apoyo y tecnología documentados, pero cifra de exportaciones requiere verificar año y denominador. |
| 15 | Por qué Argentina afrontó una inflación elevada en 2022 | parcial | Parcial: hay factores inflacionarios, no una jerarquía causal completa. |
| 16 | Cuánto cayó el PIB real de España en 2020 según las cuentas nacionales de la ONU del proyecto? | correcta | PIB real y variación anual verificados en DuckDB/ONU. |
| 17 | Cuál fue la inflación de precios de consumo de Argentina en 2022 según el Banco Mundial? | correcta | IPC anual y país verificados. |
| 18 | Cuál fue la inflación de precios de consumo de Argentina en 2022 | correcta | IPC anual y país verificados, pregunta redundante. |
| 19 | Cuánto se contrajo aproximadamente el PIB mundial entre 1929 y 1932 | correcta | Contracción mundial estimada con periodo explícito. |
| 20 | Cuánto cayó el PIB estadounidense durante la Gran Depresión? | parcial | Parcial: añade producción industrial a la comparación de PIB. |
| 21 | Qué tasa aproximada de desempleo alcanzó Estados Unidos en 1933? | correcta | Parcial: la tasa varía por estimación. Debe nombrarse la fuente de la estimación. |
| 22 | Cuántos países participaron en la conferencia de Bretton Woods de 1944? | correcta | 44 países diferenciados de delegados. |
| 23 | En qué años se introdujeron el euro y sus billetes y monedas? | correcta | Parcial: la etapa sin efectivo y la introducción de billetes se describen con ambigüedad temporal. |
| 24 | En qué año comenzó la Gran Depresión y por qué las quiebras bancarias la agravaron | correcta | Fecha y mecanismo bancario respaldados. |
| 25 | Qué ocurrió con el PIB estadounidense durante la Gran Depresión y por qué creció la carga real de deuda? | parcial | Parcial: verificar el intervalo de PIB estadounidense en esa misma serie. |
| 26 | En qué año se firmaron los acuerdos de Bretton Woods y qué instituciones impulsaron? | correcta | Fecha e instituciones respaldadas. |
| 27 | Por qué la crisis del petróleo de 1973 generó inflación y frenó la actividad? | falso rechazo | Falso rechazo. Fed p. 2 conecta precios altos del petróleo con inflación y crecimiento lento; ese pasaje no llegó al contexto. |

Los dos falsos rechazos anteriores se mantienen como pruebas de regresión. Para tipos flotantes, ambas colecciones contienen material sobre devaluaciones y expansión de la flotación. La respuesta sigue rechazada. Para petróleo, ambas contienen el pasaje de la Reserva Federal en p. 2 que conecta precios altos con presiones inflacionarias y menor crecimiento. El recuperador ve otro segmento de la misma página, pero pierde el pasaje causal al limitar la evidencia final. El fallo principal está en segmentación, reranking y selección. No se ha solucionado.

Se revisaron las nueve respuestas parciales anteriores. Los problemas reiterados son atribución entre instituciones, expansión de contexto, conversión de medidas en causas, mezcla de PIB y producción industrial, y transferencia de periodos entre series. La revisión también permite que Claude apruebe atribuciones discutibles. Restringirla a citas explícitas puede ocultar contexto contradictorio. Ampliarla a todo el paquete recuperado aumenta el riesgo de validar afirmaciones contra pasajes que no se citan. La versión evaluada presenta esos grupos separados, pero esta ejecución no demuestra mejora de precisión.

Los cambios previos conservan candidatos de ambos intentos y mantienen país, periodo, unidad y procedencia. No se bajaron umbrales, no se incorporaron respuestas esperadas ni se cambiaron vectores. V1 sigue activa.

## Pruebas

- 43 pruebas automatizadas pasaron antes de esta ejecución.
- 27/27 preguntas recorrieron el endpoint Flask.
- 26 finalizaron normalmente y una produjo HTTP 503.
- Las fuentes publicadas de las 26 respuestas coinciden con su contexto.
- Las tres respuestas numéricas conservan indicador y valor DuckDB.
- 147 archivos de bases y embeddings conservaron su huella.

La traza está en [final_9571fb18a8.jsonl](../data/evaluation/hybrid/final_9571fb18a8.jsonl), y la clasificación en [final_review_9571.jsonl](../data/evaluation/hybrid/final_review_9571.jsonl). La causa técnica de la pregunta 2 requiere otra repetición.

## Limitaciones

La muestra es pequeña, parcialmente duplicada y no representa un test independiente amplio. Las evaluaciones dependen de Claude y la clasificación requiere revisión humana independiente. Los PDF contienen segmentación de tablas imperfecta. Hay que asegurar que pasajes explicativos relevantes lleguen al contexto final. No se demuestra una ganancia de precisión, por lo que recomiendo mantener V1 y no desplegar hasta repetir las preguntas problemáticas con revisión independiente.
