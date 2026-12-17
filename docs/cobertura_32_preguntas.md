# Cobertura de 32 preguntas de historia económica

Se revisaron las dos listas tal como se recibieron. A conserva la numeración 17–23. B empieza en 01. Las preguntas solo forman parte de la evaluación.

## Resultado local

La piloto de 18.105 segmentos entregó al generador al menos un pasaje en 20/32 consultas iniciales y en 31/32 tras los ajustes. El envío a Claude estuvo bloqueado. **Estas cantidades miden presencia de contexto, no respuestas correctas.** Hubo dos rondas de 32 consultas con el cliente de pruebas de Flask y un control posterior de A18, A22, A23, B20, B21 y B25. La columna final usa el control para esas seis y la segunda ronda para las demás. No se repitieron todas tras el último ajuste. Los enlaces muestran los fragmentos. La disponibilidad de cada dato se valoró leyendo pasajes y buscando también en los manifiestos de la piloto. No localizar un dato no demuestra su ausencia absoluta.

- 18 con respaldo para la idea central, 5 con matices sobre la premisa, el indicador o la causalidad, 4 parciales y 5 con un dato esencial sin localizar o pregunta ambigua.
- Las preguntas B05, B14 y B17 iban a la ruta numérica. Se corrigió la detección del tipo de pregunta, se ampliaron traducciones de términos de búsqueda y se añadieron búsquedas breves para temas ausentes de enumeraciones. No se añadieron respuestas al motor.
- A22 perdió la mención explícita a inflación. En A23 llegaron semiconductores e IA, pero faltó nearshoring, que sí aparece en B25. B09 y B18 ilustran cómo el contexto puede corresponder a otro periodo o tema.
- 74 pruebas pasaron. El ensayo de descarga usó datos simulados y una carpeta temporal. Se comprobó la ruta de extracción y fragmentación. La ampliación real, sus embeddings y la colección nueva quedan para ejecución manual. No se modificaron las bases originales.

