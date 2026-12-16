# Ampliación de Wikipedia para Economic History AI

## Alcance y fuentes temáticas

La lista de títulos se contrastó con `data/metadata/wikipedia_index.json`: había 100 artículos indexados. En `data/raw/wikipedia` ya había 101 TXT; el extractor detectó un grupo de copias normalizadas del artículo **Great Depression** con el mismo `page_id` (19283335), explicado en el registro previo como copia/ruta adicional, no como nuevo artículo. No se eliminó ningún original. Los tres PDF de síntesis se usaron solo para orientar la cobertura temática: los extractos destacaban Versalles, reconstrucción tras la Segunda Guerra Mundial, Guerra Fría, geopolítica, energía y tecnología. No se indexaron ni se usaron como evidencia.

La API oficial de Wikipedia en inglés añadió 50 páginas con 50 `page_id` distintos y nuevas revisiones. Se excluyeron los títulos ya cubiertos por redirección/canonicalización y los títulos inexistentes descritos más abajo. El extractor produjo 151 JSON en total: 100 fichas previas + 50 fichas nuevas + la copia TXT preexistente. Al agrupar el artículo duplicado, el corpus contiene 150 artículos únicos.

## Descarga y validación de procedencia

- Descarga: `src/ingestion/download_wikipedia_expansion.py`, API MediaWiki oficial (`en.wikipedia.org/w/api.php`), idioma `en`.
- Se conservaron extracto completo, título resuelto, título solicitado, URL canónica, URL permanente `oldid`, `page_id`, `revision_id`, marca temporal de revisión, idioma, licencia y fecha de descarga.
- Los encabezados se solicitaron en formato wiki, permitiendo conservar niveles e identificar jerarquía en los JSON. No se asignaron páginas físicas: `page: null` en cada documento y sección.
- Validación de cada adición: 50 TXT y 50 JSON, reconstrucción JSON→TXT byte/textualmente exacta, 50 IDs de página únicos, 50 revisiones, 1.511 secciones, 2.097.075 caracteres; cero errores de integridad/metadatos.
- Extracción completa: 151 TXT encontrados; 151 JSON escritos y verificados; 0 vacíos; 0 errores. Duplicados exactos: 0 grupos; texto normalizado/page ID: 1 grupo de la copia antigua de Great Depression.
- Límite heredado: en 99 TXT antiguos el texto plano no conserva delimitadores de encabezado con niveles verificables; no se inventó jerarquía para ellos. Los 50 artículos nuevos sí se descargaron con encabezados en formato wiki y sus secciones/niveles se validaron.

## Artículos nuevos descargados

El enlace del título abre el artículo actual y el enlace de revisión fija la captura que se descargó.

