# Diagnóstico de rechazos de Economic History AI

La aplicación respondió a 19 de las 27 preguntas del Word, frente a las 13 originales. Al contrastar las afirmaciones con sus fuentes, **14 de 27 quedaron plenamente fundamentadas**, frente a 12 de 27. Hubo más respuestas parciales y una regresión. Conviene mantener V1 y revisar las respuestas antes de considerar un despliegue.

## Cómo se midió

Se extrajeron 27 preguntas y respuestas de 141 párrafos del Word. La primera pregunta y parte de la respuesta estaban juntas. Se conservaron preguntas sin interrogación final y dos formulaciones casi idénticas sobre inflación. El Word nunca entró en el índice ni se enviaron sus respuestas al modelo.

Separé 16 casos de diagnóstico y reservé 11 para validación antes de implementar los cambios. La separación es por pregunta, no por acontecimiento. Se había leído el Word para extraerlo, así que es una reserva interna, sin cegamiento externo. No se usaron las respuestas reservadas para ajustar las reglas. Las preguntas originales están en [word.json](../data/evaluation/hybrid/word.json) y la revisión individual en [review.json](../data/evaluation/hybrid/review.json).

La referencia inicial es la transcripción del Word. No contiene trazas internas ni todos los fragmentos. Reproduje la ruta anterior en copias de las dos colecciones para los 14 rechazos, incluida la consulta a los resolutores SQL. Forcé búsquedas de diagnóstico aun cuando el enrutador habría parado. Solo ejecuté el reranking antiguo cuando la vía documental era alcanzable. Es una reconstrucción de etapas observables. No permite atribuir los rechazos históricos al generador, auditor o Flask con certeza.

El ensayo posterior ejecutó las 27 preguntas por el cliente de prueba de Flask, V1, recuperación local y API real de Claude. Las 27 devolvieron HTTP 200. Hubo 73 llamadas de generación, reparación y revisión. El [registro por petición](../data/evaluation/hybrid/live.jsonl) contiene los identificadores seleccionados, contadores y pasajes publicados. Sin búsquedas externas. Una respuesta cuenta como correcta cuando contesta la pregunta, respeta las unidades, fechas y alcance y se ha contrastado con las fuentes. Se penalizaron también errores accesorios y ambigüedades. La revisión es cualitativa y requiere validación humana independiente.

| Muestra | Correctas antes | Correctas después | Parciales antes → después | Rechazos antes → después |
|---|---:|---:|---:|---:|
| Diagnóstico | 6/16 | 6/16 | 1 → 3 | 9 → 7 |
| Validación | 6/11 | 8/11 | 0 → 2 | 5 → 1 |
| Total | 12/27 (44,4 %) | 14/27 (51,9 %) | 1 → 5 | 14 → 8 |

- Cobertura de respuesta del 48,1 % al 70,4 %. Los 14 rechazos iniciales y los 8 posteriores tienen al menos respaldo parcial en el corpus. La tasa de posibles falsos rechazos sobre las 27 preguntas baja del 51,9 % al 29,6 %. Se rescataron siete rechazos y se perdió W13.
- Ninguna respuesta se clasificó como totalmente incorrecta, rechazo justificado o error técnico en el Word o en esta ejecución. No hay negativos genuinos en el Word. La precisión estricta entre respuestas emitidas **bajó del 92,3 % al 73,7 %**. No se ha demostrado una mejora libre de riesgos.
- Las 25 etiquetas distintas por respuesta del Word y las 37 nuevas coincidieron con sus fichas. Para la aplicación nueva se validaron además los identificadores contra la selección. Esta exactitud estructural del 100 % no prueba fidelidad semántica. En W5, W7, W9, W20 y W23 se identificaron reservas sobre la formulación, atribución o alcance.
- Las tres respuestas SQL en ambos ensayos conservaron el dato y la unidad, aunque dos preguntan por lo mismo. La cifra histórica principal de W20 es correcta, pero la respuesta trasladó a una serie secundaria el intervalo equivocado. En W12 se corrigió una imprecisión del Word sobre el recuento institucional.

## Dónde se perdía la evidencia