| ID | Pregunta | Pasajes antes → después | Revisión | Alcance y límites |
|---|---|---|---|---|
| A17 | ¿Por qué el colapso del patrón oro y el proteccionismo agravaron la Gran Depresión de 1929 a nivel internacional? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/A17.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/A17.json) | Con matices | Gold standard recoge las restricciones monetarias, el proteccionismo y el abandono del patrón. Conviene distinguir mantenerlo de abandonarlo. No dar por hecho que el abandono agravó la depresión. |
| A18 | ¿Qué papel desempeñaron los acuerdos de Bretton Woods, el FMI, el Banco Mundial y el Plan Marshall tras la Segunda Guerra Mundial? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/A18.json) → [5](../data/evaluation/historia/piloto_20261217_010328/control/A18.json) | Respaldo | Bretton Woods Conference y Bretton Woods system incluyen las instituciones y la ayuda posterior. El BIRF forma parte del Banco Mundial. El Plan Marshall fue un programa separado. |
| A19 | ¿Qué factores provocaron la estanflación de los años 70 y cómo debilitó este fenómeno al consenso keynesiano tradicional? | [6](../data/evaluation/historia/piloto_20261217_010328/antes/A19.json) → [8](../data/evaluation/historia/piloto_20261217_010328/despues/A19.json) | Parcial | WESS 2017, página 66, aborda los choques y el giro de política. Hay columnas mezcladas en la extracción. Cotejar el PDF antes de atribuir una explicación única. |
| A20 | ¿En qué consistió el giro económico de los años 80 y 90 en torno a la desregulación, las privatizaciones y la apertura comercial? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/A20.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/A20.json) | Respaldo | Neoliberalism, historia económica de EE. UU. y WESS 2017, página 74, contienen desregulación, privatizaciones y apertura. No uniformar países. |
| A21 | ¿Cómo se propagó la crisis financiera de 2008 desde el mercado inmobiliario y las hipotecas subprime de EE. UU. hacia la economía global, y qué medidas tomaron los bancos centrales? | [7](../data/evaluation/historia/piloto_20261217_010328/antes/A21.json) → [7](../data/evaluation/historia/piloto_20261217_010328/despues/A21.json) | Respaldo | 2008 financial crisis y documentos de bancos centrales recogen transmisión, liquidez y medidas monetarias. Limitar la explicación a mecanismos citables. |
| A22 | ¿Cómo afectaron la pandemia del COVID-19, las disrupciones en las cadenas de suministro y la inflación posterior al papel del Estado y a la economía global en el siglo XXI? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/A22.json) → [5](../data/evaluation/historia/piloto_20261217_010328/control/A22.json) | Parcial | La búsqueda final cubre pandemia, cadenas y papel público. La inflación posterior dejó de aparecer explícitamente en el contexto. El artículo 2021–2023 inflation surge está en la piloto. |
| A23 | ¿Qué significa la fragmentación geoeconómica actual y cómo influyen el nearshoring, la política industrial, los semiconductores y la inteligencia artificial? | [7](../data/evaluation/historia/piloto_20261217_010328/antes/A23.json) → [8](../data/evaluation/historia/piloto_20261217_010328/control/A23.json) | Parcial | Hay material sobre IA y semiconductores. La fragmentación regulatoria no demuestra fragmentación geoeconómica. Falta integrar política industrial y nearshoring. Conviene añadir un estudio institucional específico con fecha. |
| B01 | ¿Qué arancel proteccionista de EE. UU. agravó el comercio mundial durante la Gran Depresión? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B01.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B01.json) | Respaldo | Economic history of the United States menciona Smoot–Hawley y las represalias. |
| B02 | ¿Qué dos instituciones financieras internacionales se crearon en los Acuerdos de Bretton Woods de 1944? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B02.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B02.json) | Respaldo | Bretton Woods Conference documenta FMI y BIRF. Mantener la denominación histórica. |
| B03 | ¿En qué año suspendió Estados Unidos la convertibilidad del dólar en oro? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B03.json) → [6](../data/evaluation/historia/piloto_20261217_010328/despues/B03.json) | Respaldo | El pasaje wiki_4394388_s1_c0_s0 menciona la suspensión de 1971. |
| B04 | ¿Qué dos líderes impulsaron el giro neoliberal en el Reino Unido y Estados Unidos durante la década de 1980? | [8](../data/evaluation/historia/piloto_20261217_010328/antes/B04.json) → [7](../data/evaluation/historia/piloto_20261217_010328/despues/B04.json) | Respaldo | Neoliberalism trata Thatcher y Reagan. Distínganse sus mandatos. |
| B05 | ¿Qué banco de inversión quebró en 2008 detonando la fase más aguda de la Gran Recesión? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B05.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B05.json) | Respaldo | 2008 financial crisis vincula la quiebra de Lehman Brothers al agravamiento de la crisis. Antes se pedía una serie. |
| B06 | ¿Qué proceso químico industrial (1909–1913) permitió fabricar fertilizantes nitrogenados a gran escala? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B06.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B06.json) | Respaldo | Second Industrial Revolution trata el proceso Haber y el papel de Bosch en la industria. No usar la coincidencia para afirmar fechas que el pasaje no detalle. |
| B07 | ¿Quién impulsó la Revolución Verde con variedades de trigo y arroz de alto rendimiento? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B07.json) → [1](../data/evaluation/historia/piloto_20261217_010328/despues/B07.json) | Falta | Hay referencias a la Revolución Verde, pero no se identificó a Borlaug en los textos. Distinguir las aportaciones al trigo y al arroz. |
| B08 | ¿Qué invención de 1947 dio origen a la Tercera Revolución Industrial y la informática? | [4](../data/evaluation/historia/piloto_20261217_010328/antes/B08.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B08.json) | Respaldo | Information Age relaciona el transistor con 1947 y el inicio de la era de la información. No inferir causalidad exclusiva. |
| B09 | ¿En qué porcentaje aproximado redujo el contenedor intermodal (1956) los costes del transporte marítimo? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B09.json) → [2](../data/evaluation/historia/piloto_20261217_010328/despues/B09.json) | Falta | Economic globalization y Globalization documentan reducción de costes sin un porcentaje general aislado. Flask seleccionó transporte en pandemia. Se requiere una comparación definida de rutas, costes y años. |
| B10 | ¿Qué año marcó la entrada de China en la Organización Mundial del Comercio (OMC)? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B10.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B10.json) | Respaldo | El pasaje wiki_4407188_s11_c0_s0 indica diciembre de 2001. |
| B11 | ¿Qué economista propuso usar el gasto público para estimular la demanda agregada tras la crisis de 1929? | [1](../data/evaluation/historia/piloto_20261217_010328/antes/B11.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B11.json) | Respaldo | Economic history of the United States menciona las recomendaciones de Keynes y el gasto. Distinguir propuesta y aplicación. |
| B12 | ¿Qué plan económico financió la reconstrucción de Europa Occidental tras la Segunda Guerra Mundial? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B12.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B12.json) | Respaldo | La documentación de la posguerra identifica el European Recovery Program y el Plan Marshall. |
| B13 | ¿Qué organización petrolera protagonizó los embargos de 1973 y 1979? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B13.json) → [6](../data/evaluation/historia/piloto_20261217_010328/despues/B13.json) | Con matices | 1973 oil crisis atribuye el embargo de 1973 a la OAPEC y relaciona el choque posterior con la Revolución iraní. No llamar a ambos un mismo embargo. |
| B14 | ¿Qué fenómeno económico combina estancamiento productivo con alta inflación y marcó la década de 1970? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B14.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B14.json) | Respaldo | 1973–1975 recession y la historia económica estadounidense describen la estanflación. Antes se pedía una serie. |
| B15 | ¿Qué año cayó la Unión Soviética, consolidando la apertura comercial y la globalización de los años 90? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B15.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B15.json) | Con matices | Dissolution of the Soviet Union confirma 1991. Globalization aporta contexto. El año por sí solo no demuestra el nexo causal. |
| B16 | ¿Qué tipo de hipotecas estadounidenses detonaron la burbuja inmobiliaria y la crisis de 2008? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B16.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B16.json) | Respaldo | La documentación inmobiliaria y financiera incluye las hipotecas subprime. |
| B17 | ¿Cómo se llamó la política de compra masiva de deuda aplicada por los bancos centrales tras la Gran Recesión de 2008? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B17.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B17.json) | Respaldo | La explicación de compras de activos y quantitative easing está en el contexto. Antes se pedía una serie. |
| B18 | ¿Qué descubrimiento médico de 1928 abrió la era de los antibióticos y mejoró la esperanza de vida y la productividad? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B18.json) → [2](../data/evaluation/historia/piloto_20261217_010328/despues/B18.json) | Falta | No se encontró penicillin en los segmentos. El año 1928 recupera también planificación soviética. Hacen falta fuentes de historia de la medicina y sobre productividad para la cadena causal. |
| B19 | ¿En qué laboratorios se inventó el transistor en 1947? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B19.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B19.json) | Respaldo | Information Age vincula el transistor de 1947 a Bell Labs. |
| B20 | ¿Qué principio describe el crecimiento exponencial del poder de cómputo en los circuitos integrados? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B20.json) → [5](../data/evaluation/historia/piloto_20261217_010328/control/B20.json) | Con matices | La industria de semiconductores menciona la ley de Moore. Distinguir densidad o número de transistores de potencia de cálculo. |
| B21 | ¿Qué innovación de ingeniería técnica permitió el comercio financiero instantáneo en tiempo real a finales del siglo XX? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B21.json) → [0](../data/evaluation/historia/piloto_20261217_010328/control/B21.json) | Falta | No se seleccionaron fragmentos. La pregunta podría aludir a transmisión, mensajería bancaria o negociación electrónica. Concretar qué servicio y periodo se quieren explicar. |
| B22 | ¿Quién impulsó en 1956 la estandarización de los contenedores intermodales de carga? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B22.json) → [2](../data/evaluation/historia/piloto_20261217_010328/despues/B22.json) | Falta | Globalization menciona 1956. Las menciones a McLean localizadas eran bibliográficas y no justifican la autoría. Distinguir impulso comercial y normalización técnica. |
| B23 | ¿Qué dos accidentes nucleares frenaron la expansión de la fisión nuclear civil tras su auge en los años 70? | [5](../data/evaluation/historia/piloto_20261217_010328/antes/B23.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B23.json) | Parcial | Chernobyl disaster documenta cambios en la expansión nuclear. El contexto no identifica con precisión los dos accidentes y su efecto conjunto. Precisar país y periodo. |
| B24 | ¿Qué minerales críticos están desplazando al petróleo como eje geopolítico en la transición energética del siglo XXI? | [0](../data/evaluation/historia/piloto_20261217_010328/antes/B24.json) → [5](../data/evaluation/historia/piloto_20261217_010328/despues/B24.json) | Con matices | Hay ejemplos de litio y cobalto vinculados a tecnologías concretas en el PDF del Banco de España, página 207. No se demuestra una sustitución general del petróleo. |
| B25 | ¿Qué término define la relocalización estratégica de cadenas de suministro hacia países cercanos tras la pandemia? | [2](../data/evaluation/historia/piloto_20261217_010328/antes/B25.json) → [4](../data/evaluation/historia/piloto_20261217_010328/control/B25.json) | Respaldo | Economy of Poland define nearshoring por cercanía geográfica. No atribuir el origen del término a la pandemia. |

