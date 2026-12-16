# Ampliación de Economic History AI — auditoría de datos

**Estado:** Fase 1 completada. Auditoría ejecutada en modo lectura sobre `databases/relational/economic_history.duckdb`. No se descargaron series nuevas ni se modificó DuckDB, ChromaDB, el backend o el frontend. Fecha de corte del informe: 16-12-2026.

## Inventario de cobertura

| Tabla / fuente | Registros | Entidades | Indicadores/series | Cobertura almacenada | Unidades y estados |
|---|---:|---:|---:|---|---|
| `world_bank` | 81.636 | 215 economías/territorios | 9 indicadores | 1960–2025 | USD corrientes; USD constantes de 2015; porcentajes; crecimiento anual. La tabla no distingue observación estimada/proyectada ni guarda la fecha de descarga. |
| `imf` (WEO) | 361.508 | 210 países/entidades | 145 indicadores; 8.199 series | 1980–2031 | Moneda local corriente/constante, USD, dólares internacionales PPA, índices y porcentajes. 233.797 filas `actual`, 37.175 `projection`, 90.536 `unknown`; publicación 13-10-2026. |
| `un_national_accounts` | 213.396 | 250 países, áreas y agregados | 17 indicadores | 1970–2024 | USD constantes de 2020. |
| `un_other_national_accounts` | 827.560 | 250 países, áreas y agregados | 18 indicadores, 7 archivos fuente | 1970–2024 | USD corrientes, moneda nacional corriente/constante y variación anual de series a precios constantes; conserva moneda, base y archivo. |
| `un_population` | 84.360 filas de localidad-año | 555 `LocID` | 54 columnas de valores | estimaciones 1950–2023; proyecciones 2024–2101 | WPP 2024, variante Medium. Conserva `estimate`/`projection`. |
| `un_population_indicators` | catálogo | — | 59 definiciones | — | Cinco definiciones no tienen una columna de datos cargada: `LE60`, `LE60Male`, `LE60Female`, `BirthsMale`, `BirthsFemale`. |
| `maddison_countries` | 23.280 | 169 | PIB per cápita y población | años 1–2022 en el dataset; matriz moderna 1900–2022 | Versión 2023; PIB per cápita en dólares internacionales PPA de 2011 y población en miles. No marca filas como observación/proyección. |

La cobertura exacta por entidad, indicador, unidad/base, fuente, periodo, recuento y huecos internos está en [`series_coverage.csv`](../data/processed/audit/series_coverage.csv) (60.837 filas). Los totales y comprobaciones están en [`summary.json`](../data/processed/audit/summary.json).

## Indicadores disponibles y solapamientos

- **PIB y crecimiento:** Banco Mundial ofrece PIB nominal en USD, PIB real en USD constantes de 2015, crecimiento anual y PIB per cápita real. FMI añade PIB en moneda nacional, USD y PPA, PIB per cápita y crecimiento. ONU ofrece PIB, componentes, sectores, valores nominales/reales, per cápita y crecimiento. Maddison aporta PIB per cápita PPA de largo plazo, no PIB total.
- **Precios:** inflación/CPI está en Banco Mundial y FMI, con definiciones y series distintas.
- **Finanzas públicas:** Banco Mundial tiene deuda del gobierno central (% del PIB; 109 entidades, 1970–2024). FMI tiene deuda bruta y neta del gobierno general, gasto, ingresos, saldo de financiación y saldo primario, en moneda local y/o % del PIB. No deben tratarse como definiciones equivalentes.
- **Economía internacional:** comercio y componentes del PIB aparecen en ONU; el FMI incluye volúmenes de exportación/importación y cuenta corriente. El Banco Mundial ya tiene exportaciones/importaciones como % del PIB. Hay inversión directa neta en el FMI para 10 entidades, pero no una serie extensa equivalente para todos los países.
- **Trabajo y población:** desempleo está en Banco Mundial (187 entidades, 1991–2025; estimación modelada OIT) y FMI (122 entidades en el indicador agregado, estados mezclados). El FMI tiene personas empleadas para 41 países, no empleo desagregado por sectores. ONU aporta WPP; Maddison aporta población para una parte de sus series.
- **Reservas, intereses y cambios:** el FMI contiene *cambio neto de activos de reserva* (flujo) para 10 entidades, con muchas filas de estado `unknown`; no es un saldo de reservas. La auditoría no encontró indicadores con etiqueta de tipos de interés o tipos de cambio en las tablas actuales. Tampoco encontró series dedicadas de productividad, producción industrial física, gasto militar, pobreza o desigualdad. ONU sí contiene valor añadido sectorial y producción de manufactura en unidades monetarias.
- **Comparaciones entre fuentes:** existen conceptos repetidos (PIB, inflación, deuda, comercio), pero no duplicados exactos de clave dentro de cada fuente. Cambian año base, precio, cobertura y definición: USD constantes 2015 (Banco Mundial), USD constantes 2020 (ONU), moneda nacional y distintas bases PPA del FMI, y dólares internacionales PPA 2011 (Maddison). No se deben concatenar como una única serie sin conversión y metodología explícitas.