| # | Título canónico | Tema | page_id | Revisión | URL | Revisión descargada |
|---:|---|---|---:|---:|---|---|
| 1 | [Treaty of Versailles](https://en.wikipedia.org/wiki/Treaty_of_Versailles) | wars_and_reconstruction | 30030 | 1390441685 | [artículo](https://en.wikipedia.org/wiki/Treaty_of_Versailles) | [oldid=1390441685](https://en.wikipedia.org/w/index.php?oldid=1390441685) |
| 2 | [Dawes Plan](https://en.wikipedia.org/wiki/Dawes_Plan) | wars_and_reconstruction | 524119 | 1386776429 | [artículo](https://en.wikipedia.org/wiki/Dawes_Plan) | [oldid=1386776429](https://en.wikipedia.org/w/index.php?oldid=1386776429) |
| 3 | [Young Plan](https://en.wikipedia.org/wiki/Young_Plan) | wars_and_reconstruction | 524123 | 1391429150 | [artículo](https://en.wikipedia.org/wiki/Young_Plan) | [oldid=1391429150](https://en.wikipedia.org/w/index.php?oldid=1391429150) |
| 4 | [Locarno Treaties](https://en.wikipedia.org/wiki/Locarno_Treaties) | wars_and_reconstruction | 266937 | 1384870149 | [artículo](https://en.wikipedia.org/wiki/Locarno_Treaties) | [oldid=1384870149](https://en.wikipedia.org/w/index.php?oldid=1384870149) |
| 5 | [World War II reparations](https://en.wikipedia.org/wiki/World_War_II_reparations) | wars_and_reconstruction | 32928813 | 1390456042 | [artículo](https://en.wikipedia.org/wiki/World_War_II_reparations) | [oldid=1390456042](https://en.wikipedia.org/w/index.php?oldid=1390456042) |
| 6 | [German rearmament](https://en.wikipedia.org/wiki/German_rearmament) | wars_and_reconstruction | 20777175 | 1380023460 | [artículo](https://en.wikipedia.org/wiki/German_rearmament) | [oldid=1380023460](https://en.wikipedia.org/w/index.php?oldid=1380023460) |
| 7 | [Lend-Lease](https://en.wikipedia.org/wiki/Lend-Lease) | wars_and_reconstruction | 55832 | 1388874245 | [artículo](https://en.wikipedia.org/wiki/Lend-Lease) | [oldid=1388874245](https://en.wikipedia.org/w/index.php?oldid=1388874245) |
| 8 | [Home front during World War II](https://en.wikipedia.org/wiki/Home_front_during_World_War_II) | wars_and_reconstruction | 2194173 | 1388786184 | [artículo](https://en.wikipedia.org/wiki/Home_front_during_World_War_II) | [oldid=1388786184](https://en.wikipedia.org/w/index.php?oldid=1388786184) |
| 9 | [Comecon](https://en.wikipedia.org/wiki/Comecon) | wars_and_reconstruction | 384307 | 1390352848 | [artículo](https://en.wikipedia.org/wiki/Comecon) | [oldid=1390352848](https://en.wikipedia.org/w/index.php?oldid=1390352848) |
| 10 | [Eastern Bloc](https://en.wikipedia.org/wiki/Eastern_Bloc) | wars_and_reconstruction | 97477 | 1391738106 | [artículo](https://en.wikipedia.org/wiki/Eastern_Bloc) | [oldid=1391738106](https://en.wikipedia.org/w/index.php?oldid=1391738106) |
| 11 | [Great Leap Forward](https://en.wikipedia.org/wiki/Great_Leap_Forward) | wars_and_reconstruction | 71262 | 1391107928 | [artículo](https://en.wikipedia.org/wiki/Great_Leap_Forward) | [oldid=1391107928](https://en.wikipedia.org/w/index.php?oldid=1391107928) |
| 12 | [European Coal and Steel Community](https://en.wikipedia.org/wiki/European_Coal_and_Steel_Community) | wars_and_reconstruction | 9577 | 1390004913 | [artículo](https://en.wikipedia.org/wiki/European_Coal_and_Steel_Community) | [oldid=1390004913](https://en.wikipedia.org/w/index.php?oldid=1390004913) |
| 13 | [Treaty of Rome](https://en.wikipedia.org/wiki/Treaty_of_Rome) | wars_and_reconstruction | 78006 | 1383098912 | [artículo](https://en.wikipedia.org/wiki/Treaty_of_Rome) | [oldid=1383098912](https://en.wikipedia.org/w/index.php?oldid=1383098912) |
| 14 | [Suez Crisis](https://en.wikipedia.org/wiki/Suez_Crisis) | wars_and_reconstruction | 58568 | 1391511781 | [artículo](https://en.wikipedia.org/wiki/Suez_Crisis) | [oldid=1391511781](https://en.wikipedia.org/w/index.php?oldid=1391511781) |
| 15 | [Yom Kippur War](https://en.wikipedia.org/wiki/Yom_Kippur_War) | wars_and_reconstruction | 34276 | 1391615349 | [artículo](https://en.wikipedia.org/wiki/Yom_Kippur_War) | [oldid=1391615349](https://en.wikipedia.org/w/index.php?oldid=1391615349) |
| 16 | [Iranian Revolution](https://en.wikipedia.org/wiki/Iranian_Revolution) | wars_and_reconstruction | 347268 | 1391846666 | [artículo](https://en.wikipedia.org/wiki/Iranian_Revolution) | [oldid=1391846666](https://en.wikipedia.org/w/index.php?oldid=1391846666) |
| 17 | [OPEC](https://en.wikipedia.org/wiki/OPEC) | energy_and_geopolitics | 166346 | 1388623571 | [artículo](https://en.wikipedia.org/wiki/OPEC) | [oldid=1388623571](https://en.wikipedia.org/w/index.php?oldid=1388623571) |
| 18 | [1980s oil glut](https://en.wikipedia.org/wiki/1980s_oil_glut) | energy_and_geopolitics | 15034446 | 1390308181 | [artículo](https://en.wikipedia.org/wiki/1980s_oil_glut) | [oldid=1390308181](https://en.wikipedia.org/w/index.php?oldid=1390308181) |
| 19 | [2000s energy crisis](https://en.wikipedia.org/wiki/2000s_energy_crisis) | energy_and_geopolitics | 1197343 | 1388583215 | [artículo](https://en.wikipedia.org/wiki/2000s_energy_crisis) | [oldid=1388583215](https://en.wikipedia.org/w/index.php?oldid=1388583215) |
| 20 | [Energy crisis](https://en.wikipedia.org/wiki/Energy_crisis) | energy_and_geopolitics | 261316 | 1384826984 | [artículo](https://en.wikipedia.org/wiki/Energy_crisis) | [oldid=1384826984](https://en.wikipedia.org/w/index.php?oldid=1384826984) |
| 21 | [Energy policy](https://en.wikipedia.org/wiki/Energy_policy) | energy_and_geopolitics | 1417710 | 1391738887 | [artículo](https://en.wikipedia.org/wiki/Energy_policy) | [oldid=1391738887](https://en.wikipedia.org/w/index.php?oldid=1391738887) |
| 22 | [Gulf War](https://en.wikipedia.org/wiki/Gulf_War) | energy_and_geopolitics | 182000 | 1391076443 | [artículo](https://en.wikipedia.org/wiki/Gulf_War) | [oldid=1391076443](https://en.wikipedia.org/w/index.php?oldid=1391076443) |
| 23 | [Economic history of South Africa](https://en.wikipedia.org/wiki/Economic_history_of_South_Africa) | economic_history_by_country | 11186404 | 1390238256 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_South_Africa) | [oldid=1390238256](https://en.wikipedia.org/w/index.php?oldid=1390238256) |
| 24 | [Economic history of Nigeria](https://en.wikipedia.org/wiki/Economic_history_of_Nigeria) | economic_history_by_country | 4305089 | 1371717273 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Nigeria) | [oldid=1371717273](https://en.wikipedia.org/w/index.php?oldid=1371717273) |
| 25 | [Economic history of Australia](https://en.wikipedia.org/wiki/Economic_history_of_Australia) | economic_history_by_country | 2505080 | 1387890390 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Australia) | [oldid=1387890390](https://en.wikipedia.org/w/index.php?oldid=1387890390) |
| 26 | [Economic history of Canada](https://en.wikipedia.org/wiki/Economic_history_of_Canada) | economic_history_by_country | 598743 | 1384075432 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Canada) | [oldid=1384075432](https://en.wikipedia.org/w/index.php?oldid=1384075432) |
| 27 | [Economic history of Greece and the Greek world](https://en.wikipedia.org/wiki/Economic_history_of_Greece_and_the_Greek_world) | economic_history_by_country | 10623551 | 1378506973 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Greece_and_the_Greek_world) | [oldid=1378506973](https://en.wikipedia.org/w/index.php?oldid=1378506973) |
| 28 | [Economy of Poland](https://en.wikipedia.org/wiki/Economy_of_Poland) | economic_history_by_country | 23019 | 1390965447 | [artículo](https://en.wikipedia.org/wiki/Economy_of_Poland) | [oldid=1390965447](https://en.wikipedia.org/w/index.php?oldid=1390965447) |
| 29 | [Economic history of Turkey](https://en.wikipedia.org/wiki/Economic_history_of_Turkey) | economic_history_by_country | 4337404 | 1381928742 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Turkey) | [oldid=1381928742](https://en.wikipedia.org/w/index.php?oldid=1381928742) |
| 30 | [Economic history of Indonesia](https://en.wikipedia.org/wiki/Economic_history_of_Indonesia) | economic_history_by_country | 36524042 | 1390585386 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Indonesia) | [oldid=1390585386](https://en.wikipedia.org/w/index.php?oldid=1390585386) |
| 31 | [Economy of Singapore](https://en.wikipedia.org/wiki/Economy_of_Singapore) | economic_history_by_country | 57011 | 1391526134 | [artículo](https://en.wikipedia.org/wiki/Economy_of_Singapore) | [oldid=1391526134](https://en.wikipedia.org/w/index.php?oldid=1391526134) |
| 32 | [Economic history of Taiwan](https://en.wikipedia.org/wiki/Economic_history_of_Taiwan) | economic_history_by_country | 16669903 | 1356411629 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Taiwan) | [oldid=1356411629](https://en.wikipedia.org/w/index.php?oldid=1356411629) |
| 33 | [Economic history of Vietnam](https://en.wikipedia.org/wiki/Economic_history_of_Vietnam) | economic_history_by_country | 16579214 | 1385443620 | [artículo](https://en.wikipedia.org/wiki/Economic_history_of_Vietnam) | [oldid=1385443620](https://en.wikipedia.org/w/index.php?oldid=1385443620) |
| 34 | [Economy of Israel](https://en.wikipedia.org/wiki/Economy_of_Israel) | economic_history_by_country | 14690 | 1391877780 | [artículo](https://en.wikipedia.org/wiki/Economy_of_Israel) | [oldid=1391877780](https://en.wikipedia.org/w/index.php?oldid=1391877780) |
| 35 | [Fordism](https://en.wikipedia.org/wiki/Fordism) | global_trade_and_development | 387109 | 1388435454 | [artículo](https://en.wikipedia.org/wiki/Fordism) | [oldid=1388435454](https://en.wikipedia.org/w/index.php?oldid=1388435454) |
| 36 | [Post-Fordism](https://en.wikipedia.org/wiki/Post-Fordism) | global_trade_and_development | 440125 | 1375285174 | [artículo](https://en.wikipedia.org/wiki/Post-Fordism) | [oldid=1375285174](https://en.wikipedia.org/w/index.php?oldid=1375285174) |
| 37 | [Financialization](https://en.wikipedia.org/wiki/Financialization) | global_trade_and_development | 14232594 | 1391482513 | [artículo](https://en.wikipedia.org/wiki/Financialization) | [oldid=1391482513](https://en.wikipedia.org/w/index.php?oldid=1391482513) |
| 38 | [Neoliberalism](https://en.wikipedia.org/wiki/Neoliberalism) | global_trade_and_development | 93088 | 1391721475 | [artículo](https://en.wikipedia.org/wiki/Neoliberalism) | [oldid=1391721475](https://en.wikipedia.org/w/index.php?oldid=1391721475) |
| 39 | [Great Moderation](https://en.wikipedia.org/wiki/Great_Moderation) | global_trade_and_development | 15377553 | 1382056438 | [artículo](https://en.wikipedia.org/wiki/Great_Moderation) | [oldid=1382056438](https://en.wikipedia.org/w/index.php?oldid=1382056438) |
| 40 | [Black Monday (1987)](https://en.wikipedia.org/wiki/Black_Monday_(1987)) | global_trade_and_development | 314544 | 1380906864 | [artículo](https://en.wikipedia.org/wiki/Black_Monday_(1987)) | [oldid=1380906864](https://en.wikipedia.org/w/index.php?oldid=1380906864) |
| 41 | [Automation](https://en.wikipedia.org/wiki/Automation) | global_trade_and_development | 173354 | 1391263538 | [artículo](https://en.wikipedia.org/wiki/Automation) | [oldid=1391263538](https://en.wikipedia.org/w/index.php?oldid=1391263538) |
| 42 | [Information technology](https://en.wikipedia.org/wiki/Information_technology) | global_trade_and_development | 36674345 | 1390082942 | [artículo](https://en.wikipedia.org/wiki/Information_technology) | [oldid=1390082942](https://en.wikipedia.org/w/index.php?oldid=1390082942) |
| 43 | [History of computing hardware](https://en.wikipedia.org/wiki/History_of_computing_hardware) | global_trade_and_development | 13636 | 1391408048 | [artículo](https://en.wikipedia.org/wiki/History_of_computing_hardware) | [oldid=1391408048](https://en.wikipedia.org/w/index.php?oldid=1391408048) |
| 44 | [Multinational corporation](https://en.wikipedia.org/wiki/Multinational_corporation) | global_trade_and_development | 214491 | 1384572009 | [artículo](https://en.wikipedia.org/wiki/Multinational_corporation) | [oldid=1384572009](https://en.wikipedia.org/w/index.php?oldid=1384572009) |
| 45 | [Aid](https://en.wikipedia.org/wiki/Aid) | global_trade_and_development | 1908551 | 1391581065 | [artículo](https://en.wikipedia.org/wiki/Aid) | [oldid=1391581065](https://en.wikipedia.org/w/index.php?oldid=1391581065) |
| 46 | [Economic development](https://en.wikipedia.org/wiki/Economic_development) | global_trade_and_development | 148131 | 1389953227 | [artículo](https://en.wikipedia.org/wiki/Economic_development) | [oldid=1389953227](https://en.wikipedia.org/w/index.php?oldid=1389953227) |
| 47 | [World-systems theory](https://en.wikipedia.org/wiki/World-systems_theory) | global_trade_and_development | 1582335 | 1389990261 | [artículo](https://en.wikipedia.org/wiki/World-systems_theory) | [oldid=1389990261](https://en.wikipedia.org/w/index.php?oldid=1389990261) |
| 48 | [Terms of trade](https://en.wikipedia.org/wiki/Terms_of_trade) | global_trade_and_development | 380509 | 1382072744 | [artículo](https://en.wikipedia.org/wiki/Terms_of_trade) | [oldid=1382072744](https://en.wikipedia.org/w/index.php?oldid=1382072744) |
| 49 | [Financial crisis](https://en.wikipedia.org/wiki/Financial_crisis) | global_trade_and_development | 2878852 | 1385903320 | [artículo](https://en.wikipedia.org/wiki/Financial_crisis) | [oldid=1385903320](https://en.wikipedia.org/w/index.php?oldid=1385903320) |
| 50 | [European Stability Mechanism](https://en.wikipedia.org/wiki/European_Stability_Mechanism) | institutions_and_europe | 31277859 | 1388838176 | [artículo](https://en.wikipedia.org/wiki/European_Stability_Mechanism) | [oldid=1388838176](https://en.wikipedia.org/w/index.php?oldid=1388838176) |

## Títulos no incorporados

La API resolvió cuatro candidatos a páginas ya incluidas (redirección/canonicalización); cuatro candidatos no existen en la Wikipedia inglesa consultada. No se descargaron ni contaron entre los 50 artículos:

| Candidato | Resultado de API |
|---|---|
| Economic history of World War II | Aftermath of World War II — existing page_id/redirect |
| War economy of the United States | LookupError: missing page — LookupError: missing page |
| Post-war economic boom | Post–World War II economic expansion — existing page_id/redirect |
| Soviet economic reforms | LookupError: missing page — LookupError: missing page |
| 1979 energy crisis | 1979 oil crisis — existing page_id/redirect |
| Oil price shock | LookupError: missing page — LookupError: missing page |
| European debt crisis | Eurozone crisis — existing page_id/redirect |
| 1980s Latin American debt crisis | LookupError: missing page — LookupError: missing page |

## JSON, chunks y embeddings

- JSON existentes + nuevos: **151** procesados; **150 documentos distintos** tras agrupar la copia de Great Depression.
- Chunking full corpus: `data/processed/chunks/wikipedia_chunks_v3.jsonl`, tamaño actual **550 palabras**, solapamiento **90**, sin mezcla de secciones. Reconstrucción validada: **4.549 chunks únicos**, **5 procedencias adicionales**, **4.035 secciones con texto** y **733 secciones conservadas como metadatos**; longitudes de 1–550 palabras; el validador comprobó el overlap y la reconstrucción íntegra del texto.
- Nuevos pasajes únicos para embeddings: **1.384 chunks**. Se omitieron **2 textos exactos** que ya existían en `wikipedia_chunks_v2.jsonl`; no se borró ni alteró ese archivo.
- Embeddings nuevos: **1.788 segmentos**, dimensión **384**, `float32`, normalizados; modelo `intfloat/multilingual-e5-small` en la revisión fijada; solapamiento de segmentación de **60 tokens**; máximo medido **497/512 tokens**. IDs únicos y correspondencia ID/archivo/fila/hash reproducible validada.
- Archivos experimentales: `data/processed/chunks/wikipedia_chunks_v3.jsonl`, `data/processed/chunks/wikipedia_chunks_v3_additions.jsonl`, `data/processed/embeddings_v3/manifest.jsonl`, `summary.json` y siete shards `vectors_*.npy`.

## Colección y evaluación V1 frente a V3

V3 se construyó en una ruta independiente a partir de los **14.926 registros de V1** más **1.788 segmentos nuevos**: colección `economic_history_e5_v3_experimental`, `databases/vector_v3_experimental`, **16.714 registros**. La comparación usa V1 como base para mantener el corpus anterior constante. V1 y V2 conservaron sus recuentos (14.926 y 15.664). La colección activa sigue siendo V1. No se llamó a Claude.

La evaluación ejecutó el recuperador local con embeddings E5, BM25/RRF, reranker y selección del contexto final. Se etiquetaron por anticipado los artículos esperados; el resultado mide recuperación de documentos, no exactitud de respuestas generadas.

| Métrica en 22 preguntas con documento objetivo | V1 | V3 |
|---|---:|---:|
| Recall@5 | 0.273 (27.3%) | 0.773 (77.3%) |
| Recall@10 | 0.273 (27.3%) | 0.773 (77.3%) |
| MRR@10 | 0.273 (27.3%) | 0.649 (64.9%) |
| Cobertura fraccional del objetivo en contexto final de 5 | 0.273 (27.3%) | 0.750 (75.0%) |

En 16 preguntas sobre artículos incorporados, V3 situó el documento objetivo en el top 10 en **11/16 (68,8%)**; V1, **0/16**, como se espera al no contener esas páginas. En seis controles de temas del corpus previo (Gran Depresión, crisis de 1973, Marshall, Bretton Woods, 2008 y FMI), V1 y V3 recuperaron un objetivo en el top 10 en **6/6**. Las 22 preguntas están registradas con resultados, rankings, IDs, documentos y contexto final en `data/evaluation/wikipedia_expansion_v3.json`.

Fallos de recuperación del objetivo nuevo en el top 10 de V3: Tratado de Versalles, `1980s oil glut`, financiarización, Mecanismo Europeo de Estabilidad y economía del frente interno en la Segunda Guerra Mundial. El control de energía general encontró solo uno de sus dos documentos objetivo en el contexto final de cinco fragmentos. Esto indica que la expansión aumenta cobertura, pero la selección híbrida no hace recuperables todos los artículos añadidos.

**Controles negativos:** la consulta meteorológica quedó bloqueada por la puerta de dominio antes de recuperar en V1 y V3. Una pregunta sobre una crisis futura de 2035 ejecutó recuperación, pero no se generó respuesta; sus primeros resultados fueron documentos históricos no coincidentes. Esto es únicamente una comprobación de recuperación. No demuestra el rechazo del flujo generativo, que deliberadamente no se probó con Claude. Los resultados están en `data/evaluation/wikipedia_expansion_v3_negative_controls.json`.

## Pruebas y estado de datos

- Suite estándar: `python -m unittest discover -s tests -v` — **43/43 tests superados** (165,7 s).
- `pytest` no está instalado en `.venv`; se utilizó `unittest`, framework al que pertenecen las pruebas del proyecto.
- V1: 14.926 registros antes y después; V2: 15.664 antes y después. No se modificaron DuckDB, V1, V2, los TXT originales preexistentes ni los chunks originales.
- No se hicieron llamadas generativas a Claude.

## Archivos creados o modificados en esta tarea

**Nuevos scripts:**
- `src/ingestion/download_wikipedia_expansion.py`
- `src/chunking/create_wikipedia_chunks_v3.py`
- `src/chunking/select_wikipedia_v3_additions.py`
- `src/embeddings/generate_wikipedia_embeddings_v3.py`
- `src/embeddings/build_collection_v3_experimental.py`
- `src/evaluation/evaluate_wikipedia_expansion_v3.py`

**Nuevos registros y artefactos:** `data/metadata/wikipedia_expansion_download.json`; 50 TXT nuevos en `data/raw/wikipedia/`; 50 JSON nuevos en `data/processed/wikipedia_json/`; las rutas/chunks/embeddings listados arriba; `data/evaluation/wikipedia_expansion_v3.json`; `data/evaluation/wikipedia_expansion_v3_negative_controls.json`; `databases/vector_v3_experimental/`.

**Modificado:** `data/metadata/wikipedia_index.json`, añadido con 50 fichas de procedencia y revisiones. No se modificaron los scripts V1/V2, el frontend ni el backend.

## Recomendación y límites

La colección experimental demuestra una mejora medida de recuperación para este conjunto de consultas, pero el piloto no evalúa calidad de respuesta ni precisión factual, y cinco temas nuevos no alcanzaron top 10. Mantener V1 activa es lo adecuado hasta ampliar y revisar la evaluación de consultas compuestas y los casos fallidos. Los PDF de síntesis permanecen fuera del corpus documental.