## Ejecución en PowerShell

Desde VS Code, ejecuta una línea cada vez. Si una orden termina con error, corrígelo antes de pasar a la siguiente. La carpeta de la ampliación es `data/experiments/historia`. La colección nueva reutiliza los segmentos ya generados para la piloto y añade únicamente los artículos nuevos. Mantén 8000 y 8001 como están.

### 1. Preparar y ver los 26 títulos candidatos

```powershell
Set-Location C:\Dev\caso_03_rag
.\.venv\Scripts\Activate.ps1
python -u -m src.ingestion.ampliar_historia lista
```

### 2. Descargar mediante la API de Wikipedia en inglés y revisar

```powershell
python -u -m src.ingestion.ampliar_historia descargar
Get-Content .\data\experiments\historia\pendientes.json -Encoding UTF8
Get-Content .\data\experiments\historia\data\metadata\wikipedia_index.json -Raw -Encoding UTF8 | ConvertFrom-Json | ForEach-Object { $_.PSObject.Properties.Value } | Select-Object title,revision_id,permanent_url
```

La API puede redirigir o rechazar títulos. Se omiten duplicados por título canónico, identificador o hash. Si quedan pendientes por problemas de conexión, repite la descarga. Si algún título sigue sin estar disponible, puedes continuar con los artículos guardados. La lista es una selección de candidatos, no una garantía de cobertura ni una verificación académica. Para B09 conviene un estudio que identifique ruta, año, unidad y tipo de coste. Para A23 hace falta una fuente institucional fechada que defina la fragmentación geoeconómica. Para B18 haría falta evidencia adicional para cuantificar el efecto económico.