El FMI contiene filas de deuda externa para seis entidades, pero todas tienen `data_status='unknown'`; no las contaría como serie histórica verificada hasta contrastar la fuente y el estado. De modo similar, WDI llega a 2025 pero no guarda etiqueta de estado/vintage en DuckDB; el año final no se debe presentar automáticamente como dato definitivo.

## Años ausentes, estados y calidad de claves

- La tabla del Banco Mundial no tiene valores nulos ni claves repetidas en `(country_code, indicator_code, year)`. Esto no significa cobertura completa: cada indicador tiene distinto número de países y años; por ejemplo, desempleo comienza en 1991 y deuda central en 1970.
- Las cuentas nacionales ONU no tienen valores nulos ni claves repetidas bajo claves que incluyen la serie/unidad. Sus años van de 1970 a 2024, pero la disponibilidad varía por país e indicador; no se deben completar los huecos por interpolación.
- En el FMI no hay claves repetidas en `(country, series_code, year)`, pero 90.536 filas tienen estado `unknown`. El campo `last_actual_year` solo está cumplimentado en 270.972 filas (rango 2006–2025). `projection` debe interpretarse por serie y su último año observado, no únicamente comparando el año de la fila con el año actual.
- En WPP, 304 claves aparentemente repetidas aparecen si se identifica un lugar solo por el nombre `Location`, variante y año. Son etiquetas compartidas; con `LocID` y procedencia no hay duplicados completos. Las consultas deben conservar `LocID`.
- En Maddison faltan 1.914 valores de PIB per cápita y 5.405 de población entre 23.280 filas; se preservan como nulos. Para 1900–2022, el panel no es uniformemente completo: el PIB per cápita tiene 123/123 años para Alemania (serie conjunta), 118/123 para Former USSR, 99/123 para Former Yugoslavia y 96/123 para Czechoslovakia. Las faltas de población son distintas; por ejemplo, Former USSR tiene 100/123 años.
- Las pruebas de clave no hallaron duplicados exactos en ninguna tabla con las claves compuestas propias de la serie. Los solapamientos entre fuentes son solapamientos metodológicos, no filas que deban deduplicarse automáticamente.

## Estados históricos

| Fuente | Entidades/periodos detectados | Límite para el análisis |
|---|---|---|
| Maddison | `Former USSR` (SUN), `Former Yugoslavia` (YUG), `Czechoslovakia` (CSK) y `Germany` (DEU), con observaciones modernas hasta 2022. | La tabla etiqueta la unidad como `Former USSR` y continúa después de 1991; no debe llamarse “PIB de la URSS” para años posteriores sin comprobar su definición. Germany no está separada en Alemania Oriental y Occidental. |
| ONU, cuentas nacionales | `USSR (Former)`, `Yugoslavia (Former)` y `Czechoslovakia (Former)` aparecen entre 1970 y 1990; Germany aparece entre 1970 y 2024. | La serie no ofrece valores posteriores a 1990 para esos tres estados disueltos. |
| FMI WEO | La búsqueda por nombres históricos solo encuentra Germany, sin división oriental/occidental. | No hay series WEO separadas para URSS, Yugoslavia o Checoslovaquia en esta carga. |
| World Bank y WPP | La cobertura consultada presenta Germany y estados actuales; WPP contiene población, no PIB. | No se encontró una serie de Alemania Oriental y Occidental. |

La base actual permite análisis limitados de URSS, Yugoslavia y Checoslovaquia mediante ONU/Maddison, pero no una serie separada de Alemania Oriental/Occidental. Tampoco contiene un indicador económico que aísle el coste de Chernóbil ni evidencia causal para atribuirle cambios macroeconómicos. Harán falta fuentes históricas documentales y cifras con metodología explícita.

## Datos de origen y metadatos de método