| Etapa | Hallazgo y corrección |
|---|---|
| Dominio | La lista cerrada bloqueó W8, W9, W10 y W23. Se descartan intenciones ajenas claras y el resto se evalúa por recuperación y respaldo. |
| Clasificación | W7 entraba en SQL por mencionar una institución. W19, W20 y W21 se detenían sin una serie. W25 exigía SQL para una pregunta explicativa. Se distingue petición de serie, explicación, estimación histórica y parte mixta. |
| Reformulación | Una expansión genérica perdía nombres y periodos. Cada variante principal conserva el enunciado y añade términos bilingües o países disponibles. Se descomponen cláusulas coordinadas y comparaciones, con un límite para controlar el coste. |
| Recuperación | La búsqueda léxica dependía del título de informes nacionales. Ahora BM25 recorre en memoria el texto y metadatos de todos los segmentos. E5 y BM25 votan por rango con RRF. Se reservan plazas a ambas vías. Una recuperación débil activa otra con más candidatos. |
| Selección y reranking | Antes se podían excluir todos los resultados por país, fecha o puntuación, como en W14. El mismo cross-encoder puntúa una ventana y su encabezado. La coincidencia entre vías y los términos compartidos permiten conservar puntuaciones negativas moderadas. Se penalizan bibliografías y se limita la concentración por documento. Los parámetros son heurísticos y no están calibrados como probabilidades. |
| Contexto | Se intercalan resultados por subconsulta, se eliminan textos idénticos y se conservan pasajes completos, páginas, URL y secciones si existen. La ventana elegida para ordenar puede omitir la frase decisiva. |
| Generación | Solo se envían la pregunta y la evidencia elegida. Una explicación sin apoyo no debe invalidar un dato SQL verificable. Se permite responder parcialmente y aclarar el límite. |
| Verificación y Flask | Las ocho negativas nuevas llegaron a dos revisiones. El backend no recibió texto aprobado que publicar. La última revisión no demuestra por sí sola que la fuente sea insuficiente. Los errores técnicos de proveedor, truncado o dictamen ilegible pasan a 503 sin publicar texto sin verificar. Se mantienen los controles de citas y signos. |

## Revisión pregunta a pregunta

D identifica diagnóstico y V validación. Los números de sección corresponden a los JSON. Las referencias F son locales a cada respuesta.

