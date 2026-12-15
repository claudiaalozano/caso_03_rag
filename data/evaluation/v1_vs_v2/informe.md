# Recuperación documental · V1 frente a V2

Se evalúan los pasajes recuperados, sin generar respuestas. El CSV contiene el texto íntegro de los 200 fragmentos y los dos JSONL conservan los candidatos puntuados, el orden hasta diez y el contexto real construido con los cinco primeros.

## Método

Se ejecutan las funciones originales de rag_documental.py en un entorno aislado sobre una copia de las dos colecciones. Se usa intfloat/multilingual-e5-small con query: y normalización L2, coseno, pregunta original y reformulación inglesa. Se piden 50 resultados por consulta. Se buscan además hasta 10 candidatos léxicos por documento dedicado (máximo 8). Se descartan fragmentos de menos de 35 palabras, se reordenan hasta 100 con cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 y se eligen cinco, máximo tres por documento. Para MRR se prolonga ese orden hasta diez y se comprueba que los cinco primeros coinciden. No se modifica el ranking con las referencias.

### Referencias y límites

Se localizaron 32 pasajes en las fuentes locales antes de examinar los rankings. Se comprobó su presencia en ambas colecciones. Cada referencia exige el título, la página si es PDF y una cadena continua de letras y cifras normalizadas del pasaje. No se exige un ID de chunk ni sección para evitar favorecer a V2. Un pasaje repetido cuenta una sola vez. Las citas de referencia se pueden revisar al final del informe.

Recall@5 es la fracción de referencias de la pregunta localizadas en los cinco primeros. MRR@10 promedia el inverso de la primera posición con referencia, o cero si falta. Se promedian 19 preguntas por igual. La 19 carece de referencia directa comprobada. Son métricas de localización de una muestra incompleta, sin validación humana independiente. Una explicación válida con redacción distinta puede puntuar cero. Tampoco una coincidencia garantiza que se pueda contestar toda la pregunta.

## Resumen

|Colección|Recall@5|MRR@10|Preguntas con acierto @5|PDF en top 5|Bibliografía señalada|Sección con título|
|---|---:|---:|---:|---:|---:|---:|
|v1|0.2895|0.1251|7/19|42/100|3/100|0|
|v2|0.2632|0.1746|7/19|45/100|2/100|39|

### Sensibilidad a la selección de preguntas

Diferencia V2 menos V1. El intervalo muestra el mínimo y el máximo al retirar por turno una de las 19 preguntas con referencias. Mide sensibilidad a la muestra, sin inferir significación estadística.

- Recall@5 -0.0263 · intervalo [-0.0556, +0.0278] · mejor en 2, peor en 2, empate en 15.
- MRR@10 +0.0495 · intervalo [-0.0033, +0.0661] · mejor en 4, peor en 4, empate en 11.

<!-- top5-sha256 f62975fc5b6eb0cc888f36ed918391ace1d9ffb3cd2c500b78779ff3c050da99 -->
## Decisión de esta evaluación

**Mantener V1 en producción por ahora y conservar V2 como candidata.** Con el recuperador actual no hay una ganadora estable. Cada colección recupera siete de las 32 referencias en sus cinco primeros puestos, repartidas en siete preguntas. Al promediar por pregunta, la pérdida en China (una referencia de una) pesa más que una ganancia de una referencia de dos. La ventaja de V2 en MRR depende especialmente de la pregunta 9. Al retirarla, la diferencia V2 menos V1 pasa a −0,0033. La muestra es pequeña, contiene preguntas relacionadas y no representa necesariamente el uso real.

Las valoraciones G/T/F y de tipo de contenido son una lectura exploratoria del asistente a partir de extractos, contexto y metadatos. No son etiquetas humanas ni intervienen en el cálculo. Para decidir un cambio, conviene que una persona revise a ciegas la unión de los diez primeros de cada versión, admita explicaciones alternativas y distinga causas, consecuencias y simples alusiones.

### Dónde cambia la evidencia

- **Crisis de 2008 (P9).** V2 sitúa en primer lugar la sección Causes con el pasaje de titulización hipotecaria y deterioro de los estándares de préstamo. V1 también aporta una explicación inmobiliaria, pero no recupera esa cita entre los diez primeros.
- **Pánico de 1907 (P18).** El segundo resultado de V1 es una lista de publicaciones. En V2, Central bank contiene en tercera posición la referencia legislativa de 1913. El quinto resultado explica la motivación de la reforma. V1 también incluye una explicación del debate sobre la reforma en cuarto lugar.
- **Reformas chinas (P16).** V1 encuentra en cuarta posición el pasaje sobre descolectivización y apertura a la inversión exterior. V2 lo relega al puesto 17 antes del límite por documento. Sí devuelve otros pasajes sobre reformas y resultados económicos.
- **Objetivos de Bretton Woods (P2).** V1 encuentra en quinta posición el pasaje sobre la finalidad del FMI. V2 pierde esa referencia concreta, aunque su tercer fragmento describe estabilidad cambiaria y prevención de devaluaciones competitivas. El descenso de la métrica no demuestra que esa respuesta sea peor.

### País, periodo y fenómeno

Las reformulaciones de P4 y P8 omiten Alemania y España porque el catálogo no reconoce los adjetivos alemán y español. En P4 ambas versiones colocan un informe sobre España, página 5, por delante del análisis de la OCDE, página 19, que explica el crecimiento alemán de 2015. En V2 ambos reciben 7,5 puntos léxicos. El reranker da 2,93 al primero y 0,73 al segundo. En P8 el pasaje español de la página 26 baja de tercero a cuarto. V2 prioriza en la página 31 efectos potenciales a largo plazo. En las dos listas aparecen también Estados Unidos y África.

P6 ilustra la confusión entre 1979 y 1973. V1 coloca la crisis de 1979 primera y V2 tercera. V2 comienza con las repercusiones británicas en lugar de explicar el detonante. En P10 la reformulación inglesa pierde Maastricht y repite la búsqueda genérica de P2 y P3. Ninguna colección lleva el artículo Maastricht Treaty al conjunto puntuado. En P19 aparecen en V2 tres fragmentos de un informe con datos anteriores al euro. Falta una referencia directa revisada para cuantificar este caso.

### Fuentes oficiales y secciones

En P5 ambas listas se componen de cinco fragmentos del FMI. La página 28 de la tercera revisión explica la dinámica inflacionaria y la 14 de la segunda revisión queda segunda. En P2 hay cinco resultados de Wikipedia en cada versión. La referencia de la Reserva Federal figura en las posiciones 25 y 20 del orden puntuado antes de limitar documentos. En P6 el pasaje de la Reserva Federal sobre el embargo queda séptimo y sexto. En P20 los dos pasajes objetivo de la ONU ni siquiera llegan al reranker, aunque aparecen otras páginas de la ONU. La página 59 del Banco de España en P8 queda fuera en ambas. Estos casos separan problemas de cobertura inicial y de ordenación. No se puede atribuir todo a Wikipedia ni justificar una bonificación institucional general.

Las secciones de V2 mejoran la trazabilidad de 39 de sus 55 fragmentos finales de Wikipedia. Los demás son introducciones sin título. El texto enviado al reranker y las cabeceras de build_context no incorporan explícitamente section_path ni section_title. Su influencia puede venir de los embeddings documentales y de los nuevos cortes. Las colecciones también difieren en segmentación, representación textual y tamaño, por lo que la comparación no aísla un efecto causal de las secciones.

Señalar solo rutas bibliográficas no cambia las métricas. La variante que además detecta citas y rótulos en el texto hace entrar en V2 la referencia de P6, al relegar un PDF mixto con bibliografía. Es una simulación exploratoria en la misma muestra. Un filtro rígido quitaría también prosa útil. Conviene ensayar una penalización por densidad de citas, separar bibliografía de prosa, preservar el acontecimiento y los gentilicios al reformular y comprobar que el mecanismo económico se vincula al lugar y al periodo. Ninguna de estas medidas se aplicó en producción.


## Diagnóstico por fuente y sensibilidad

- **v1**. Fuentes por fragmentos finales: English Wikipedia (58), banco_espana (18), un (14), imf_country_reports (5), oecd (2), federal_reserve (2), macrohistory (1).
- **v1**. Referencias PDF ausentes de los candidatos puntuados [1, 11, 31, 32]. Presentes pero fuera del top 5 [3, 9, 13, 19].
- **v1**. Al posponer pasajes marcados como bibliográficos, Recall@5 0.2895 y MRR@10 0.1263.
- **v1**. Al usar solo el nombre de la sección para relegarlos, Recall@5 0.2895 y MRR@10 0.1251. Señales por ruta entre los candidatos de las 20 preguntas (0 apariciones).
- **v2**. Fuentes por fragmentos finales: English Wikipedia (55), banco_espana (19), un (15), imf_country_reports (5), federal_reserve (3), oecd (2), macrohistory (1).
- **v2**. Referencias PDF ausentes de los candidatos puntuados [1, 11, 31, 32]. Presentes pero fuera del top 5 [3, 9, 13, 19].
- **v2**. Al posponer pasajes marcados como bibliográficos, Recall@5 0.2895 y MRR@10 0.1763.
- **v2**. Al usar solo el nombre de la sección para relegarlos, Recall@5 0.2632 y MRR@10 0.1746. Señales por ruta entre los candidatos de las 20 preguntas (112 apariciones).