El inventario local registra WEO del FMI, WEO histórica, Maddison 2023, siete hojas/libros de cuentas nacionales ONU, WPP 2024 y WDI. También existen informes PDF de bancos centrales, FMI, BCE, OCDE, ONU y documentación de conjuntos macrohistóricos; esos PDF no son series tabulares por sí solos.

La procedencia actual está parcialmente conservada: WDI tiene definición/licencia/base, FMI fecha de publicación/estado/serie/unidad, ONU archivo original/base/precio, Maddison versión/hoja/unidad, y WPP variante/estado. Hay campos de método que no llegan a DuckDB (por ejemplo, columnas `METHODOLOGY` y `METHODOLOGY_NOTES` del extracto WEO); el CSV original permanece disponible. WDI/ONU tampoco incluyen un estado actual/proyección uniforme en las filas normalizadas. La matriz registra el método que sí existe, sin inferir el que falta.

## Estado de consultas y aplicación

La auditoría de `consultas_economicas.py`, `consultas_imf.py` y `consultas_un_accounts.py` confirma que ya son lecturas de DuckDB en modo `read_only`, pero no exponen un analizador temporal general:

- La ruta World Bank cubre un catálogo corto y no usa Maddison ni los indicadores sectoriales de ONU.
- IMF y ONU requieren que se nombre la fuente o que la pregunta coincida con reglas específicas; el mismo país/indicador no se busca de forma unificada entre fuentes.
- Hay topes de rango temporal de 30, 50 o 50 años según el módulo; no se calculan CAGR ni periodos antes/después de eventos como función reutilizable.
- La población no se consulta actualmente desde WPP. Maddison tampoco está integrado en el resolvedor de consultas.
- La tabla WPP almacena medidas como texto; una consulta debe convertirlas con validación y mantener unidad, variante y estado.

No se modificaron estos resolvedores en esta fase. Se fijó un hash SHA-256 de DuckDB (`f1cb5fbdbb9e32fdaad7d0a30b18cf12773823d1263c62d37830fe8ac3174e4f`) y todas las conexiones de auditoría fueron `read_only=True`.

## Entregables ejecutados

- Nuevo script reproducible: [`audit_duckdb_coverage.py`](../src/preprocessing/audit_duckdb_coverage.py).
- Matriz de series: [`series_coverage.csv`](../data/processed/audit/series_coverage.csv), 60.837 entradas, con periodo, unidad/base, fuente, metodología, valores, huecos y estado cuando existe.
- Resumen auditado: [`summary.json`](../data/processed/audit/summary.json).
- DuckDB no se modificó. No se descargaron datos nuevos. No se modificaron V1, V2, V3, Flask ni el frontend. No se realizaron llamadas a Claude.

## Fase 2. Ampliación macroeconómica en staging

Se descargaron series del [Banco Mundial, API Indicators v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api), con fechas solicitadas 1900–2026. La API devolvió observaciones desde 1960 hasta 2025; no se rellenaron años ausentes. Se conservaron las respuestas originales, el código del indicador, su nombre y notas, la organización proveedora, las URLs y la fecha UTC de recuperación. La API no aportó un `lastupdated` en la paginación recibida, por lo que ese campo queda vacío y no se infiere.

| Indicador | Código WDI | Observaciones | Valores presentes |
|---|---|---:|---:|
| PIB per cápita, USD corrientes | `NY.GDP.PCAP.CD` | 17.556 | 14.816 |
| PIB, PPA corriente | `NY.GDP.MKTP.PP.CD` | 17.556 | 8.759 |
| PIB per cápita, PPA corriente | `NY.GDP.PCAP.PP.CD` | 17.556 | 8.759 |
| PIB per cápita, PPA constante | `NY.GDP.PCAP.PP.KD` | 17.556 | 8.714 |
| Tipo de interés real | `FR.INR.RINR` | 17.556 | 4.779 |
| Tipo de cambio oficial medio | `PA.NUS.FCRF` | 17.556 | 12.641 |
| Reservas totales, incluido oro | `FI.RES.TOTL.CD` | 17.556 | 9.505 |
| Deuda externa total | `DT.DOD.DECT.CD` | 17.556 | 6.638 |
| Gasto militar, % del PIB | `MS.MIL.XPND.GD.ZS` | 17.556 | 10.939 |
| Inversión extranjera directa neta, % del PIB | `BX.KLT.DINV.WD.GD.ZS` | 17.556 | 12.049 |
| Índice Gini | `SI.POV.GINI` | 17.556 | 2.434 |
| Pobreza según línea nacional | `SI.POV.NAHC` | 17.556 | 1.185 |
| Empleo en agricultura, % | `SL.AGR.EMPL.ZS` | 17.556 | 8.211 |
| Empleo en industria, % | `SL.IND.EMPL.ZS` | 17.556 | 8.211 |
| Empleo en servicios, % | `SL.SRV.EMPL.ZS` | 17.556 | 8.211 |

