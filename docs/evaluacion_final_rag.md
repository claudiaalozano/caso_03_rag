# Evaluación final de Economic History AI

El RAG contestó 25 de 27 preguntas. En la revisión del contenido, 16 respuestas quedaron plenamente respaldadas (59,3 % de las 27). La cobertura aumentó, pero la proporción de respuestas completas entre las emitidas bajó del 73,7 % al 64 %. El principal riesgo sigue siendo añadir detalles que las citas no justifican.

| Medida | Word | Auditoría previa | Final |
|---|---:|---:|---:|
| Respondidas | 13 | 19 | 25 |
| Correctas | 12 | 14 | 16 |
| Parciales | 1 | 5 | 9 |
| Totalmente incorrectas | 0 | 0 | 0 |
| Falsos rechazos o posibles en las series anteriores | 14 | 8 | 2 |
| Rechazos justificados | 0 | 0 | 0 |
| Errores técnicos observados | 0 | 0 | 0 |
| Errores en cifras SQL | 0/3 | 0/3 | 0/3 |
| Etiquetas sin ficha | 0/25 | 0/37 | 0/54 |
| Respuestas con reservas de respaldo o alcance, excluida mera incompletitud | 1 | 5 | 8 |

## Alcance y método

Ejecución del 16 de diciembre de 2026 con el cliente de prueba Flask, POST /api/question, V1, DuckDB, recuperación y reranking locales, generación y revisión reales por Claude. HTTP 200 en los 27 casos. El motor tuvo huella SHA-256 10bef3b36de0bd263322bf12360690a6449a136b261a965904f21382272a4e0d. No se reinició ni desplegó el servicio de producción. Se utilizó exclusivamente la columna de preguntas previamente extraída del Word. No se repitió la generación con V2.

[Registro clasificado por pregunta](../data/evaluation/hybrid/final_review.jsonl) con respuestas, búsquedas, resultados SQL cuando proceden, contextos completos, borradores, dictámenes y referencias. [Traza original](../data/evaluation/hybrid/final_10bef3b36d.jsonl) y [evaluación anterior](diagnostico_rechazos.md). Las dos primeras columnas conservan la clasificación anterior. El Word no incluye las trazas originales.

La revisión cualitativa contrasta las afirmaciones con sus pasajes. Una omisión o extrapolación incluso accesoria resta la categoría de correcta. No equivale a una revisión humana independiente. Los 54 textos citados se cotejaron con el pasaje de su identificador, título y página PDF cuando correspondía. Un identificador válido no garantiza que la afirmación sea fiel. Además de los tres controles SQL, se detectaron problemas de comparación o alcance cuantitativo documental en 3, 14, 20 y 25. No hay un recuento histórico homogéneo de estos errores secundarios. La repetición de la inflación argentina reduce la independencia de la muestra.

## Cambios y comprobaciones

Antes del ensayo se acotó la revisión a las fuentes citadas conservando sus números, se reforzaron las instrucciones sobre alcance y partes y se conservaron los pasajes útiles del primer intento al ampliar la búsqueda. Sin bajar umbrales. El control de alcance evita que una cita se valide con un pasaje ajeno, aunque también puede dejar fuera matices de otros documentos. Las 43 pruebas pasaron. Coincidió la huella conjunta de 147 archivos de bases y embeddings. No se alteró el frontend.

En 24 y 26 la descomposición permitió responder las dos partes. En 25 también hubo subconsultas y se respondió a ambas, pero se trasladó un intervalo entre agregados distintos. En 23 la consulta conjunta bastó para los dos hitos monetarios, aunque se añadió un país ausente. El caso 2 superó la tercera revisión con una afirmación cierta pero insuficiente.

## Rechazos

Se contrastaron los contextos actuales con las búsquedas diagnósticas conservadas de [V1](../data/evaluation/hybrid/v1.jsonl) y [V2](../data/evaluation/hybrid/v2.jsonl) sobre las colecciones sin cambios. Se considera falso rechazo si era posible dar al menos una respuesta parcial pertinente.

- **10.** En ambas colecciones Nixon shock describe la devaluación y el paso a flotación. WESS 2017, pp. 65–66, aporta presión sobre el régimen y su extensión, con gráficos intercalados. El contexto actual sí contenía esos documentos. Dos auditorías rechazaron nexos causales añadidos y el rescate no publicó la secuencia verificable. Es razonable descartar ese borrador, pero se podía explicar la transición con cautela.
- **27.** En ambas colecciones Oil Shock of 1973-74, p. 2, relaciona el encarecimiento generalizado de insumos con presión inflacionaria y menor crecimiento. El segmento pertinente quedó fuera del top 5 en ambas. En el contexto final entró otro segmento de la misma página. Las dos revisiones objetaron una relación añadida con Bretton Woods. El fallo principal fue de selección. No bastaba comprobar el número de página.

La mejora demostrada en esta pasada es de seis respuestas emitidas y dos completas frente a la anterior. No demuestra causalidad de cada cambio, estabilidad entre ejecuciones ni precisión fuera de este banco. Faltan negativos genuinos, repeticiones y preguntas inéditas para medir esos aspectos. Conviene contrastar individualmente cada cifra con su indicador y periodo, y revisar las afirmaciones accesorias antes de desplegar.

## Detalle

La columna de revisiones cuenta los dictámenes de Claude. Todas las respuestas publicadas tuvieron aprobación final. Esa aprobación no decide la nota.

