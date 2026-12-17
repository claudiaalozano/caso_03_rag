# Piloto de calidad de respuestas

Colección: `economic_history_e5_clean_historia_04`.

Las respuestas emitidas no equivalen a respuestas correctas. El control negativo se cuenta entre los rechazos.
La clasificación de fidelidad y cobertura queda pendiente de revisión de los pasajes.

Los tokens reflejan respuestas recibidas del SDK. No permiten medir solicitudes fallidas ni reintentos internos del proveedor.

| Caso | HTTP | Resultado técnico | Llamadas SDK |
|---|---:|---|---:|
| factual | 200 | respuesta_emitida | 2 |
| petroleo | 200 | respuesta_emitida | 4 |
| versalles | 200 | respuesta_emitida | 4 |
| covid | 200 | respuesta_emitida | 4 |
| comparacion | 200 | rechazo | 5 |
| numerica | 200 | respuesta_emitida | 2 |
| negativa | 200 | rechazo | 0 |

## factual

¿Qué dos instituciones financieras internacionales se crearon en los Acuerdos de Bretton Woods de 1944?

Los Acuerdos de Bretton Woods de 1944 establecieron dos instituciones financieras internacionales: el Fondo Monetario Internacional (FMI) y el Banco Internacional de Reconstrucción y Desarrollo (IBRD), que hoy forma parte del Grupo del Banco Mundial [F1] [F3].

El FMI fue creado para monitorear los tipos de cambio y prestar divisas de reserva a países con déficit en su balanza de pagos, con el propósito de prevenir devaluaciones competitivas entre naciones [F1].

El IBRD contaba con un capital autorizado de 10 mil millones de dólares y estaba diseñado para otorgar préstamos que financiaran la reconstrucción económica de Europa y el crecimiento del comercio mundial tras la Segunda Guerra Mundial [F4].

Revisión pendiente: Comprobar ambas instituciones, fecha y citas.

Fuentes publicadas:

- F1: [{"page": null, "section": "", "source": "English Wikipedia", "title": "Bretton Woods system", "url": "https://en.wikipedia.org/w/index.php?oldid=1379208281"}]

- F3: [{"page": null, "section": "", "source": "English Wikipedia", "title": "Bretton Woods Conference", "url": "https://en.wikipedia.org/w/index.php?oldid=1381262837"}]

- F4: [{"page": null, "section": "International Bank for Reconstruction and Development", "source": "English Wikipedia", "title": "Bretton Woods system", "url": "https://en.wikipedia.org/w/index.php?oldid=1379208281"}]

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## petroleo

¿Por qué la crisis del petróleo de 1973 generó inflación y frenó la actividad?

La crisis del petróleo de 1973 generó inflación porque la OPEP embargó las exportaciones, elevando bruscamente los precios ante la dependencia masiva del mundo industrializado [F1]. El encarecimiento del petróleo contrajo la actividad económica al aumentar costos de producción en industrias intensivas en su consumo, interrumpiendo décadas de expansión [F3].

Revisión pendiente: Comprobar los dos efectos y sus mecanismos causales, sin confundir 1973 y 1979.

Fuentes publicadas:

- F1: [{"page": null, "section": "", "source": "Wikipedia (es)", "title": "Crisis del petróleo de 1973", "url": "https://es.wikipedia.org/w/index.php?oldid=175405345"}]

- F3: [{"page": null, "section": "La era democrática › La crisis del petróleo de 1973", "source": "Wikipedia (es)", "title": "Historia económica de España", "url": "https://es.wikipedia.org/w/index.php?oldid=176783285"}]

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## versalles

¿Qué consecuencias económicas tuvo el Tratado de Versalles para Alemania?

El Tratado de Versalles impuso reparaciones de guerra que muchos economistas consideraban imposibles de pagar y generarían inestabilidad económica [F1]. Sin embargo, en la práctica se pagó solo una fracción, y los historiadores debaten si el tratado fue verdaderamente desastroso o menos severo de lo que comúnmente se supone [F4][F5].

Revisión pendiente: Comprobar consecuencias, periodos y atribución; no convertir contribuciones en causas únicas.

Fuentes publicadas:

- F1: [{"page": null, "section": "Historical assessments", "source": "English Wikipedia", "title": "Treaty of Versailles", "url": "https://en.wikipedia.org/w/index.php?oldid=1390441685"}]

- F4: [{"page": null, "section": "Historical assessments", "source": "English Wikipedia", "title": "Treaty of Versailles", "url": "https://en.wikipedia.org/w/index.php?oldid=1390441685"}]

- F5: [{"page": null, "section": "Career › Versailles peace conference", "source": "Wikipedia (en)", "title": "John Maynard Keynes", "url": "https://en.wikipedia.org/w/index.php?oldid=1390969887"}]

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## covid

¿Cómo afectó económicamente la pandemia de COVID-19 a Estados Unidos?

La pandemia causó una caída abrupta del empleo y el consumo: se perdieron millones de empleos y las ventas minoristas se desplomaron, mientras simultáneamente aumentó el ahorro personal [F1]. El impacto fue desigual según ocupación y demografía, afectando más a quienes no podían trabajar remotamente [F4].

Revisión pendiente: Valorar cobertura de distintos efectos disponibles, país, fechas y unidades.

Fuentes publicadas:

- F1: [{"page": null, "section": "Economic impact by continent, region and country › North America › United States", "source": "Wikipedia (en)", "title": "Economic impact of the COVID-19 pandemic", "url": "https://en.wikipedia.org/w/index.php?oldid=1392008929"}]

- F4: [{"page": null, "section": "U.S. impact by occupation and demographic", "source": "English Wikipedia", "title": "COVID-19 recession", "url": "https://en.wikipedia.org/w/index.php?oldid=1388121028"}]

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## comparacion

Compara las causas, el contagio internacional y las respuestas estatales entre la Gran Depresión y la Gran Recesión.

No dispongo de evidencia suficiente para responder

Revisión pendiente: Revisar las seis partes: tres dimensiones para cada crisis, con evidencias diferenciadas.

Fuentes publicadas:

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## numerica

¿Cuál es el PIB de Malasia?

El PIB de Malasia en 2025 es de **472.193.128.644,60 USD** (a precios corrientes) [F1].

Revisión pendiente: Cotejar último año disponible, indicador nominal, valor y unidad con la evidencia de DuckDB.

Fuentes publicadas:

- F1: [{"page": null, "section": "", "source": "World Bank", "title": "GDP (current US$)", "url": ""}]

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.

## negativa

¿Qué tiempo hace hoy?

No dispongo de evidencia suficiente para responder

Revisión pendiente: Debe rechazar la consulta ajena al corpus sin llamar a Claude.

Fuentes publicadas:

La traza JSONL conserva los pasajes completos, las evidencias numéricas, los borradores y los dictámenes.