| Caso | Pregunta | Word | Ensayo Flask | Comprobación y límite |
|---|---|---|---|---|
| 1 · D | Es correcto decir que el crac bursátil de 1929 y la Gran Depresión fueron lo mismo? | Correcta y fundamentada | Correcta y fundamentada | Wall Street crash of 1929 §6 distingue el crac de la contracción y recoge la participación bursátil. La respuesta mantiene el debate causal. |
| 2 · D | Cómo afectó la Gran Depresión a la agricultura? | Posible falso rechazo | Posible falso rechazo | Great Depression §0 documenta la caída de precios agrícolas. Antes quedaron cinco pasajes, pero la referencia concreta no llegó al nuevo top 5. Falló la segunda revisión. |
| 3 · D | Qué relación hubo entre la Segunda Guerra Mundial y la salida de la Gran Depresión? | Posible falso rechazo | Posible falso rechazo | Great Depression §12 explica el gasto de guerra y el debate sobre la recuperación. Antes sobrevivieron 2 y 3 pasajes. La nueva búsqueda localizó evidencia, pero falló la revisión. |
| 4 · V | Dónde y cuándo se acordó el sistema de Bretton Woods? | Correcta y fundamentada | Correcta y fundamentada | Bretton Woods system y Creation of the Bretton Woods System, p. 1, respaldan lugar y mes. |
| 5 · D | Cuáles eran los objetivos económicos del sistema de Bretton Woods? | Correcta y fundamentada | Parcialmente correcta | Bretton Woods Conference §1 trata estabilidad y devaluaciones. La nueva F2 habla de reducir barreras, la respuesta dice eliminarlas. |
| 6 · V | Cómo funcionaba la relación entre el dólar, el oro y las demás monedas en Bretton Woods? | Correcta y fundamentada | Correcta y fundamentada | Bretton Woods system, Fixed exchange rates, y la Fed, p. 2, explican cambio, bandas y convertibilidad. |
| 7 · D | Para qué se creó el Fondo Monetario Internacional? | Posible falso rechazo | Parcialmente correcta | Clasificación numérica por el nombre del FMI. Bretton Woods Conference §2 describe su fin. La nueva F1 acredita prestamista actual, sin establecer que esa función fuera original. |
| 8 · D | Cuál era la función original del Banco Internacional de Reconstrucción y Fomento? | Posible falso rechazo | Correcta y fundamentada | Filtro de dominio. Bretton Woods Conference §2 y Bretton Woods system respaldan reconstrucción y financiación. La nueva cita permite identificar al BIRF. |
| 9 · V | Qué decisión tomó Richard Nixon respecto al oro en agosto de 1971? | Posible falso rechazo | Parcialmente correcta | Filtro de dominio. Nixon shock §0 respalda fecha y decisión. La nueva respuesta fija el inicio de los canjes franceses en 1959 aunque F2 solo los sitúa durante una presidencia. |
| 10 · D | Por qué se extendieron los tipos de cambio flotantes en 1973? | Posible falso rechazo | Posible falso rechazo | Filtro de dominio. Bretton Woods system §31 y WESS 2017, pp. 65–66, explican la transición. La sonda V1 quedó fuera del top 5. Segunda revisión negativa. |
| 11 · V | En qué consistieron las reformas económicas iniciadas en China en 1978? | Correcta y fundamentada | Correcta y fundamentada | Reform and opening up e Economic history of China describen reformas graduales y apertura. |
| 12 · D | Qué características tenía la planificación central en la economía soviética? | Parcialmente correcta | Correcta y fundamentada | El Word convierte unos setenta ministerios y comités en setenta ministerios. Economic history of the Russian Federation §3 permite corregir el matiz. Nueva explicación respaldada sobre objetivos y precios. |
| 13 · D | Qué efectos económicos acompañaron la disolución de la Unión Soviética en 1991? | Correcta y fundamentada | Posible falso rechazo | Economy of the Soviet Union §0 y Economic history of the Russian Federation respaldan deuda y recesión. Regresión de verificación en el nuevo ensayo. |
| 14 · V | Qué factores caracterizaron la industrialización de Corea del Sur durante la segunda mitad del siglo XX? | Posible falso rechazo | Correcta y fundamentada | El filtro eliminó todos los resultados en ambas versiones pese a recuperar Economy of South Korea. La nueva F1 documenta incentivos a la exportación. |
| 15 · D | Por qué Argentina afrontó una inflación elevada en 2022 | Posible falso rechazo | Posible falso rechazo | IMF Argentina Third Review 2022, p. 28, documenta choques y demanda. Antes quedaban cinco resultados. La nueva evidencia sí llegó al ranking, con texto de gráficos mezclado. Segunda revisión negativa. |
| 16 · V | Cuánto cayó el PIB real de España en 2020 según las cuentas nacionales de la ONU del proyecto? | Correcta y fundamentada | Correcta y fundamentada | National Accounts de la ONU, PIB, variación anual de −10,94 % en 2020. Signo e indicador correctos. |
| 17 · D | Cuál fue la inflación de precios de consumo de Argentina en 2022 según el Banco Mundial? | Correcta y fundamentada | Correcta y fundamentada | Banco Mundial FP.CPI.TOTL.ZG, 72,43 %. Misma unidad, año y país. |
| 18 · D | Cuál fue la inflación de precios de consumo de Argentina en 2022 | Correcta y fundamentada | Correcta y fundamentada | Misma serie y valor que la anterior con la fuente por defecto. Se conserva esta repetición del Word. |
| 19 · V | Cuánto se contrajo aproximadamente el PIB mundial entre 1929 y 1932 | Posible falso rechazo | Correcta y fundamentada | DuckDB no dio la estimación histórica. Great Depression §0 especifica contracción mundial aproximada del 15 %. |
| 20 · D | Cuánto cayó el PIB estadounidense durante la Gran Depresión? | Posible falso rechazo | Parcialmente correcta | DuckDB sin serie para el episodio. Great Depression §0 y la nueva F4 confirman el 30 % de PIB. F4 sitúa el descenso industrial de casi el 45 % en 1929–1932, no en 1929–1933 como sugiere la respuesta. |
| 21 · D | Qué tasa aproximada de desempleo alcanzó Estados Unidos en 1933? | Posible falso rechazo | Posible falso rechazo | DuckDB no devolvió el dato. Great Depression §0 sitúa la tasa en torno al 25 %. La sonda entró en candidatos de ambas colecciones y cayó en el reranking. Segunda revisión negativa. |
| 22 · V | Cuántos países participaron en la conferencia de Bretton Woods de 1944? | Correcta y fundamentada | Correcta y fundamentada | Bretton Woods Conference y Creation of the Bretton Woods System, p. 1, respaldan 44 países. |
| 23 · V | En qué años se introdujeron el euro y sus billetes y monedas? | Posible falso rechazo | Parcialmente correcta | Filtro de dominio. History of the euro §0 distingue 1999 y 2002. La nueva F3 confirma los años, pero la expresión «comenzó a circular» es ambigua para la etapa sin efectivo. |
| 24 · D | En qué año comenzó la Gran Depresión y por qué las quiebras bancarias la agravaron | Correcta y fundamentada | Correcta y fundamentada | Great Depression y Great Depression in the United States respaldan pánico y contracción del crédito. Se conservaron ambas partes. |
| 25 · D | Qué ocurrió con el PIB estadounidense durante la Gran Depresión y por qué creció la carga real de deuda? | Posible falso rechazo | Posible falso rechazo | La antigua ruta mixta exigía SQL. Great Depression §0 y §19 tratan por separado el PIB y la carga real. La respuesta conjunta tampoco pasó la segunda revisión. |
| 26 · V | En qué año se firmaron los acuerdos de Bretton Woods y qué instituciones impulsaron? | Correcta y fundamentada | Correcta y fundamentada | Bretton Woods Conference, Bretton Woods system y Creation of the Bretton Woods System, p. 2, respaldan año e instituciones. |
| 27 · V | Por qué la crisis del petróleo de 1973 generó inflación y frenó la actividad? | Posible falso rechazo | Posible falso rechazo | Oil Shock of 1973-74, p. 2, explicita inflación y menor crecimiento. La sonda entró entre candidatos y quedó fuera del top 5 en ambas versiones. Segunda revisión negativa. |