Son 15 indicadores recibidos: **263.340 observaciones, 125.851 valores no nulos y 137.489 valores nulos**, para 266 países, territorios y agregados por indicador. Las 263.340 claves `(country_code, indicator_code, year)` son únicas; no hay duplicados. Los nulos son ausencias del proveedor y se conservan como nulos.

El indicador de saldo fiscal `GC.BAL.CASH.GD.ZS` no se recibió: el endpoint de observaciones contestó `Invalid format` y que el indicador no se encontró porque podría estar eliminado o archivado. No se sustituyó por un concepto fiscal diferente. El manifiesto registra el error y deja el conjunto como incompleto (15/16), sin hacer una llamada alternativa.

Los datos están en [`economic_history_staging.duckdb`](../databases/relational/economic_history_staging.duckdb), tabla `world_bank_expansion`, y el CSV, manifiesto, respuestas JSON originales y SHA-256 en `data/processed/staging/world_bank_api/` y `data/raw/staging/world_bank_api/`. La base experimental ocupa 3.420.160 bytes. El validador volvió a comparar los archivos crudos con la tabla: ambas fuentes contienen 263.340 filas. El hash del DuckDB original antes/después es idéntico: `f1cb5fbdbb9e32fdaad7d0a30b18cf12773823d1263c62d37830fe8ac3174e4f`.

Los indicadores PPA y PIB per cápita se solapan por concepto con IMF, ONU o Maddison, pero tienen definiciones, bases y métodos diferentes; se guardan en una fuente separada para que puedan contrastarse sin concatenarlos. Los tipos de interés/cambio, saldo de reservas (stock), gasto militar, pobreza, Gini y empleo sectorial cubren vacíos hallados en la auditoría. La IED complementa la cobertura limitada que tenía el FMI. La deuda externa WDI complementa filas IMF con estado `unknown`; no se mezclan las medidas entre fuentes.

## Fase 3. Consultas temporales

Se creó [`temporal_analysis.py`](../src/temporal_analysis.py) como módulo de lectura explícita por fuente, sin modificar los resolvedores existentes. Acepta WDI original y staging, IMF, ambas tablas de cuentas nacionales ONU, Maddison y la tabla de población WPP 2024. Las consultas seleccionan indicador, entidad, periodo y unidad de forma exacta; WPP exige `LocID` y variante y devuelve `estimate` o `projection` por observación.

Incluye `query_series`, `query_comparison`, `year_over_year`, `cumulative_change`, `cagr`, `expansions_contractions`, `compare_periods`, `summary_statistics`, `find_metadata_discontinuities` y `assert_comparable`. No interpola años ausentes ni calcula variaciones interanuales cruzando huecos. Las comparaciones rechazan unidades desconocidas o bases distintas. Los cambios alrededor de un evento se etiquetan como descriptivos y no como causalidad. CAGR y cambio acumulado se calculan sobre valores observados, no con generación de lenguaje.

Se agregó `POST /api/series` en Flask. Acepta una selección acotada de fuente, entidad(es), indicador y años; devuelve observaciones, procedencia, unidad, base, estado y cálculos solicitados. El endpoint no consulta Claude, no expone errores internos y abre las bases en modo lectura. El frontend no se modificó: las gráficas se reservan para la fase posterior.

Comprobación real en la base original: WDI `NY.GDP.MKTP.KD.ZG`, España, 2019–2022, devolvió 1,961 %, −10,940 %, 6,683 % y 6,370 %; la unidad fue `annual %` y no hubo años ausentes. Comprobación WPP de España (LocID 724), 2020–2025, devolvió estados `estimate` hasta 2023 y `projection` desde 2024, sin mezclarlos. En staging, una consulta de reservas de España devolvió cinco años y notas de procedencia del proveedor; como la API dejó vacía la unidad del indicador, la respuesta emite una advertencia y no permite compararlo sin verificación.