### 3. Extraer JSON y generar fragmentos

```powershell
python -u -m src.ingestion.ampliar_historia procesar
```

Se valida la reconstrucción del texto y se conservan las revisiones, secciones y páginas nulas de Wikipedia. Se usan 550 palabras con 90 de solapamiento. Las adiciones se guardan en `data/processed/chunks/wikipedia_historia_adiciones.jsonl`. Si cambias la descarga vuelve a ejecutar este paso y el siguiente.

### 4. Generar solo los vectores nuevos y validar el conjunto

```powershell
python -u -m src.ingestion.ampliar_historia vectores
python -u -m src.ingestion.ampliar_historia validar
```

Se usa el E5 local, dimensión 384, máximo de 512 tokens y 60 de solapamiento. El total debe ser 18.105 más los segmentos nuevos. El proceso comprueba hashes, dimensiones e identificadores. No se llama a Claude.

### 5. Crear una base independiente

```powershell
python -u -m src.ingestion.ampliar_historia crear --nombre historia_01
```

Si ese destino ya existe, elige otro nombre en este paso y en los siguientes. No se borra ni se actualiza una colección existente. Espera al recuento final.

### 6. Comparar y abrir en otro puerto

```powershell
python -u -m src.evaluation.recuperacion_historia --build historia_01 --run control
python -u -m src.evaluation.inspect_rag --build historia_01 --serve 8002
```

El primer comando registra el contexto en `data/evaluation/historia/historia_01/control` sin generación ni coste de API. Al repetirlo con el mismo nombre reemplaza los resultados de esa carpeta. Revisa los pasajes, no solo el número. Cuando Flask indique que escucha, abre [la prueba local](http://127.0.0.1:8002/). Las preguntas enviadas desde la web sí pueden consumir API. Mantén abierta la terminal.