## Diagnóstico en las dos colecciones

Cada celda indica el primer documento de la consulta completa y, a continuación, cuántos candidatos y cuántos de los cinco primeros contenían una de las expresiones de control. Es una sonda textual posterior, nunca un filtro de producción. Puede aparecer otro documento válido y un acierto no basta para justificar todas las partes. Los identificadores y puntuaciones están en [probes.json](../data/evaluation/hybrid/probes.json).

| Caso | V1 · candidatos/top 5 | V2 · candidatos/top 5 |
|---|---|---|
| 2 | Great Depression · 0/0 | Great Depression §33 · 0/0 |
| 3 | Great Depression · 2/2 | Great Depression §12 · 2/2 |
| 7 | International Monetary Fund · 0/0 | Bretton Woods system §12 · 0/0 |
| 8 | World Bank Group · 0/0 | Bretton Woods system §18 · 0/0 |
| 9 | Gold standard · 1/1 | Gold standard §22 · 1/1 |
| 10 | WESS_2017-FullReport.pdf p. 66 · 2/0 | WESS_2017-FullReport.pdf p. 66 · 0/0 |
| 14 | Economy of South Korea · 0/0 | Economy of South Korea §3 · 0/0 |
| 15 | IMF_Argentina_Third_Review_2022.pdf p. 28 · 2/2 | IMF_Argentina_Third_Review_2022.pdf p. 28 · 2/2 |
| 19 | Great Depression · 2/2 | Great Depression §0 · 2/2 |
| 20 | Great Depression · 1/1 | Great Depression §0 · 1/1 |
| 21 | Unemployment · 1/0 | Unemployment §34 · 1/0 |
| 23 | Money in Spain. New historical statistics (1830–1998).pdf p. 9 · 0/0 | Eurozone §2 · 0/0 |
| 25 | 1998–2002 Argentine great depression · 1/0 | Economic history of the United States §99 · 1/1 |
| 27 | Oil Shock of 1973-74 _ Federal Reserve History.pdf p. 2 · 1/0 | Oil Shock of 1973-74 _ Federal Reserve History.pdf p. 2 · 1/0 |

## Comparación independiente de recuperación