Pruebas: 13 unitarias del módulo temporal aprobadas; dos pruebas Flask nuevas de consulta y validación de rangos aprobadas. **La suite completa sigue pendiente de la última ejecución consolidada**; la última suite anterior a estos cambios había aprobado 43 pruebas.

## Límites y fases siguientes

- El staging WDI es experimental y no se ha fusionado en `economic_history.duckdb`; el endpoint solo lo consulta cuando `source='world_bank_staging'`.
- El indicador fiscal eliminado queda pendiente de localizar una serie oficial de saldo fiscal metodológicamente equivalente. No se incluye una aproximación sustituta.
- Hay indicadores de WDI cuya unidad está vacía; sus notas originales se conservan y la consulta bloquea comparaciones si no hay unidad explícita.
- La cobertura de entidades históricas permanece como en la auditoría de Fase 1; las tablas disponibles no separan Alemania Oriental/Occidental ni aportan una serie causal sobre Chernóbil.
- No se modificaron el DuckDB original, las colecciones ChromaDB V1/V2/V3, los embeddings, las consultas existentes de RAG, ni las tablas de datos. No se llamó a Claude.
- Gráficas interactivas y ampliación de explicaciones históricas/geopolíticas quedan para la fase posterior, tal como se acordó.

## Archivos añadidos o actualizados en estas fases

- [`download_world_bank_staging.py`](../src/ingestion/download_world_bank_staging.py): descarga con reanudación desde JSON crudo, metadatos y carga aislada.
- [`validate_world_bank_staging.py`](../src/ingestion/validate_world_bank_staging.py): valida respuestas crudas, tabla staging, duplicados y hash de producción, en modo lectura.
- [`temporal_analysis.py`](../src/temporal_analysis.py): consultas y cálculos temporales reutilizables.
- [`test_temporal_analysis.py`](../tests/test_temporal_analysis.py): pruebas unitarias de series, WPP, unidades, huecos y cálculos.
- [`main.py`](../src/api/main.py) y [`test_api.py`](../tests/test_api.py): endpoint Flask temporal y pruebas de entrada/salida.
- [`partial_manifest.json`](../data/processed/staging/world_bank_api/partial_manifest.json): validación de staging y el indicador rechazado.

Para revalidar el staging: `\.venv\Scripts\python.exe -m src.ingestion.validate_world_bank_staging`. La descarga queda registrada en el manifiesto; el DuckDB experimental existente no se sobrescribe automáticamente.

## Actualizacion de ejecucion: visualizaciones, gobiernos y cobertura historica

Esta actualizacion reemplaza los estados provisionales anteriores sobre la grafica y la suite consolidada. Los limites previos siguen vigentes salvo donde se actualizan aqui.

### Graficas y rangos abiertos

Se comprobo en el navegador la visualizacion interactiva de series reales de DuckDB y el selector entre lineas y barras. Las consultas con inicio pero sin fecha final terminan en la ultima observacion disponible para la serie; no extrapolan datos. Se agregaron dos pruebas para rangos abiertos. La interpretacion general de preguntas historico-causales y la exportacion de datos o imagen siguen pendientes.

### Staging de periodos de gobierno