| Nº | Pregunta | Resultado | Revisiones | Contraste |
|---|---|---|---:|---|
| 1 | Es correcto decir que el crac bursátil de 1929 y la Gran Depresión fueron lo mismo? | Correcta | 1 | Distingue ambos fenómenos y conserva el debate causal. |
| 2 | Cómo afectó la Gran Depresión a la agricultura? | Parcial | 3 | F5 solo dice que fue de los sectores más afectados en EE. UU. Falta explicar cómo. Great Depression §0 describe pérdidas de tierras y caída de precios agrícolas. |
| 3 | Qué relación hubo entre la Segunda Guerra Mundial y la salida de la Gran Depresión? | Parcial | 1 | F1 recoge desacuerdo sobre la importancia del gasto bélico. La respuesta da por indiscutible la causalidad y equipara inversión industrial y total. |
| 4 | Dónde y cuándo se acordó el sistema de Bretton Woods? | Correcta | 1 | Lugar, mes y conferencia respaldados. |
| 5 | Cuáles eran los objetivos económicos del sistema de Bretton Woods? | Correcta | 1 | Estabilidad cambiaria, cooperación y comercio con respaldo. |
| 6 | Cómo funcionaba la relación entre el dólar, el oro y las demás monedas en Bretton Woods? | Correcta | 1 | Dólar, oro y bandas de cambio bien diferenciados. |
| 7 | Para qué se creó el Fondo Monetario Internacional? | Parcial | 1 | F2 atribuye la financiación del desarrollo a dos instituciones conjuntamente. No demuestra ese cometido del FMI por separado. |
| 8 | Cuál era la función original del Banco Internacional de Reconstrucción y Fomento? | Parcial | 1 | F2 respalda reconstrucción y préstamos. F1 habla del Banco Mundial y no delimita la clientela específica del BIRF. |
| 9 | Qué decisión tomó Richard Nixon respecto al oro en agosto de 1971? | Correcta | 1 | Decisión, fecha y suspensión de la conversión respaldadas. |
| 10 | Por qué se extendieron los tipos de cambio flotantes en 1973? | Falso rechazo | 2 | Hay base para una explicación limitada de la transición, no para el ajuste automático propuesto. Véase el diagnóstico. |
| 11 | En qué consistieron las reformas económicas iniciadas en China en 1978? | Correcta | 1 | Distingue medidas, propósito y adopción gradual. |
| 12 | Qué características tenía la planificación central en la economía soviética? | Correcta | 2 | Planes, metas y precios respaldados tras corrección. |
| 13 | Qué efectos económicos acompañaron la disolución de la Unión Soviética en 1991? | Correcta | 1 | F1, F2 y F5 respaldan deuda heredada, recesión e inflación. |
| 14 | Qué factores caracterizaron la industrialización de Corea del Sur durante la segunda mitad del siglo XX? | Parcial | 1 | F1 suma préstamos e indemnizaciones. La respuesta atribuye el importe a préstamos y transferencia tecnológica. |
| 15 | Por qué Argentina afrontó una inflación elevada en 2022 | Parcial | 1 | El impacto inicial de alimentos y energía está documentado. F1 no establece su primacía sobre todos los factores internos. |
| 16 | Cuánto cayó el PIB real de España en 2020 según las cuentas nacionales de la ONU del proyecto? | Correcta | 1 | ONU, variación anual del PIB de −10,94 %, no nivel. |
| 17 | Cuál fue la inflación de precios de consumo de Argentina en 2022 según el Banco Mundial? | Correcta | 1 | Banco Mundial, IPC anual del 72,43 %. |
| 18 | Cuál fue la inflación de precios de consumo de Argentina en 2022 | Correcta | 1 | Mismo indicador y valor, pregunta sin fuente explícita. |
| 19 | Cuánto se contrajo aproximadamente el PIB mundial entre 1929 y 1932 | Correcta | 1 | Estimación mundial del 15 % con intervalo correcto. |
| 20 | Cuánto cayó el PIB estadounidense durante la Gran Depresión? | Parcial | 1 | El 30 % de PIB estadounidense es correcto. F2 compara producción industrial, insuficiente para comparar caídas de PIB. |
| 21 | Qué tasa aproximada de desempleo alcanzó Estados Unidos en 1933? | Correcta | 2 | F4 respalda el 24,9 % como estimación de Lebergott. |
| 22 | Cuántos países participaron en la conferencia de Bretton Woods de 1944? | Correcta | 1 | 44 países, diferenciados de los 730 delegados. |
| 23 | En qué años se introdujeron el euro y sus billetes y monedas? | Parcial | 1 | Distingue 1999 y 2002. F3 no identifica a España entre los once países. |
| 24 | En qué año comenzó la Gran Depresión y por qué las quiebras bancarias la agravaron | Correcta | 1 | Responde año y mecanismo bancario con citas separadas. |
| 25 | Qué ocurrió con el PIB estadounidense durante la Gran Depresión y por qué creció la carga real de deuda? | Parcial | 1 | Explica la deflación de deudas. F2 fecha la caída mundial, pero no asigna explícitamente ese mismo intervalo a la caída estadounidense del 30 %. |
| 26 | En qué año se firmaron los acuerdos de Bretton Woods y qué instituciones impulsaron? | Correcta | 1 | Fecha e instituciones identificadas. |
| 27 | Por qué la crisis del petróleo de 1973 generó inflación y frenó la actividad? | Falso rechazo | 2 | El pasaje causal quedó fuera de los cinco primeros. Véase el diagnóstico. |