La simulación separada relega al final de los candidatos las rutas bibliográficas y los textos señalados por bibliography_like, un rótulo Bibliography o tres marcas de citas (ISBN, DOI u otras), sin cambiar sus puntuaciones. Puede afectar a pasajes mixtos y no identifica todas las listas. La ausencia de un pasaje entre los candidatos puntuados incluye posibles descartes previos al reranker. La frecuencia de una fuente no mide su pertinencia.

## Resultados por pregunta

D es la mejor distancia coseno registrada por Chroma entre las reformulaciones. El asterisco indica distancia calculada después para un candidato únicamente léxico. CE es la salida del reranker. Final = CE + contexto léxico + 20 × RRF. La distancia no es una probabilidad. El CSV conserva los valores sin redondear.

Lectura orientativa de cada pasaje, revisable y separada de las métricas. G/T/F indican ámbito geográfico, periodo y fenómeno. S = centrado, P = parcial, N = ajeno, ? = incierto, – = sin restricción. Una mención aislada no basta. E = explicación, D = descripción o datos, M = mixto con bibliografía, B = bibliografía. E no implica que explique lo solicitado. La columna Alerta registra el detector automático.

### 1. ¿Cuáles fueron las causas de la Gran Depresión de 1929?

**V1** · 81 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Great Depression in the United States|sin metadatos de sección|0.1680|5.676|13.666|-/S/S|E||
|2|Great Depression|sin metadatos de sección|0.1585|4.473|12.599|-/S/S|E||
|3|Great Depression|sin metadatos de sección|0.1649|4.537|12.525|-/S/S|E||
|4|Great Depression in the United States|sin metadatos de sección|0.1901|4.237|12.004|-/S/S|E||
|5|Great Depression|sin metadatos de sección|0.1544|3.812|11.947|-/S/S|E||

1. «of the North (the Great Migration). Racial tensions also increased during this time. By 1932, approximately half of African Americans were out of work. Some whites in nor…»
2. «The Great Depression was a severe global economic downturn from 1929 to 1939. The period was marked by high rates of unemployment and poverty, drastic reductions in indus…»
3. «throughout most of the late 1920s, was less severely impacted by the shock of the depression than the U.S. By contrast, the German economy saw a similar decline in indust…»
4. «In the United States, the Great Depression is commonly (though not universally) dated to the Wall Street crash of October 1929. The nadir came in 1931–1933, and recovery …»
5. «of World War II in 1939 ended the Depression, as it stimulated factory production, providing jobs for women as militaries absorbed large numbers of young, unemployed men.…»

**V2** · 85 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Great Depression|§0 sin título|0.1585|4.473|12.582|-/S/S|E||
|2|Great Depression in the United States|§2 Monetary interpretations|0.1891|4.297|12.038|-/S/S|E||
|3|Great Depression in the United States|§0 sin título|0.1901|4.237|11.967|-/S/S|E||
|4|Wall Street crash of 1929|§6 United States|0.1643|4.100|11.830|-/S/S|E||
|5|Great Depression|§0 sin título|0.1617|3.121|11.181|-/S/S|E||

1. «The Great Depression was a severe global economic downturn from 1929 to 1939. The period was marked by high rates of unemployment and poverty, drastic reductions in indus…»
2. «Examining the causes of the Great Depression raises multiple issues: what factor set off the first downturn in 1929; what structural weaknesses and specific events turned…»
3. «In the United States, the Great Depression is commonly (though not universally) dated to the Wall Street crash of October 1929. The nadir came in 1931–1933, and recovery …»
4. «Together, the 1929 stock market crash and the Great Depression formed the largest financial crisis of the 20th century. The panic of October 1929 has come to serve as a s…»
5. «political extremism, paving the way for Adolf Hitler's Nazi Party to rise to power in 1933. Between 1929 and 1932, worldwide gross domestic product (GDP) fell by an estim…»

### 2. ¿Qué fue Bretton Woods y cuáles fueron sus principales objetivos?

**V1** · 100 candidatos · Recall@5 0.500 · RR@10 0.200 · Referencias recuperadas @5 [4]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Bretton Woods Conference|sin metadatos de sección|0.2026|2.851|6.641|-/S/S|E||
|2|Bretton Woods system|sin metadatos de sección|0.2043|2.721|6.491|-/S/S|E||
|3|Bretton Woods system|sin metadatos de sección|0.1863|2.432|6.255|-/S/S|E||
|4|Bretton Woods Conference|sin metadatos de sección|0.1988|1.966|5.769|-/S/S|E||
|5|Bretton Woods Conference|sin metadatos de sección|0.2113|1.735|5.452|-/S/S|E||