Se descargo el Comparative Political Data Set, Government Composition 1960-2024, version 2026-11-29, desde su [sitio oficial](https://cpds-data.org/data/). El libro declara autores Klaus Armingeon, Sarah Engler, Lucas Leemann y David Weisstanner, y contiene 36 paises. El staging aislado contiene 4.318 filas: 4.316 completas y dos incompletas preservadas, periodo observado 1959-2024, dos claves repetidas conservadas para revision y cero filas invalidas descartadas. No se encontro licencia de reutilizacion en la pagina consultada; el manifiesto deja constancia. Los archivos son `data/raw/staging/cpds/government_composition_1960-2024_2026.xlsx`, `data/processed/staging/cpds/government_years.jsonl` y `databases/relational/government_periods_staging.duckdb`. Aun no se conecta a las consultas ni a la aplicacion. La exposicion temporal de un gobierno no demuestra causalidad.

### Economias historicas y Chernobyl

Maddison contiene `Former USSR`, `Former Yugoslavia` y `Czechoslovakia`; la ONU contiene observaciones para estados disueltos hasta 1990 en la carga consultada. No debe interpretarse la serie Maddison de `Former USSR` posterior a 1991 como PIB de la URSS ni equipararse automaticamente con Rusia. No se encontro una serie separada de Alemania Oriental y Occidental.

Se revisaron como referencias potenciales la [publicacion de la OMS sobre el legado de Chernobyl](https://www.who.int/publications/m/item/chernobyl-s-legacy-health-environmental-and-socio-economic-impacts-and-recommendations-to-thegovernments-of-belarus-the-russian-federation-and-ukraine) y su [informe tecnico](https://www.who.int/docs/default-source/documents/publications/the-human-consequences-of-the-chernobyl-nuclear-accident.pdf). Las estimaciones monetarias tienen coberturas y metodos distintos; el informe advierte limitaciones sobre algunos totales. No se descargo ni indexo en esta ejecucion, por lo que esas cifras no se incorporan al RAG.

### Ampliacion Wikipedia y coleccion V4

Se descargaron 12 articulos nuevos mediante la API oficial de Wikipedia: Cuban Missile Crisis, Cuban Revolution, United States embargo against Cuba, Vietnam War, Nuclear arms race, Chernobyl disaster, Fall of the Berlin Wall, Dissolution of the Soviet Union, Russo-Ukrainian war (2022-present), Deglobalization, Semiconductor industry y Artificial intelligence. IDs de pagina/revision, URL canonica y permanente, hashes y fechas estan en `data/metadata/wikipedia_historical_gaps.json`. El candidato `Economics of artificial intelligence` no existia como pagina valida y quedo registrado como fallido; `Artificial intelligence` es una sustitucion tematica, no un articulo equivalente de economia.

Los 12 TXT se procesaron a 12 JSON y 528 secciones. Se generaron 487 chunks unicos (550 palabras como maximo, overlap de 90) y 653 segmentos de embedding con `intfloat/multilingual-e5-small`, 384 dimensiones, float32 normalizado, maximo observado de 496 tokens (limite 512, overlap de 60). La reconstruccion del texto paso; no se encontraron duplicados textuales exactos frente a V3. No se llamo a Claude.

La coleccion experimental `economic_history_e5_v4_experimental` copia V3 (16.714 registros) y anade 653, total 17.367. Conteos de V1=14.926, V2=15.664 y V3=16.714 sin cambios; V1 continua activa. Evaluacion reproducible: `data/evaluation/historical_gaps_v4.json`.

| Etapa en V4 | Recall@5 | Recall@10 | MRR@10 | Objetivo recuperado |
|---|---:|---:|---:|---:|
| Vectorial | 0,833 | 0,917 | 0,628 | 11/12 |
| BM25 | 1,000 | 1,000 | 0,917 | 12/12 |
| RRF | 0,917 | 1,000 | 0,873 | 12/12 |
| Reranker | 0,917 | 0,917 | 0,850 | 11/12 |
| Contexto final | — | — | — | 12/12 |

V1 obtiene 0/12 para esos IDs nuevos porque no contiene las paginas objetivo. Es un piloto dirigido a la cobertura nueva, no una comparacion general de calidad entre colecciones ni evidencia suficiente para cambiar la coleccion activa. La auditoria por titulo cubre nominalmente 21 de 22 temas priorizados; globalizacion/cadenas de suministro queda parcial, pues no hay titulo especifico de cadenas de suministro. La presencia de un titulo no demuestra cobertura del contenido.

### Pruebas y estado

La suite consolidada se ejecuto con `\.venv\Scripts\python.exe -m unittest discover -s tests -v`: 64 pruebas aprobadas, cero fallidas. La grafica local y el selector de tipo se comprobaron en navegador. La evaluacion de recuperacion se realizo sin Claude.

No se modificaron las tablas del DuckDB original; el hash permanece `f1cb5fbdbb9e32fdaad7d0a30b18cf12773823d1263c62d37830fe8ac3174e4f`. No se modificaron V1, V2 ni V3, sus vectores no se regeneraron, y V1 sigue activa. No se incorporaron los PDF de sintesis ni se hicieron llamadas generativas.

### Pendientes

- Integrar periodos de gobierno en consultas con licencia y reglas de transicion documentadas; evitar atribuciones causales por coincidencia temporal.
- Descargar, extraer y evaluar el informe de la OMS sobre Chernobyl y buscar series sovieticas comparables con metodologia delimitada.
- Completar preguntas mixtas de historia, serie y grafica, comparaciones entre paises, exportacion CSV/PNG y controles de huecos en la interfaz.
- Ejecutar una evaluacion amplia V1 frente a V4 con preguntas antiguas y nuevas, controles negativos y etiquetas fijadas previamente.
- Revisar contenido tematico real: la auditoria de titulos es solo un cribado.