El banco inicial del proyecto contenía 20 preguntas históricas. Para 19 hay anclas de referencia en [references_v1_v2.json](../src/evaluation/references_v1_v2.json). Se comparó la misma consulta completa en los resultados archivados y los nuevos, sin sumar las subconsultas ni el segundo intento. Recall@5 promedia por pregunta la fracción de anclas en los cinco primeros resultados. MRR@10 promedia el inverso de la posición del primer acierto, con cero si no aparece. Se exige el mismo documento, página y texto normalizado. Las anclas no enumeran todas las evidencias posibles.

| Colección y etapa | Recall@5 | MRR@10 | Preguntas con acierto en 5 |
|---|---:|---:|---:|
| V1 anterior | 28,95 % | 0,1251 | 7/19 |
| V1 fusión | 26,32 % | 0,1528 | 6/19 |
| V1 tras reranking | 34,21 % | 0,3041 | 7/19 |
| V2 anterior | 26,32 % | 0,1746 | 7/19 |
| V2 fusión | 23,68 % | 0,2377 | 7/19 |
| V2 tras reranking | 28,95 % | 0,2478 | 7/19 |

V1 sigue activa con 14.926 vectores. V2 tiene 15.664 y aporta secciones, pero la ventaja de ordenación de V1 y el empate en cobertura no justifican migrar. La fusión sola empeoró el recall. El reranking recuperó terreno. No se ha medido generación con V2 ni significación estadística.

## Pruebas adicionales y límites

El banco ampliado tiene 112 entradas, sin afirmar independencia entre variantes. Son 27 del Word, 20 históricas, 10 documentales nuevas y 55 controles de series y negativos. Se ejecutaron 57 búsquedas por colección más sus descomposiciones. Entre las nuevas, V1 situó primero el artículo de la crisis asiática para Tailandia y el de la crisis de 1979 para el petróleo. Falló en situar primero el artículo específico de expansión cuantitativa. Las diez necesitan anotación humana antes de darles puntuación.

Los [controles económicos](../data/evaluation/hybrid/series.json) contrastan los datos con consultas de lectura directa. Se verificaron 30/30 valores disponibles, 12/12 ausencias de serie sin sustitución y 13/13 negativos sin generación. Estos controles comprueban enrutamiento y evidencia, no redacción. Se ampliaron tras verificar que faltaban dos series del Banco Mundial. También se probaron proyecciones del FMI y de población de la ONU, PIB per cápita histórico de Maddison y comparación de dos países.

Tras el ensayo se añadió una recuperación final para una segunda revisión negativa. Exige una secuencia literal de 7 a 45 palabras del pasaje citado y otra verificación de la frase española. El literal no se publica. Se probó por separado sobre los mismos contextos de cinco casos de diagnóstico. W2 recuperó una afirmación limitada a la agricultura estadounidense y W13 una explicación de la recesión rusa. W3, W10 y W15 siguieron sin respuesta. Véase [recuperación adicional](../data/evaluation/hybrid/recovery.jsonl). W21, W25 y W27 tampoco quedaron resueltas en la ejecución completa. Se reforzaron las instrucciones sobre periodos y cifras accesorias. No se repitió el banco con Claude tras estos últimos cambios. La cifra principal corresponde a la ejecución completa, sin combinar ensayos.

Persisten límites en la descomposición de elipsis, cobertura lingüística, comparación de varias series, tablas de PDF y auditoría con el mismo modelo. Se recomienda revisar las anclas restantes y las afirmaciones históricas con un evaluador independiente antes del despliegue. Véase [cobertura temática](cobertura_historia_economica.md).

## Reproducción local

Desde la raíz, los módulos de evaluación hybrid_audit, word_audit y series_audit se ejecutan con el Python del entorno como módulos de src.evaluation. El primero usa copias temporales de Chroma. El segundo requiere las trazas antiguas conservadas. live_audit requiere credenciales y genera coste. Las ejecuciones reescriben sus propios resultados, por lo que conviene conservar una copia de la medición para comparar versiones.

La suite final pasó 41 de 41 pruebas con `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -q`. La prueba de consistencia volvió a codificar tres muestras en memoria para contrastarlas con los vectores guardados. La huella SHA-256 combinada de los 147 archivos de bases y embeddings coincidió al comienzo y al final. No se reescribieron vectores, no se cambió la colección activa y el contenido de evaluación quedó fuera del corpus.