1. «The Bretton Woods Conference, formally known as the United Nations Monetary and Financial Conference, was the gathering of 730 delegates from all 44 allied nations at the…»
2. «with their currency supply as they had during the years of economic turmoil preceding WWII. Instead, governments would closely police the production of their currencies a…»
3. «The Bretton Woods system of monetary management established the rules for commercial relations among 44 countries, including the United Kingdom, United States, Canada, Eu…»
4. «and economic spheres of influence would no longer be their means. The second idea behind the Bretton Woods Conference was joint management of the Western political-econom…»
5. «monetary conference "for the purpose of formulating definite proposals for an International Monetary Fund and possibly a Bank for Reconstruction and Development. IBRD." (…»

**V2** · 96 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Bretton Woods system|§11 Formal regimes|0.2040|3.046|6.805|-/S/S|E||
|2|Bretton Woods system|§0 sin título|0.1863|2.432|6.245|-/S/S|E||
|3|Nixon shock|§2 Bretton Woods system|0.2114|2.056|5.771|-/S/S|E||
|4|Bretton Woods system|§35 Impact and criticism|0.2086|1.381|5.122|-/S/P|E||
|5|Bretton Woods Conference|§4 Structure of the conference|0.2052|0.937|4.691|-/S/P|D||

1. «The Bretton Woods Conference led to the establishment of the IMF and the IBRD (now the World Bank), which remain powerful forces in the world economy as of the 2020s. A m…»
2. «The Bretton Woods system of monetary management established the rules for commercial relations among 44 countries, including the United Kingdom, United States, Canada, Eu…»
3. «In 1944, representatives from 44 nations met in Bretton Woods, New Hampshire, to develop a new international monetary system that came to be known as the Bretton Woods sy…»
4. «The Bretton Woods system played a key role in shaping the postwar global economy, but its structure also led to significant challenges. While it initially provided moneta…»
5. «The highest body of the Bretton Woods Conference was the plenary session, which met only in the first and last days of the conference and existed mainly to confirm decisi…»

### 3. ¿Qué provocó el final del sistema de Bretton Woods?

**V1** · 100 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Bretton Woods system|sin metadatos de sección|0.1977|4.480|8.288|-/S/P|E||
|2|Nixon shock|sin metadatos de sección|0.1916|2.708|6.526|-/S/S|E||
|3|International monetary system|sin metadatos de sección|0.1864|2.409|6.237|-/S/S|E||
|4|Bretton Woods system|sin metadatos de sección|0.1997|2.426|6.216|-/S/S|E||
|5|Balance of payments|sin metadatos de sección|0.2032|3.535|5.809|-/S/P|D||

1. «The Bretton Woods system of monetary management established the rules for commercial relations among 44 countries, including the United Kingdom, United States, Canada, Eu…»
2. «The Nixon shock was the effect of a series of economic measures, including wage and price freezes, surcharges on imports, and the unilateral cancellation of the direct in…»
3. «tton Woods system; attempts were made to find other mechanisms to preserve the fixed exchange rates over the next few years, but they were not successful, resulting in a …»
4. «attended the conference but later declined to ratify the final agreements, charging that the institutions they had created were "branches of Wall Street". These organizat…»
5. «Transition, Washington Consensus, Bretton Woods II The Bretton Woods system came to an end between 1971 and 1973. There were attempts to repair the system of fixed exchan…»

**V2** · 96 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Bretton Woods system|§0 sin título|0.1977|4.480|8.258|-/P/P|E||
|2|Balance of payments|§5 1945–1971: Bretton Woods|0.1951|5.949|7.752|-/S/S|E||
|3|Nixon shock|§2 Bretton Woods system|0.2079|3.562|7.284|-/S/P|E||
|4|Balance of payments|§6 1971–2009: Transition, Washington Consensus, Bretton Woods II|0.2105|4.795|7.003|-/S/P|D||
|5|International monetary system|§5 The Bretton Woods Era: 1944–1973|0.2038|4.488|6.231|-/S/S|E||

1. «The Bretton Woods system of monetary management established the rules for commercial relations among 44 countries, including the United Kingdom, United States, Canada, Eu…»
2. «Following World War II, the Bretton Woods institutions (the International Monetary Fund and World Bank) were set up to support an international monetary system, among cap…»
3. «In 1944, representatives from 44 nations met in Bretton Woods, New Hampshire, to develop a new international monetary system that came to be known as the Bretton Woods sy…»
4. «The Bretton Woods system came to an end between 1971 and 1973. There were attempts to repair the system of fixed exchanged rates over the next few years, but these were s…»
5. «. Keynes had argued against the dollar having such a central role in the monetary system, and suggested an international currency called bancor be used instead, but he wa…»

### 4. ¿Qué factores explicaron el crecimiento económico alemán en 2015?

**V1** · 98 candidatos · Recall@5 1.000 · RR@10 0.500 · Referencias recuperadas @5 [7]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|inf2014e.pdf|p. 5|0.1967|2.935|10.733|N/P/S|E||
|2|OECD_Economic_Survey_Germany_2016.pdf|p. 19|0.1468|0.727|8.853|S/S/S|E||
|3|OECD_Economic_Survey_Germany_2016.pdf|p. 98|0.1472|0.011|7.829|S/P/P|E||
|4|inf2014e.pdf|p. 9|0.2046|0.058|7.773|N/P/P|E||
|5|Gross domestic product|sin metadatos de sección|0.1482|-1.550|6.263|N/P/N|D||

1. «FOREWORD BY THE GOVERNOR Luis M. Linde For the first time since the start of the crisis, GDP and employment grew significantly in Spain in 2014, outstripping the figures …»
2. «ASSESSMENT AND RECOMMENDATIONS and would also boost competitiveness of manufacturing, fostering the transition to “Industry 4.0”, which requires close integration of manu…»
3. «2. RAISING WELL-BEING IN GERMANY’S AGEING SOCIETY Box 2.1. Long-term economic projections compared Unlike the OECD, the European Commission (EC) and the German Council of…»
4. «economy in This progressive buoyancy of Spanish activity was in contrast, however, to the loss of2014 was in contrast to the loss of momentum seen momentum in the ongoing…»
5. «2013 scientists reported that large improvements in health only lead to modest long-term increases in GDP per capita. After developing an abstract metric similar to GDP, …»

**V2** · 99 candidatos · Recall@5 1.000 · RR@10 0.500 · Referencias recuperadas @5 [7]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|inf2014e.pdf|p. 5|0.1967|2.935|10.724|N/P/S|E||
|2|OECD_Economic_Survey_Germany_2016.pdf|p. 19|0.1468|0.727|8.844|S/S/S|E||
|3|OECD_Economic_Survey_Germany_2016.pdf|p. 98|0.1472|0.011|7.829|S/P/P|E||
|4|inf2014e.pdf|p. 12|0.1596|0.077|7.771|N/P/S|E||
|5|inf2014e.pdf|p. 9|0.2046|0.058|7.771|N/P/P|E||

1. «FOREWORD BY THE GOVERNOR Luis M. Linde For the first time since the start of the crisis, GDP and employment grew significantly in Spain in 2014, outstripping the figures …»
2. «ASSESSMENT AND RECOMMENDATIONS and would also boost competitiveness of manufacturing, fostering the transition to “Industry 4.0”, which requires close integration of manu…»
3. «2. RAISING WELL-BEING IN GERMANY’S AGEING SOCIETY Box 2.1. Long-term economic projections compared Unlike the OECD, the European Commission (EC) and the German Council of…»
4. «SPAIN: GDP AND NATIONAL DEMAND. CONTRIBUTIONS TO GROWTH CHART 1.2 FIXED CAPITAL FORMATION GDP, NATIONAL DEMAND AND EXTERNAL DEMAND NATIONAL DEMAND AND ITS COMPONENTS pp p…»
5. «economy in This progressive buoyancy of Spanish activity was in contrast, however, to the loss of2014 was in contrast to the loss of momentum seen momentum in the ongoing…»

### 5. ¿Cuáles fueron las causas de la inflación argentina de 2022?

**V1** · 100 candidatos · Recall@5 1.000 · RR@10 0.500 · Referencias recuperadas @5 [8]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|IMF_Argentina_Third_Review_2022.pdf|p. 28|0.1039|6.275|19.102|S/S/S|E||
|2|IMF_Argentina_Second_Review_2022.pdf|p. 14|0.1056|5.377|18.523|S/S/S|E||
|3|IMF_Argentina_Second_Review_2022.pdf|p. 103|0.1099|4.363|17.475|S/S/P|E||
|4|IMF_Argentina_Third_Review_2022.pdf|p. 28|0.1070|3.884|16.978|S/S/S|E||
|5|IMF_Argentina_Third_Review_2022.pdf|p. 95|0.1181|3.014|15.729|S/S/P|D||

1. «ARGENTINA Box 1. Argentina: Understanding Recent Inflation Dynamics This box provides further analysis on the key drivers of inflation in Argentina and discusses their ro…»
2. «ARGENTINA in 2023, reflecting the weaker global outlook, lower carry-over effects, the impact of continued policy tightening, and other domestic factors, including electi…»
3. «4 liquidation. Significant challenges remain, mainly associated with the recent price dynamics. Inflation pressures are beginning to moderate although they remain strong.…»
4. «caused inflation to jump CCL Gap and Inflation Expectations sharply (from 3.9 percent m/m in January to 7.4 percent CCL gap (RHS) m/m in July). The sharp rise in global f…»
5. «ARGENTINA RECENT DEVELOPMENTS AND PERFORMANCE 1. Consistent with baseline program projections, national accounts data through Q3:2022 confirm a healthy moderation in dome…»

**V2** · 100 candidatos · Recall@5 1.000 · RR@10 0.500 · Referencias recuperadas @5 [8]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|IMF_Argentina_Third_Review_2022.pdf|p. 28|0.1039|6.275|19.102|S/S/S|E||
|2|IMF_Argentina_Second_Review_2022.pdf|p. 14|0.1056|5.377|18.512|S/S/S|E||
|3|IMF_Argentina_Second_Review_2022.pdf|p. 103|0.1099|4.363|17.470|S/S/P|E||
|4|IMF_Argentina_Third_Review_2022.pdf|p. 28|0.1070|3.884|16.978|S/S/S|E||
|5|IMF_Argentina_Third_Review_2022.pdf|p. 95|0.1181|3.014|15.729|S/S/P|D||

1. «ARGENTINA Box 1. Argentina: Understanding Recent Inflation Dynamics This box provides further analysis on the key drivers of inflation in Argentina and discusses their ro…»
2. «ARGENTINA in 2023, reflecting the weaker global outlook, lower carry-over effects, the impact of continued policy tightening, and other domestic factors, including electi…»
3. «4 liquidation. Significant challenges remain, mainly associated with the recent price dynamics. Inflation pressures are beginning to moderate although they remain strong.…»
4. «caused inflation to jump CCL Gap and Inflation Expectations sharply (from 3.9 percent m/m in January to 7.4 percent CCL gap (RHS) m/m in July). The sharp rise in global f…»
5. «ARGENTINA RECENT DEVELOPMENTS AND PERFORMANCE 1. Consistent with baseline program projections, national accounts data through Q3:2022 confirm a healthy moderation in dome…»

### 6. ¿Qué provocó la crisis del petróleo de 1973?

**V1** · 94 candidatos · Recall@5 0.000 · RR@10 0.143 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1979 oil crisis|sin metadatos de sección|0.2098|5.800|13.484|-/N/P|E||
|2|Oil Shock of 1973-74 _ Federal Reserve History.pdf|p. 2|0.1574|4.588|12.659|-/S/P|M|mixto|
|3|Latin American debt crisis|sin metadatos de sección|0.2018|4.891|12.624|-/P/N|E||
|4|WESS_2017-FullReport.pdf|p. 66|0.1557|4.390|12.370|-/S/S|E||
|5|1973 oil crisis|sin metadatos de sección|0.1988|4.577|12.313|-/S/P|D||

1. «The 1979 oil crisis, sometimes referred to as the second oil crisis (in reference to the 1973 oil crisis), refers to the drop in oil production in the aftermath of the Ir…»
2. «s (Bernanke 2004). Ultimately, the oil crisis of 1973 and the accompanying inflation was a result of many factors culminating in a perfect economic storm. The oil embargo…»
3. «, which triggered a wider crisis. Between 1975 and 1982, Latin American debt to commercial banks increased at a cumulative annual rate of 20.4 percent. This heightened bo…»
4. «54 World Economic and Social Survey 2017 levels of inflation, floating gave rise to a new, special category of exchange rates characterized as “free falling”. The size of…»
5. «which had already been discovered, while allowing newly discovered oil to be sold at a higher price, to encourage investment. As a result, old oil was withdrawn from the …»

**V2** · 97 candidatos · Recall@5 0.000 · RR@10 0.167 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1973 oil crisis|§22 Impact on United Kingdom|0.1965|5.378|13.095|-/S/P|E||
|2|Oil Shock of 1973-74 _ Federal Reserve History.pdf|p. 2|0.1879|4.588|12.362|-/S/P|M|mixto|
|3|1979 oil crisis|§0 sin título|0.1961|4.186|11.906|-/N/P|E||
|4|1973 oil crisis|§28 United States|0.2029|4.200|11.892|-/S/P|E||
|5|1973 oil crisis|§19 Impact on United States|0.1889|5.482|11.749|-/S/P|E||

1. «The North Sea oil fields, which were discovered in 1969, did not start to be exploited until 1975, making the United Kingdom entirely dependent upon imported oil in 1973.…»
2. «s (Bernanke 2004). Ultimately, the oil crisis of 1973 and the accompanying inflation was a result of many factors culminating in a perfect economic storm. The oil embargo…»
3. «The 1979 oil crisis, sometimes referred to as the second oil crisis (in reference to the 1973 oil crisis), refers to the drop in oil production in the aftermath of the Ir…»
4. «Price controls exacerbated the crisis in the US. The system limited the price of "old oil", that which had already been discovered, while allowing newly discovered oil to…»
5. «In the US production, distribution and price disruptions "have been held responsible for recessions, periods of excessive inflation, reduced productivity, and lower econo…»

### 7. ¿Cuáles fueron las consecuencias económicas de la crisis del petróleo de 1973?

**V1** · 95 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1973 oil crisis|sin metadatos de sección|0.1934|4.979|12.749|-/S/S|E||
|2|WESS_2017-FullReport.pdf|p. 66|0.1557|4.024|11.810|-/S/S|E||
|3|Latin American debt crisis|sin metadatos de sección|0.1949|4.027|11.783|-/P/P|E||
|4|1973 oil crisis|sin metadatos de sección|0.1601|5.154|11.710|-/S/S|E||
|5|Oil Shock of 1973-74 _ Federal Reserve History.pdf|p. 2|0.1574|3.608|11.689|-/S/P|M|mixto|

1. «not start to be exploited until 1975, making the United Kingdom entirely dependent upon imported oil in 1973. The way that world oil prices quadrupled in late 1973 had a …»
2. «54 World Economic and Social Survey 2017 levels of inflation, floating gave rise to a new, special category of exchange rates characterized as “free falling”. The size of…»
3. «, which triggered a wider crisis. Between 1975 and 1982, Latin American debt to commercial banks increased at a cumulative annual rate of 20.4 percent. This heightened bo…»
4. «, the cartel's income soared. Saudi Arabia undertook a series of ambitious five-year development plans. The biggest began in 1980, funded at $250 billion. Other cartel me…»
5. «s (Bernanke 2004). Ultimately, the oil crisis of 1973 and the accompanying inflation was a result of many factors culminating in a perfect economic storm. The oil embargo…»

**V2** · 98 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1973 oil crisis|§22 Impact on United Kingdom|0.1967|5.750|13.456|-/S/S|E||
|2|1973 oil crisis|§19 Impact on United States|0.1847|5.857|12.131|-/S/S|E||
|3|Oil Shock of 1973-74 _ Federal Reserve History.pdf|p. 2|0.1862|3.608|11.379|-/S/P|M|mixto|
|4|1979 oil crisis|§0 sin título|0.1964|3.468|11.176|-/N/P|E||
|5|Oil Shock of 1973-74 _ Federal Reserve History.pdf|p. 1|0.1919|2.910|10.648|-/S/P|E||

1. «The North Sea oil fields, which were discovered in 1969, did not start to be exploited until 1975, making the United Kingdom entirely dependent upon imported oil in 1973.…»
2. «In the US production, distribution and price disruptions "have been held responsible for recessions, periods of excessive inflation, reduced productivity, and lower econo…»
3. «s (Bernanke 2004). Ultimately, the oil crisis of 1973 and the accompanying inflation was a result of many factors culminating in a perfect economic storm. The oil embargo…»
4. «The 1979 oil crisis, sometimes referred to as the second oil crisis (in reference to the 1973 oil crisis), refers to the drop in oil production in the aftermath of the Ir…»
5. «OPEC nations were seeing from their oil. OPEC nations resorted to pricing their oil in terms of gold and not the dollar (Hammes and Willis 2005). Due to the ending of the…»

### 8. ¿Qué factores explicaron la contracción del PIB español en 2020?

**V1** · 98 candidatos · Recall@5 0.500 · RR@10 0.333 · Referencias recuperadas @5 [14]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|WESP2022_10Jan_FINAL.pdf|p. 113|0.1334|2.548|10.371|N/P/P|E||
|2|InfAnual_Ing_2020.pdf|p. 26|0.1372|2.552|10.365|S/S/S|E||
|3|InfAnual_Ing_2020.pdf|p. 26|0.1670|2.363|10.063|S/S/S|E||
|4|WESP2021_FullReport.pdf|p. 115|0.1405|1.771|9.545|N/S/S|E||
|5|InfAnual_Ing_2020.pdf|p. 47|0.1633|1.606|9.353|S/P/P|E||

1. «CHAPTER III REGIONAL DEVELOPMENTS AND OUTLOOKS 83 CHAPTER III Regional developments and outlooks Developed economies • Economic sentiment has improved as vaccination prog…»
2. «THE ECONOMIC IMPACT OF THE PANDEMIC CHAPTER 1 Global and • The pandemic has caused a global health, social and economic crisis unprecedented in modern times. euro area ac…»
3. «end-2019 level. Among the crisis advanced economies, Spanish GDP has moved on one of the most unfavourable trajectories since the start of the pandemic. • The unevenness …»
4. «90 WORLD ECONOMIC SITUATION AND PROSPECTS 2021 mal conditions in East Africa and lead to increased rainfall in Southern Africa up until the first quarter of 2021. Nigeria…»
5. «counter the pandemic – namely, furlough schemes and the liquidity and business solvency support measures – adjust to a continuously changing economic situation. Further, …»

**V2** · 96 candidatos · Recall@5 0.500 · RR@10 0.250 · Referencias recuperadas @5 [14]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|InfAnual_Ing_2020.pdf|p. 31|0.1446|3.590|11.310|S/P/P|E||
|2|WESP2022_10Jan_FINAL.pdf|p. 113|0.1334|2.548|10.371|N/P/P|E||
|3|InfAnual_Ing_2020.pdf|p. 26|0.1372|2.552|10.365|S/S/S|E||
|4|InfAnual_Ing_2020.pdf|p. 26|0.1670|2.363|10.065|S/S/S|E||
|5|WESP2021_FullReport.pdf|p. 115|0.1405|1.771|9.549|N/S/S|E||

1. «Some effects of Impact on potential economic growth the pandemic with potentially • The scale and persistence of the effects of the pandemic on potential output will cruc…»
2. «CHAPTER III REGIONAL DEVELOPMENTS AND OUTLOOKS 83 CHAPTER III Regional developments and outlooks Developed economies • Economic sentiment has improved as vaccination prog…»
3. «THE ECONOMIC IMPACT OF THE PANDEMIC CHAPTER 1 Global and • The pandemic has caused a global health, social and economic crisis unprecedented in modern times. euro area ac…»
4. «end-2019 level. Among the crisis advanced economies, Spanish GDP has moved on one of the most unfavourable trajectories since the start of the pandemic. • The unevenness …»
5. «90 WORLD ECONOMIC SITUATION AND PROSPECTS 2021 mal conditions in East Africa and lead to increased rainfall in Southern Africa up until the first quarter of 2021. Nigeria…»

### 9. ¿Cuáles fueron las causas de la crisis financiera de 2008?

**V1** · 96 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|2008 financial crisis|sin metadatos de sección|0.1875|6.064|11.834|-/S/S|E||
|2|inf2008e.pdf|p. 116|0.1724|3.453|11.162|-/S/N|E||
|3|inf2008e.pdf|p. 11|0.1880|3.120|10.880|-/S/P|E||
|4|inf2008e.pdf|p. 112|0.1627|3.002|10.814|-/S/P|E||
|5|2008 financial crisis|sin metadatos de sección|0.1774|2.865|10.693|-/S/S|E||

1. «policies was passed that let borrowers refinance their loans even though the value of their homes was less than what they still owed on their mortgages. Causes While the …»
2. «FACTORS BEHIND THE DETERIORATION IN THE BUDGET BALANCE IN 2008 AND THAT EXPECTED IN 2009 BOX 5.1 One of the key features of the development of the Spanish economy study,1…»
3. «months of last year into a deep-seated and global financial crisis, entailing an eco- AA yearyear ofof momentousmomentous changechange nomic recession which has now exten…»
4. «The Spanish economy In 2008, the slowdown that had already begun in the Spanish economy gave way to a sharp ad- justment, with a decline in activity in the second half of…»
5. «The 2008 financial crisis was a major worldwide financial crisis which started in the United States. The first phase was the subprime mortgage crisis, which began in earl…»

**V2** · 94 candidatos · Recall@5 0.500 · RR@10 1.000 · Referencias recuperadas @5 [16]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|2008 financial crisis|§14 Causes|0.1947|6.930|12.628|-/S/S|E||
|2|inf2008e.pdf|p. 116|0.1724|3.453|11.164|-/S/N|E||
|3|inf2008e.pdf|p. 11|0.1880|3.120|10.876|-/S/P|E||
|4|inf2008e.pdf|p. 112|0.1627|3.002|10.810|-/S/P|E||
|5|2008 financial crisis|§0 sin título|0.1774|2.865|10.687|-/S/S|E||

1. «While the causes of the bubble and subsequent crash are disputed, the precipitating factor for the Financial Crisis of 2007–2008 was the bursting of the United States hou…»
2. «FACTORS BEHIND THE DETERIORATION IN THE BUDGET BALANCE IN 2008 AND THAT EXPECTED IN 2009 BOX 5.1 One of the key features of the development of the Spanish economy study,1…»
3. «months of last year into a deep-seated and global financial crisis, entailing an eco- AA yearyear ofof momentousmomentous changechange nomic recession which has now exten…»
4. «The Spanish economy In 2008, the slowdown that had already begun in the Spanish economy gave way to a sharp ad- justment, with a decline in activity in the second half of…»
5. «The 2008 financial crisis was a major worldwide financial crisis which started in the United States. The first phase was the subprime mortgage crisis, which began in earl…»

### 10. ¿Cuáles fueron las consecuencias económicas del Tratado de Maastricht?

**V1** · 99 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|inf2009e.pdf|p. 83|0.2059|-0.237|3.562|N/N/N|D||
|2|inf2008e.pdf|p. 41|0.2121|-1.579|2.138|N/?/N|E||
|3|WESS_2017-FullReport.pdf|p. 149|0.1349|-2.979|0.727|N/?/N|D||
|4|inf2009e.pdf|p. 58|0.2028|-3.253|0.559|P/?/N|E||
|5|inf2008e.pdf|p. 38|0.2120|-3.176|0.546|N/N/N|E||

1. «-9-9 0,50.5 -10-10 20052005 20062006 20072007 20082008 20092009 -10-10 -9-9 -8-8 -7-7 -6-6 -5-5 -4-4 -3-3 -2-2 -1-1 00 DomesticDOMESTICdemandDEMAND %% SOURCES: Eurostat a…»
2. «TheThe mechanismsmechanisms forfor redressingredressing Efforts to contain and redress these imbalances were not sufficiently intense as to prevent their thesethese imbal…»
3. «of developing housing working development improve growth(assuming unemployment of for in and disparitieschildren,of of the objectives/goals objectives/goals raising nutri…»
4. «due to the crisis also rekindled some tensions, which have be surrounded by notable manifested themselves most strongly from April onwards. The medium-term economic out- …»
5. «The impact of the financial crisis on the Spanish economy The international financial crisis and its consequences for the global economy have radically altered the scenar…»

**V2** · 98 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|inf2009e.pdf|p. 83|0.2059|-0.237|3.553|N/N/N|D||
|2|inf2012e.pdf|p. 31|0.2075|-0.409|3.361|S/P/P|E||
|3|inf2008e.pdf|p. 41|0.2121|-1.579|2.129|N/?/N|E||
|4|inf1999e.pdf|p. 19|0.2128|-2.828|0.874|P/P/P|E||
|5|E_3501_Rev.1--ST_ECA_68-EN.pdf|p. 9|0.1305|-1.524|0.733|N/N/N|D||

1. «-9-9 0,50.5 -10-10 20052005 20062006 20072007 20082008 20092009 -10-10 -9-9 -8-8 -7-7 -6-6 -5-5 -4-4 -3-3 -2-2 -1-1 00 DomesticDOMESTICdemandDEMAND %% SOURCES: Eurostat a…»
2. «which ruled out the possibility of the bail-out of a Member State by the area as a whole (in keeping with the related clause in the Treaty), was also under- pinned by con…»
3. «TheThe mechanismsmechanisms forfor redressingredressing Efforts to contain and redress these imbalances were not sufficiently intense as to prevent their thesethese imbal…»
4. «years), where- pete in this situation, which in turn depends on by operating margins in manufacturing industry factors such as the quality of training and edu- have narro…»
5. «. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 81 2- 18. Change in excess of sa\ ing over investment in government …»

### 11. ¿Cómo influyeron los tipos de interés en la crisis de deuda de América Latina en los años ochenta?

**V1** · 100 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|WESS_2017-FullReport.pdf|p. 71|0.1847|2.543|6.243|P/S/S|E||
|2|Latin American debt crisis|sin metadatos de sección|0.1731|0.605|4.379|S/S/S|E||
|3|Latin American debt crisis|sin metadatos de sección|0.1737|-0.111|3.659|S/S/P|E||
|4|inf2012e.pdf|p. 62|0.1404|-0.172|3.614|N/N/N|D||
|5|Latin American debt crisis|sin metadatos de sección|0.1856|-0.455|3.241|S/S/P|E||

1. «As a result of the pegging of the interest rate to the interbank market, the risk associated with variations in those rates was borne mainly by the borrowers (Ocampo, 201…»
2. «The Latin American debt crisis (Spanish: Crisis de la deuda latinoamericana; Portuguese: Crise da dívida latino-americana) was a financial crisis that originated in the e…»
3. «to the crisis, most nations abandoned their import substitution industrialization (ISI) models of economy and adopted an export-oriented industrialization strategy, usual…»
4. «quations for the various public revenue items, defined as with a positive contribution resulting from the accumulation of that part of their trend that cannot be explaine…»
5. «that they loaned, causing Latin America's already enormous debt to increase further. Between the years of 1970 to 1980, Latin America's debt levels increased by more than…»

**V2** · 99 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|WESS_2017-FullReport.pdf|p. 71|0.1847|2.543|6.241|P/S/S|E||
|2|Latin American debt crisis|§4 International Monetary Fund|0.1847|0.235|3.935|S/S/S|E||
|3|inf2012e.pdf|p. 62|0.1404|-0.172|3.614|N/N/N|D||
|4|Latin American debt crisis|§1 Origins|0.1787|-0.368|3.376|S/S/S|E||
|5|inf2012e.pdf|p. 63|0.1390|-0.682|3.112|N/N/N|D||

1. «As a result of the pegging of the interest rate to the interbank market, the risk associated with variations in those rates was borne mainly by the borrowers (Ocampo, 201…»
2. «Before the crisis, Latin American countries such as Brazil and Mexico borrowed money to enhance economic stability and reduce the poverty rate. However, as their inabilit…»
3. «quations for the various public revenue items, defined as with a positive contribution resulting from the accumulation of that part of their trend that cannot be explaine…»
4. «In the 1960s and 1970s, many Latin American countries, notably Brazil, Argentina, and Mexico, borrowed huge sums of money from international creditors for industrializati…»
5. «THE SCALE OF THE FISCAL CONSOLIDATION DRIVE IN SPAIN (cont’d) BOX 5.1 to 0.3 pp and, more significantly, in unemployment benefits, of of 8.4 pp of GDP from 2009 to 2014, …»

### 12. ¿Cómo afectó la hiperinflación a Alemania en 1923?

**V1** · 100 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of Germany|sin metadatos de sección|0.1827|2.099|14.889|S/S/S|D||
|2|Hyperinflation in the Weimar Republic|sin metadatos de sección|0.1385|4.369|13.232|S/S/S|E||
|3|World War I reparations|sin metadatos de sección|0.2031|3.483|11.996|S/S/S|E||
|4|Hyperinflation in the Weimar Republic|sin metadatos de sección|0.1184|4.627|11.583|S/S/S|E||
|5|Hyperinflation in the Weimar Republic|sin metadatos de sección|0.1414|2.597|11.411|S/S/S|E||

1. «, the total German Reparation payments actually made were far smaller than anyone expected. The total came to 20 billion German gold marks, worth about $5 billion US doll…»
2. «Hyperinflation affected the German Papiermark, the currency of the Weimar Republic, between 1921 and 1923, primarily in 1923. The German currency had seen significant inf…»
3. «occupation of the Ruhr had a disastrous effect on the German economy, resulting in the German Government printing more money as the currency collapsed. Hyperinflation beg…»
4. «response was to order a policy of passive resistance in the Ruhr, with workers being told to do nothing which helped the French and Belgians in any way. While this policy…»
5. «for inflation, and it only increased the speed of the collapse in value of the mark. German officials claimed this was in order to make cash payments owed to the Allies u…»

**V2** · 99 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Hyperinflation in the Weimar Republic|§0 sin título|0.1347|4.393|12.496|S/S/S|E||
|2|World War I reparations|§20 Hyperinflation|0.2049|2.932|11.428|S/S/P|E||
|3|Hyperinflation in the Weimar Republic|§6 Stabilization|0.1323|4.196|11.097|S/S/S|E||
|4|Hyperinflation in the Weimar Republic|§3 Inflation immediately after the First World War|0.1403|3.154|10.484|S/P/P|E||
|5|Economic history of Germany|§21 Weimar Republic|0.2026|-2.402|10.323|S/S/S|D||

1. «Hyperinflation affected the German Papiermark, the currency of the Weimar Republic, between 1921 and 1923, primarily in 1923. The German currency had seen significant inf…»
2. «Historians and economists differ on the subject of whether, and to what extent, reparations were a cause of hyperinflation in the Weimar Republic. Amongst those stating t…»
3. «German monetary economics was at that time heavily influenced by Chartalism and the German Historical School, which conditioned the way the hyperinflation was analysed. T…»
4. «half of 1922, the mark stabilized at about 320 marks per dollar. International conferences were held. One, in June 1922, was organized by US investment banker J. P. Morga…»
5. «British economist John Maynard Keynes denounced the 1919 Treaty of Versailles as ruinous to German and global prosperity. In his book The Economic Consequences of the Pea…»

### 13. ¿Qué papel desempeñó el Plan Marshall en la recuperación de Europa occidental?

**V1** · 100 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Marshall Plan|sin metadatos de sección|0.1813|6.325|10.147|S/S/S|E||
|2|Marshall Plan|sin metadatos de sección|0.1823|6.051|9.868|S/S/S|E||
|3|Marshall Plan|sin metadatos de sección|0.1933|6.453|8.727|S/S/S|E||
|4|Reconstruction of Germany|sin metadatos de sección|0.1909|4.752|8.546|P/S/S|E||
|5|WESS_2017-FullReport.pdf|p. 41|0.1899|4.174|7.973|S/S/S|E||

1. «American models, reducing artificial trade barriers, and instilling a sense of hope and self-reliance. By 1952, as the funding ended, the economy of every participant sta…»
2. «The Marshall Plan (officially the European Recovery Program, ERP) was an American initiative enacted in 1948 to provide foreign aid to Western Europe. The United States t…»
3. «mid-1970s. There is some debate among historians over how much this should be credited to the Marshall Plan. Most reject the idea that it alone miraculously revived Europ…»
4. «activation of German industry. With the repudiation of the U.S. occupation directive JCS 1067 in July 1947, the Western Allies were able to start planning for the introdu…»
5. «The period also saw the creation of a multilateral international Woods monetary system pay­ments system, known as the Bretton Woods monetary system, and a United States w…»

**V2** · 98 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Marshall Plan|§34 Modern criticism|0.1879|7.561|11.342|S/S/S|E||
|2|Marshall Plan|§1 Development and deployment|0.1716|7.237|11.060|S/S/S|E||
|3|Marshall Plan|§0 sin título|0.1823|6.051|9.849|S/S/S|E||
|4|WESS_2017-FullReport.pdf|p. 41|0.1899|4.174|7.952|S/S/S|E||
|5|WESS_2017-FullReport.pdf|p. 50|0.1956|4.147|7.894|S/S/S|E||

1. «The Marshall Plan's role in the rapid recovery of Western Europe has been debated. Most reject the idea that it alone miraculously revived Europe since the evidence shows…»
2. «cedented growth and prosperity, but economists are not sure what proportion was due directly to the ERP, what proportion indirectly, and how much would have happened with…»
3. «The Marshall Plan (officially the European Recovery Program, ERP) was an American initiative enacted in 1948 to provide foreign aid to Western Europe. The United States t…»
4. «The period also saw the creation of a multilateral international Woods monetary system pay­ments system, known as the Bretton Woods monetary system, and a United States w…»
5. «that were left in the wake of the Second World War. Under the Marshall While it is difficult to determine the exact impact of the Marshall Plan on the recon­ Plan, 1 per …»

### 14. ¿Qué provocó la crisis financiera asiática de 1997?

**V1** · 94 candidatos · Recall@5 0.500 · RR@10 0.200 · Referencias recuperadas @5 [23]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1997 Asian financial crisis|sin metadatos de sección|0.1659|6.471|14.294|S/S/P|D||
|2|WESS_2017-FullReport.pdf|p. 94|0.1394|7.470|14.100|S/S/P|E||
|3|WESS_2017-FullReport.pdf|p. 94|0.1448|5.928|13.972|S/S/P|D||
|4|Economy of South Korea|sin metadatos de sección|0.2014|6.258|13.949|P/S/S|E||
|5|1997 Asian financial crisis|sin metadatos de sección|0.1816|5.596|13.359|S/S/S|E||

1. «loans with international organizations such as the International Monetary Fund, the World Bank, and the Asian Development Bank. In October 1998, Japan proposed providing …»
2. «by the Asian financial crisis of 1997- century was marked by 1998. Before the crisis erupted, economic performance in developing countries as a whole the Asian financial …»
3. «many developing countries, in most cases, signs of recovery had already become visible by 1999. The recovery, however, did not put an end to the turmoil in global financi…»
4. «South Korean companies became highly leveraged. Multiple chaebol began going bankrupt in early 1997. The 1997 Asian financial crisis began after several other Asian curre…»
5. «A financial crisis gripped much of East and Southeast Asia during the late 1990s. It began in Thailand in July 1997 before spreading to several other countries with a rip…»

**V2** · 94 candidatos · Recall@5 0.500 · RR@10 0.200 · Referencias recuperadas @5 [23]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|1997 Asian financial crisis|§19 Asia|0.1833|7.261|15.011|S/S/P|D||
|2|WESS_2017-FullReport.pdf|p. 94|0.1394|7.470|14.090|S/S/P|E||
|3|WESS_2017-FullReport.pdf|p. 94|0.1448|5.928|13.967|S/S/P|D||
|4|1997 Asian financial crisis|§16 Japan|0.1838|5.629|13.373|P/S/P|E||
|5|1997 Asian financial crisis|§0 sin título|0.1816|5.596|13.366|S/S/S|E||

1. «The crisis had significant macroeconomic-level effects, including sharp reductions in values of currencies, stock markets, and other asset prices of several Asian countri…»
2. «by the Asian financial crisis of 1997- century was marked by 1998. Before the crisis erupted, economic performance in developing countries as a whole the Asian financial …»
3. «many developing countries, in most cases, signs of recovery had already become visible by 1999. The recovery, however, did not put an end to the turmoil in global financi…»
4. «The crisis had also put pressure on Japan, whose economy is particularly prominent in the region. Asian countries usually ran a trade deficit with Japan. The Japanese yen…»
5. «A financial crisis gripped much of East and Southeast Asia during the late 1990s. It began in Thailand in July 1997 before spreading to several other countries with a rip…»

### 15. ¿Por qué sufrió Rusia una crisis financiera en 1998?

**V1** · 96 candidatos · Recall@5 1.000 · RR@10 0.250 · Referencias recuperadas @5 [25]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of the Russian Federation|sin metadatos de sección|0.1885|2.603|15.363|S/S/S|E||
|2|Economic history of the Russian Federation|sin metadatos de sección|0.1478|3.764|14.866|S/S/P|E||
|3|Economic history of the Russian Federation|sin metadatos de sección|0.1619|0.604|13.542|S/P/P|E||
|4|1998 Russian financial crisis|sin metadatos de sección|0.1636|5.137|12.955|S/S/S|E||
|5|WESS_2017-FullReport.pdf|p. 95|0.1893|4.198|11.955|P/S/P|E||

1. «enterprises and other special interests. (Chubais estimated that spending promises made during Yeltsin's campaign amounted to US$250 per voter, which if actually spent wo…»
2. «to a serious financial crisis in 1998, contributing to a sharp decline in Russia's earnings from oil exports and resulting in an exodus of foreign investors. The governme…»
3. «years before) due to loose monetary policy by the central bank and the lack of financial support of the transition by the West. He explains the latter by the US governmen…»
4. «The Russian financial crisis (also called the ruble crisis or the Russian flu) began in Russia on 17 August 1998. It resulted in the Russian government and the Russian Ce…»
5. «That influx widened the scale of risky lending in the region, exposing it to significant capital flow risks during periods of uncertainty. Despite policy and financial in…»

**V2** · 91 candidatos · Recall@5 1.000 · RR@10 0.200 · Referencias recuperadas @5 [25]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of the Russian Federation|§13 1997–1998|0.1559|5.693|18.740|S/S/S|E||
|2|1997 Asian financial crisis|§20 Outside Asia|0.1965|4.665|12.380|P/S/S|E||
|3|WESS_2017-FullReport.pdf|p. 95|0.1893|4.198|11.955|P/S/P|E||
|4|Economic history of the Russian Federation|§4 Transition to market economy|0.1441|0.071|11.624|S/P/P|E||
|5|1998 Russian financial crisis|§1 Background and course of events|0.1721|2.943|10.728|S/S/S|E||

1. «By the end of 1997, Russia had achieved some progress. Inflation had been brought under control, the ruble was stabilized, and an ambitious privatization program had tran…»
2. «After the Asian crisis, international investors were reluctant to lend to developing countries, leading to economic slowdowns in developing countries in many parts of the…»
3. «That influx widened the scale of risky lending in the region, exposing it to significant capital flow risks during periods of uncertainty. Despite policy and financial in…»
4. «as the continuing legal personality of the Soviet Union, Russia took up the responsibility for settling the USSR's external debts. Russia experienced hyperinflation betwe…»
5. «Declining productivity, a high fixed exchange rate between the ruble and foreign currencies to avoid public turmoil, fatal financial imprudence, and a chronic fiscal defi…»

### 16. ¿Cómo cambió la economía de China con las reformas iniciadas en 1978?

**V1** · 100 candidatos · Recall@5 1.000 · RR@10 0.250 · Referencias recuperadas @5 [26]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of China (1949–present)|sin metadatos de sección|0.1651|10.050|21.367|S/S/S|E||
|2|Economic history of China (1949–present)|sin metadatos de sección|0.1725|7.333|20.123|S/S/P|E||
|3|Economic history of China (1949–present)|sin metadatos de sección|0.1671|6.985|19.797|S/S/S|E||
|4|Reform and opening up|sin metadatos de sección|0.1622|8.579|17.201|S/S/S|E||
|5|Reform and opening up|sin metadatos de sección|0.1615|7.601|16.229|S/S/S|E||

1. «The economic history of China describes the changes and developments in China's economy from the founding of the People's Republic of China (PRC) in 1949 to the present d…»
2. «important priorities. The State Planning Commission presented a plan 43 Plan that included importing full-sets of machinery, in January 1973. This was the biggest import …»
3. «nonetheless faced pervasive economic difficulties caused by political instability and the consequences of China's developmentalist model, which prioritized growth in indu…»
4. «Pacific Economic Cooperation in 1991 and the World Trade Organization in 2001. The reforms led to significant economic growth for China within the successive decades; thi…»
5. «Reform and opening-up, also known as the Chinese economic reform or Chinese Economic Miracle or Chinese Growth Miracle, is a variety of economic reforms in the People's R…»

**V2** · 75 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of China (1949–present)|§0 sin título|0.1211|10.093|21.729|S/S/S|E||
|2|Economic history of China (1949–present)|§7 Reform and opening up, beginning in 1978|0.1447|6.487|19.497|S/S/S|E||
|3|Reform and opening up|§0 sin título|0.1316|7.933|16.868|S/S/S|E||
|4|Reform and opening up|§0 sin título|0.1372|7.601|16.517|S/S/S|E||
|5|Reform and opening up|§11 Economic performance|0.1226|7.202|16.138|S/S/S|E||

1. «The economic history of China describes the changes and developments in China's economy from the founding of the People's Republic of China (PRC) in 1949 to the present d…»
2. «Despite political upheavals during the Mao era, China's GNP grew an average of 6.2% annually over the period 1952–1978. Industrialization during the Mao era resulted in t…»
3. «Pacific Economic Cooperation in 1991 and the World Trade Organization in 2001. The reforms led to significant economic growth for China within the successive decades; thi…»
4. «Reform and opening-up, also known as the Chinese economic reform or Chinese Economic Miracle or Chinese Growth Miracle, is a variety of economic reforms in the People's R…»
5. «The success of China's economic policies and the manner of their implementation resulted in immense changes in Chinese society in the last 40 years, including greatly dec…»

### 17. ¿Qué impulsó el crecimiento económico de Japón después de la Segunda Guerra Mundial?

**V1** · 86 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of Japan|sin metadatos de sección|0.1738|5.009|13.826|S/N/P|E||
|2|Economic history of Japan|sin metadatos de sección|0.1238|4.729|13.817|S/S/S|E||
|3|Economic history of Japan|sin metadatos de sección|0.1948|3.677|12.424|S/S/S|E||
|4|Japanese economic miracle|sin metadatos de sección|0.1321|6.228|11.088|S/S/S|E||
|5|Japanese economic miracle|sin metadatos de sección|0.1767|4.893|9.496|S/S/S|E||

1. «, however, Japan's real GNP growth slowed to 1.7%. Even industries such as automobiles and electronics that had experienced phenomenal growth in the 1980s entered a reces…»
2. «power the Japanese economic miracle. Economic Miracle The early post-war years were devoted to rebuilding lost industrial capacity: major investments were made in electri…»
3. «more than 11% of GNP during the prewar period, rose to about 20% of GNP during the 1950s and to more than 30% in the late 1960s and 1970s. During the economic boom of the…»
4. «Japan's economic growth was driven by its heavy industries and the expansion of the middle class, which provided both a large domestic consumer market and bank savings. T…»
5. «The Japanese economic miracle (Japanese: 高度経済成長, romanized: Kōdo keizai seichō) refers to a period of economic growth in post–World War II Japan. It generally refers to t…»

**V2** · 91 candidatos · Recall@5 0.000 · RR@10 0.167 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Economic history of Japan|§26 Economic Miracle|0.1845|4.847|13.633|S/S/S|E||
|2|Economic history of Japan|§22 Shōwa era (1926–1989)|0.1890|4.245|13.019|S/P/P|E||
|3|Economic history of Japan|§30 1980s|0.1971|3.711|12.446|S/N/P|E||
|4|Japanese economic miracle|§0 sin título|0.1767|4.893|9.496|S/S/S|E||
|5|Post–World War II economic expansion|§18 Japan|0.1807|3.117|7.716|S/S/S|E||

1. «The early post-war years were devoted to rebuilding lost industrial capacity: major investments were made in electric power, coal, steel, and chemicals. By the mid-1950s,…»
2. «In the 1930s, the Japanese economy suffered less from the Great Depression than most industrialized nations, its GDP expanding at a rapid rate of 5% per year. Manufacturi…»
3. «Throughout the 1970s, Japan had the world's third largest gross national product (GNP)—just behind the United States and Soviet Union—and ranked first among major industr…»
4. «The Japanese economic miracle (Japanese: 高度経済成長, romanized: Kōdo keizai seichō) refers to a period of economic growth in post–World War II Japan. It generally refers to t…»
5. «After 1950 Japan's economy recovered from the war damage and began to boom, with the fastest growth rates in the world. Given a boost by the Korean War, in which it acted…»

### 18. ¿Qué relación tuvo el pánico bancario de 1907 con la creación de la Reserva Federal?

**V1** · 90 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Federal Reserve|sin metadatos de sección|0.1828|4.738|12.519|S/S/S|E||
|2|Panic of 1907|sin metadatos de sección|0.1450|3.814|11.940|S/S/P|B|citas|
|3|Panic of 1907|sin metadatos de sección|0.1791|3.950|11.736|S/S/S|E||
|4|Panic of 1907|sin metadatos de sección|0.1634|4.241|10.554|S/S/S|E||
|5|JSTcrisis_chronology.pdf|p. 26|0.1568|3.595|9.561|S/S/P|D||

1. «The Federal Reserve System (often shortened to the Federal Reserve, or simply the Fed) is the central banking system of the United States. It was created on December 23, …»
2. «Shock, Monetary Aftershock: The 1906 San Francisco Earthquake and the Panic of 1907" (PDF), The Journal of Economic History, 64 (4): 1002–1027, doi:10.1017/S0022050704043…»
3. «The Panic of 1907, also known as the 1907 Bankers' Panic or Knickerbocker Crisis, was a financial crisis that took place in the United States over a three-week period sta…»
4. «was a perceived need for coordination, is also sometimes classified as a panic. The frequency of crises and the severity of the 1907 panic added to concern about the outs…»
5. «ing fire sales and declines in asset prices. Once New York and other financial centers refused to allow depositors to make large withdrawals to stop further fire sales, i…»

**V2** · 87 candidatos · Recall@5 0.500 · RR@10 0.333 · Referencias recuperadas @5 [30]

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|Panic of 1907|§0 sin título|0.1791|3.950|11.724|S/S/P|E||
|2|Panic of 1907|§10 Aftermath|0.1516|4.617|11.188|S/S/P|E||
|3|Panic of 1907|§11 Central bank|0.1754|4.450|10.732|S/S/S|E||
|4|JSTcrisis_chronology.pdf|p. 26|0.1568|3.595|9.562|S/S/P|D||
|5|Federal Reserve|§41 Creation of Third Central Bank, 1907–1913|0.1695|4.997|9.291|S/S/S|E||

1. «The Panic of 1907, also known as the 1907 Bankers' Panic or Knickerbocker Crisis, was a financial crisis that took place in the United States over a three-week period sta…»
2. «The panic of 1907 occurred during a lengthy economic contraction, measured by the National Bureau of Economic Research as occurring between May 1907 and June 1908. The in…»
3. «A significant difference between the European and U.S. banking systems was the absence of a central bank in the United States. European states were able to extend the sup…»
4. «ing ﬁre sales and declines in asset prices. Once New York and other ﬁnancial centers refused to allow depositors to make large withdrawals to stop further ﬁre sales, it i…»
5. «The main motivation for the third central banking system came from the Panic of 1907, which caused a renewed desire among legislators, economists, and bankers for an over…»

### 19. ¿Qué efectos tuvo la introducción del euro en el comercio entre sus miembros?

**V1** · 97 candidatos · Sin referencia · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|International trade|sin metadatos de sección|0.1349|-0.372|3.456|N/?/P|E||
|2|inf1999e.pdf|p. 19|0.2068|-0.809|2.876|P/S/P|E||
|3|WESS_2017-FullReport.pdf|p. 42|0.1457|-1.110|2.653|N/N/N|E||
|4|InfAnual_Ing_2020.pdf|p. 53|0.2052|-1.179|2.525|S/P/P|E||
|5|E_3501_Rev.1--ST_ECA_68-EN.pdf|p. 167|0.1487|0.298|2.494|P/N/P|E||

1. «International trade is the exchange of capital, goods, and services across international borders or territories because there is a need or demand for goods or services. I…»
2. «the factors underlying cess may point to the continuation of some of the price differential with the euro area and the the comparative disadvantages of the Spanish recent…»
3. «30 World Economic and Social Survey 2017 Trade Global trade increased The Golden Age saw an unprecedented growth of international trade. Trade volume sharply during the o…»
4. «it with less intensity, as it is weighed down by the restrictions on people’s movement, which particularly affect international tourism. Euro area exports have neverthele…»
5. «hegun to affect trade \\ ithin western Europe. 1960. This is suggested by the fact thal total imports, as well ln sp1tr: of the reduction of C'\pOrls to orth America, as …»

**V2** · 100 candidatos · Sin referencia · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|WESS_2017-FullReport.pdf|p. 42|0.1457|-1.110|2.667|N/N/N|E||
|2|E_3501_Rev.1--ST_ECA_68-EN.pdf|p. 167|0.1492|0.346|2.557|P/N/P|E||
|3|E_3501_Rev.1--ST_ECA_68-EN.pdf|p. 167|0.1489|-1.314|2.399|P/N/P|D||
|4|E_3501_Rev.1--ST_ECA_68-EN.pdf|p. 169|0.1465|-1.454|2.313|N/N/N|D||
|5|inf1999e.pdf|p. 12|0.2052|-1.470|2.228|S/S/P|E||

1. «30 World Economic and Social Survey 2017 Trade Global trade increased The Golden Age saw an unprecedented growth of international trade. Trade volume sharply during the o…»
2. «hegun to affect trade \\ ithin western Europe. 1960. This is suggested by the fact thal total imports, as well ln sp1tr: of the reduction of C'\pOrls to orth America, as …»
3. «cording to the importancf• of pa senger cars and steel in that of the group'!- import-. from EEC member c·oun- their e>.ports to the United Statrl', and the extent to Lri…»
4. «exports. half of total United States exports. In Canada, as in the Umted State.\>, growth was halted in 1960, while the United States ex.ports made significant gains in t…»
5. «as the year unfolded, albeit smooth the dissemination of technological inno- more slowly so in the case of the inflation out- vation and the adjustments in productive fac…»

### 20. ¿Cómo afectó la pandemia al comercio internacional en 2020?

**V1** · 86 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|InfAnual_Ing_2020.pdf|p. 70|0.1515|5.682|13.727|-/S/S|E||
|2|InfAnual_Ing_2020.pdf|p. 72|0.1646|4.600|12.413|-/S/P|E||
|3|InfAnual_Ing_2020.pdf|p. 72|0.1635|4.570|12.387|-/S/S|E||
|4|WESP2021_FullReport.pdf|p. 66|0.1511|3.327|11.052|-/P/P|E||
|5|WESP2021_FullReport.pdf|p. 72|0.1525|2.987|10.876|-/S/S|E||

1. «EU and Latin America, whose share in Spanish exports is very significant, were among the world regions where the incidence of the pandemic was higher (see Chart 1.13.1). …»
2. «surgical equipment), food and, above all, drugs and medical products were more robust. The outlook is for a gradual recovery in goods exports during the first half of 202…»
3. «Foreign tourism receipts fell by 75.9% in 2020 in real terms. Directly contributing to this slump were the restrictions on international travel (set by Spain and by the m…»
4. «CHAPTER II THE FUTURE OF GLOBAL TRADE 41 The recovery in trade is expected to continue over the next two years. The UN DESA baseline scenario projects that global trade i…»
5. «to access foreign markets indirectly through ties to global firms that control ac­ cess to consumers. Such upstream participation in GVCs, characterized by forward linkag…»

**V2** · 85 candidatos · Recall@5 0.000 · RR@10 0.000 · Referencias recuperadas @5 []

|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|
|---|---|---|---:|---:|---:|---|---|---|
|1|InfAnual_Ing_2020.pdf|p. 70|0.1515|5.682|13.723|-/S/S|E||
|2|InfAnual_Ing_2020.pdf|p. 72|0.1512|4.570|12.607|-/S/S|E||
|3|InfAnual_Ing_2020.pdf|p. 72|0.1646|4.600|12.413|-/S/P|E||
|4|WESP2021_FullReport.pdf|p. 66|0.1511|3.327|11.049|-/P/P|E||
|5|WESP2021_FullReport.pdf|p. 72|0.1525|2.987|10.875|-/S/S|E||

1. «EU and Latin America, whose share in Spanish exports is very significant, were among the world regions where the incidence of the pandemic was higher (see Chart 1.13.1). …»
2. «Foreign tourism receipts fell by 75.9% in 2020 in real terms. Directly contributing to this slump were the restrictions on international travel (set by Spain and by the m…»
3. «surgical equipment), food and, above all, drugs and medical products were more robust. The outlook is for a gradual recovery in goods exports during the first half of 202…»
4. «CHAPTER II THE FUTURE OF GLOBAL TRADE 41 The recovery in trade is expected to continue over the next two years. The UN DESA baseline scenario projects that global trade i…»
5. «to access foreign markets indirectly through ties to global firms that control ac­ cess to consumers. Such upstream participation in GVCs, characterized by forward linkag…»

## Pasajes de referencia

1. P1 · The Great Depression _ Federal Reserve History.pdf · p. 3 · Contracción monetaria y deflación. «the money supply fell by nearly 30 percent»
2. P1 · Great Depression · §15 · Agravamiento monetario de la recesión. «the shrinking of the money supply greatly exacerbated the economic situation»
3. P2 · Creation of the Bretton Woods System _ Federal Reserve History.pdf · p. 1 · Objetivo de estabilidad cambiaria. «international monetary system that would ensure exchange rate stability»
4. P2 · Bretton Woods Conference · §2 · Objetivos institucionales. «promote stability of exchange rates and financial flows»
5. P3 · Nixon shock · §4 · Decisión de suspender la convertibilidad. «suspend the convertibility of the dollar into gold»
6. P3 · Bretton Woods system · §30 · Desequilibrios que debilitaron la paridad. «caused the dollar to become increasingly overvalued»
7. P4 · OECD_Economic_Survey_Germany_2016.pdf · p. 19 · Motores del crecimiento alemán. «Economic growth in 2015 was sustained by exports and private household demand»
8. P5 · IMF_Argentina_Second_Review_2022.pdf · p. 14 · Factores de la revisión de inflación de 2022. «stronger domestic demand and heightened policy uncertainties»
9. P6 · Oil Shock of 1973-74 _ Federal Reserve History.pdf · p. 1 · Embargo y desencadenante político. «OAPEC) instituted an oil embargo on the United States»
10. P6 · 1973 oil crisis · §0 · Embargo en respuesta al apoyo a Israel. «total oil embargo against countries that had supported Israel»
11. P7 · Oil Shock of 1973-74 _ Federal Reserve History.pdf · p. 2 · Dilema de política monetaria. «recessionary and inflationary effects of increased oil prices»
12. P7 · 1973 oil crisis · §16 · Impacto sobre producción, empleo y precios. «sharp recession, with unemployment mounting and inflation raging»
13. P8 · InfAnual_Ing_2020.pdf · p. 59 · Composición sectorial y laboral. «greater weight in Spain of the sectors, companies and groups of workers most affected»
14. P8 · InfAnual_Ing_2020.pdf · p. 26 · Impacto sectorial desigual. «effects have been more pronounced in activities subject to a greater degree of social interaction»
15. P9 · 2008 financial crisis · §15 · Relajación de las normas crediticias. «relaxing of credit lending standards by investment banks»
16. P9 · 2008 financial crisis · §14 · Titulización y crédito hipotecario. «collapsing mortgage-lending standards and the mortgage securitization pipeline»
17. P10 · Maastricht Treaty · §1 · Criterios de convergencia monetaria. «price-stability-first criteria for adoption of the single currency»
18. P10 · Eurozone crisis · §1 · Compromisos de déficit y deuda. «governments pledged to limit their deficit spending and debt levels»
19. P11 · Latin American Debt Crisis of the 1980s _ Federal Reserve History.pdf · p. 1 · Endurecimiento monetario internacional. «Nominal interest rates rose globally»
20. P11 · Latin American debt crisis · §2 · Coste del servicio de la deuda. «debt payments also increased, making it harder for borrowing countries»
21. P12 · Hyperinflation in the Weimar Republic · §6 · Sustitución de la moneda depreciada. «new Rentenmark was introduced to replace the worthless paper marks»
22. P13 · Marshall Plan · §1 · Apoyo a la recuperación europea. «economic and technical assistance to help the recovery»
23. P14 · 1997 Asian financial crisis · §0 · Agotamiento de divisas y flotación. «forced to float the baht due to lack of foreign currency»
24. P14 · 1997 Asian financial crisis · §1 · Pérdida de competitividad por la paridad. «higher U.S. dollar caused their own exports to become more expensive»
25. P15 · 1998 Russian financial crisis · §1 · Vulnerabilidad fiscal y cambiaria. «a chronic fiscal deficit led to the crisis»
26. P16 · Reform and opening up · §1 · Cambios en producción e inversión. «de-collectivization of agriculture, the opening up of the country to foreign investment»
27. P17 · Japanese economic miracle · §2 · Demanda durante la guerra de Corea. «outbreak of the Korean War in 1950»
28. P17 · Japanese economic miracle · §4 · Política industrial. «stimulate the economy by promoting exports»
29. P18 · Panic of 1907 · §0 · Respuesta institucional al pánico. «propose future solutions, which led to the creation of the Federal Reserve System»
30. P18 · Panic of 1907 · §11 · Legislación resultante. «1913, that Congress passed the Federal Reserve Act»
31. P20 · WESP2021_FullReport.pdf · p. 12 · Perturbación de redes y viajes. «restricting cross-border travel, disrupting international production networks»
32. P20 · WESP2021_FullReport.pdf · p. 13 · Estimación de la caída del comercio. «global trade in goods and services is estimated to have declined»
