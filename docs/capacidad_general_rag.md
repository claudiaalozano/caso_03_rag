
# Economic History AI · Diagnóstico inicial

**Periodo de estudio del proyecto · 1900–2026 (127 años).**

## Referencia antes de evaluar paráfrasis

El usuario ejecutó `python -m unittest discover -s tests -v` en PowerShell. Pasaron 64 pruebas en 50,582 segundos, sin fallos ni errores. Las pruebas de Flask sustituyen las llamadas a Claude por respuestas simuladas. El resultado sirve para detectar regresiones de código y no mide la fidelidad de las respuestas generadas.

La muestra de desarrollo de `python -m src.evaluation.variantes_consulta` agrupa 30 formulaciones en 10 consultas. El criterio por grupo exige que coincidan las tres variantes. Estas preguntas se excluyen de la evaluación final independiente.

## Primera medición

La primera medición de cobertura numérica se limitó al Banco Mundial. Su intervalo no define el alcance temporal del RAG. La disponibilidad de cada serie depende de la fuente, el país, el indicador y la distinción entre observaciones, reconstrucciones, estimaciones y previsiones.

Registro local 20261217_012504_218413. [Resultados desglosados](../data/evaluation/capacidad_general/20261217_012504_218413.json).

Flask recién importado usa economic_history_e5_v1. Una instancia abierta con --build puede usar otra colección.
DuckDB aporta series y cálculos. Chroma, BM25, RRF y el reranker seleccionan documentos.
Claude redacta y verifica en el flujo generativo. Esta medición se detiene antes de la generación.

### Cobertura local

Banco Mundial · 215 entidades, 9 indicadores, 1960–2025.
Los extremos globales no garantizan continuidad por serie.

| Colección | Dimensiones | Registros lógicos | Nombres distintos | IDs Wikipedia |
|---|---:|---:|---:|---:|
| economic_history_e5_v1 | 384 | 14926 | 138 | 100 |
| economic_history_e5_v2 | 384 | 15664 | 138 | 100 |
| economic_history_e5_clean_piloto_20261217_010328 | 384 | 18105 | 200 | 162 |
| economic_history_e5_v3_experimental | 384 | 16714 | 188 | 150 |
| economic_history_e5_v4_experimental | 384 | 17367 | 200 | 162 |

Recuento del catálogo SQLite. No comprueba el índice vectorial ni presupone que todo documento tenga ID.

### Desarrollo

Coincidencias con SQL por país, indicador, año, unidad y valor formateado **8/8**.
Gráfica de Flask · HTTP 200 · coincidencia con SQL True.

| Pregunta | Resultado |
|---|---|
| ¿Cuál es el PIB de Kazajistán? | Coincide |
| Dime el PIB de Kazakhstan | Coincide |
| ¿A cuánto asciende el PIB de Portugal? | Coincide |
| ¿Cuál fue el PIB real de Suecia en 2003? | Coincide |
| ¿Cuánto creció el PIB de Corea del Sur en 1998? | Coincide |
| ¿Cuál fue la inflación de México en 1995? | Coincide |
| Dame el PIB nominal de Canadá en 1987 | Coincide |
| ¿Cuál era la tasa de paro de Italia en 2017? | Coincide |

### Alcance y siguiente fase

Se añade una medición repetible sin cambios en el motor. La muestra es de desarrollo.
Revisar primero los desvíos de indicador, fecha o país. Comparar después los pasajes de V1 y la base piloto.
La selección por expresiones y los catálogos parciales de países pueden perder paráfrasis.
Quedan pendientes la evaluación reservada, citas, causalidad, rechazos, interfaz y comparación entre versiones.
Este resultado no mide la precisión de las respuestas finales.


## Nueva medición

Registro local 20261217_012841_801730. [Resultados desglosados](../data/evaluation/capacidad_general/20261217_012841_801730.json).

Flask recién importado usa economic_history_e5_v1. Una instancia abierta con --build puede usar otra colección.
DuckDB aporta series y cálculos. Chroma, BM25, RRF y el reranker seleccionan documentos.
Claude redacta y verifica en el flujo generativo. Esta medición se detiene antes de la generación.

### Cobertura local

**Periodo de estudio 1900–2026 · 127 años**

| Fuente | Primer y último año con valor | Años con datos | Estado en 2026 |
|---|---|---:|---|
| Maddison · PIB por habitante | 1900–2022 | 123 | sin valor |
| Maddison · población | 1900–2022 | 123 | sin valor |
| ONU · población | 1950–2026 | 77 | proyección |
| Banco Mundial | 1960–2025 | 66 | sin valor |
| ONU · cuentas nacionales | 1970–2024 | 55 | sin valor |
| ONU · otras cuentas nacionales | 1970–2024 | 55 | sin valor |
| FMI | 1980–2026 | 47 | proyección, desconocido |
| Banco Mundial · ampliación experimental | 1960–2025 | 66 | sin valor |

Años con algún valor en las fuentes revisadas, incluidas proyecciones y estimaciones: 127/127. Años sin valores: ninguno.
La disponibilidad varía por país e indicador. Las series se cuentan por separado, sin interpolar ni concatenar.

Banco Mundial · 215 entidades, 9 indicadores, 1960–2025.
Los extremos globales no garantizan continuidad por serie.

| Colección | Dimensiones | Registros lógicos | Nombres distintos | IDs Wikipedia |
|---|---:|---:|---:|---:|
| economic_history_e5_v1 | 384 | 14926 | 138 | 100 |
| economic_history_e5_v2 | 384 | 15664 | 138 | 100 |
| economic_history_e5_clean_piloto_20261217_010328 | 384 | 18105 | 200 | 162 |
| economic_history_e5_v3_experimental | 384 | 16714 | 188 | 150 |
| economic_history_e5_v4_experimental | 384 | 17367 | 200 | 162 |

Recuento del catálogo SQLite. No comprueba el índice vectorial ni presupone que todo documento tenga ID.

### Desarrollo

Coincidencias con SQL por país, indicador, año, unidad y valor formateado **8/8**.
Gráfica de Flask · PIB real de Francia 1900–2026 · HTTP 200 · coincidencia con SQL incluidos los años sin datos True.

| Pregunta | Resultado |
|---|---|
| ¿Cuál es el PIB de Kazajistán? | Coincide |
| Dime el PIB de Kazakhstan | Coincide |
| ¿A cuánto asciende el PIB de Portugal? | Coincide |
| ¿Cuál fue el PIB real de Suecia en 2003? | Coincide |
| ¿Cuánto creció el PIB de Corea del Sur en 1998? | Coincide |
| ¿Cuál fue la inflación de México en 1995? | Coincide |
| Dame el PIB nominal de Canadá en 1987 | Coincide |
| ¿Cuál era la tasa de paro de Italia en 2017? | Coincide |

### Alcance y siguiente fase

Se añade una medición repetible sin cambios en el motor. La muestra es de desarrollo.
Revisar primero los desvíos de indicador, fecha o país. Comparar después los pasajes de V1 y la base piloto.
La selección por expresiones y los catálogos parciales de países pueden perder paráfrasis.
Quedan pendientes la evaluación reservada, citas, causalidad, rechazos, interfaz y comparación entre versiones.
Este resultado no mide la precisión de las respuestas finales.


## Paráfrasis de desarrollo · 20261217_013251_620790

Formulaciones coincidentes 22/30. Grupos con todas sus variantes correctas 3/10.

El puerto 8000 declaró V1. El puerto 8001 no devolvió una respuesta de estado válida. Los resultados se obtuvieron con los módulos locales y el cliente de prueba de Flask. Cambiar de colección no afecta a estas comprobaciones.

| Casos | Fallo anterior | Cambio para la siguiente medición |
|---|---|---|
| 1.3 | La petición de una magnitud sin fecha no activaba la última observación. | Ampliación de las formas de pedir el nivel de un indicador. |
| 3.2 | Se solicitó variación anual y se seleccionó PIB nominal. La validación lo bloqueó. | Detección compartida del crecimiento antes de consultar la serie. |
| 4.3 | La variación de precios al consumidor se enviaba a recuperación documental. | Reconocimiento de cambios anuales de precios, conservando la distinción con el nivel del índice. |
| 5.3 | La población activa se interpretaba como población total y faltaba el gentilicio. | Identificación del denominador laboral y normalización de gentilicios compartida con gráficas. |
| 6.3 | La fuente antes de la coma se separaba como otra pregunta. | Conservación de la fuente y normalización del orden de la base de precios y el denominador por persona. |
| 9.3, 10.2, 10.3 | Dos solicitudes de dibujo no se reconocían y una entidad no se resolvía. | Ajustes del reconocimiento de gráficas en navegador y servidor, con el catálogo común de gentilicios. |

Las 64 pruebas de regresión anteriores se ejecutaron antes de estos cambios. Esta muestra se usa para desarrollo y queda excluida de la evaluación independiente.

[Detalle por pregunta](../data/evaluation/capacidad_general/variantes_20261217_013251_620790.json). Se comparan las filas del Banco Mundial con la evidencia numérica. En las mixtas se revisan la separación y el dato. Las gráficas se contrastan con el JSON de Flask. La recuperación documental y la redacción quedan fuera. Los puertos solo se consultan para identificar las colecciones.

## Paráfrasis de desarrollo · 20261217_013646_421364

Formulaciones coincidentes 30/30. Grupos con todas sus variantes correctas 10/10.

### Comparación con la ejecución inicial

Se cotejaron los dos JSON fila por fila. Coinciden las 30 preguntas, sus grupos y variantes, los países, los indicadores, los periodos y las referencias SQL. Se conservaron los 22 aciertos iniciales y se corrigieron los ocho fallos identificados.

| Comprobación | Antes | Después |
|---|---:|---:|
| Consultas numéricas simples | 13/18 | 18/18 |
| Separación y dato de consultas mixtas | 6/6 | 6/6 |
| Datos de gráficas devueltos por Flask | 3/6 | 6/6 |
| Todas las formulaciones | 22/30 | 30/30 |
| Grupos con tres aciertos | 3/10 | 10/10 |

La coincidencia aumentó 26,7 puntos porcentuales en esta muestra. Las mediciones no compararon colecciones. En ambas, el puerto 8000 declaró V1 y el 8001 no devolvió un estado válido. Quedan por comprobar las regresiones fuera de estos casos, el comportamiento ante preguntas inéditas, la recuperación documental y la fidelidad de las respuestas finales.

[Detalle por pregunta](../data/evaluation/capacidad_general/variantes_20261217_013646_421364.json). Se comparan las filas del Banco Mundial con la evidencia numérica. En las mixtas se revisan la separación y el dato. Las gráficas se contrastan con el JSON de Flask. La recuperación documental y la redacción quedan fuera. Los puertos solo se consultan para identificar las colecciones.

## Recuperación documental del 17 de diciembre de 2026

Se usó una copia temporal de la piloto `piloto_20261217_010328` de 18.105 segmentos. El puerto 8001 declaró esta colección y el 8000 declaró V1. Las capturas no identifican el puerto. La segunda muestra la pregunta, pero no la contestación posterior.

| Pregunta | Pasaje comprobado | BM25 antes → después | Contexto antes → después |
|---|---|---:|---|
| ¿Qué consecuencias económicas tuvo la crisis de los misiles de Cuba de 1962? | `wiki_1105954_s3_c0_s1` | 8 → 15 | ausente → F6 de 6 |
| ¿Cómo influyó la Segunda Guerra Mundial en la producción industrial estadounidense? | `wiki_1610496_s105_c0_s0` | 151 → 1 | ausente → F3 de 5 |

La búsqueda documental reutiliza la normalización de gentilicios y traduce expresiones compuestas. En Cuba, la posición léxica empeoró. El fragmento quedó segundo en búsqueda vectorial y duodécimo tras reordenar. Si hay fuentes repetidas, se permite añadir un único documento diferente con coincidencia en ambos canales, posición entre los cuatro primeros en uno y entre los 18 primeros en ambos, puntuación positiva y coincidencias en el cuerpo, incluido algún año solicitado. Se excluyen vecinos heredados y bibliografías detectadas. El coste posible es un fragmento extra, con un máximo de ocho documentales. No se modificó el verificador.

El pasaje de [Kennedy presidency](https://en.wikipedia.org/w/index.php?oldid=1390787879) distingue medidas de 1963 de restricciones previas. No permite atribuir todo el embargo ni una pérdida de PIB a la crisis. [Wartime output and controls](https://en.wikipedia.org/w/index.php?oldid=1388320909) documenta la expansión y la reconversión industrial. Su índice de manufacturas no representa toda la industria.

Se comparó `collect_documents` antes del cambio con el contexto entregado por `/api/question` después, interceptando `generate_answer` y bloqueando `call_claude` en el cliente de pruebas de Flask. El control de petróleo conservó ambos segmentos de la página 2 de *Oil Shock of 1973-74* y el de Versalles incluyó *Reparations*. La petición de un poema no llegó al generador. Cero llamadas a Claude. Dos pasajes recuperados en dos casos de diagnóstico no miden precisión general, calidad de redacción ni aprobación de citas.

Pasaron las 11 pruebas de `test_hybrid.py` y la suite completa de 66 pruebas en 91,881 segundos, sin fallos. Las dos pruebas nuevas cubren expansión bilingüe y condiciones para añadir una fuente complementaria.

Para repetir la inspección local sin coste de API desde la raíz, con el entorno activo, se puede usar cada pregunta de la tabla en el siguiente comando.

```powershell
python -u -m src.evaluation.inspect_rag --build piloto_20261217_010328 --inspect "¿Qué consecuencias económicas tuvo la crisis de los misiles de Cuba de 1962?"
```

## URSS y rechazos documentales · 17 de diciembre de 2026

En la piloto hay 29 segmentos de *Economy of the Soviet Union*, 86 de *Dissolution of the Soviet Union* y 57 de *Chernobyl disaster*. De estos tres artículos, V1 solo contiene el primero (26 segmentos). Esta cuenta por título no incluye todas las menciones a la URSS en otros documentos.

La pregunta de la captura recuperaba una mención del accidente en la historia de la economía soviética y proyectos de recuperación posteriores. Faltaban la introducción y la sección *Effects* del artículo del accidente. Al ampliar la búsqueda con variantes históricas y traducciones, aparecen como F1 y F4. La prueba local con «Unión Soviética» también encontró ambos pasajes. La variante «URRS» en una consulta de planificación recuperó *Gosplan* y *Planning*. No se ha equiparado la URSS con la Federación de Rusia.

### Prueba con Claude

Se capturaron los contextos reales de Flask en la piloto y se reutilizaron sin cambiar su orden con el cliente de pruebas de Flask y Claude Haiku 4.5. La separación permite repetir la verificación sin repetir la búsqueda. El consumo incluye borradores, correcciones y auditorías.

| Pregunta | Fuente publicada | Llamadas | Tokens de entrada | Tokens de salida |
|---|---|---:|---:|---:|
| Consecuencias económicas de Chernóbil para la URSS | [F4 · Effects](https://en.wikipedia.org/w/index.php?oldid=1391259876) | 5 | 19.099 | 966 |
| Consecuencias económicas de Versalles para Alemania | [F2 · Reparations](https://en.wikipedia.org/w/index.php?oldid=1390441685) | 6 | 19.073 | 1.218 |
| Consecuencias económicas de la crisis de Cuba de 1962 | [F6 · Kennedy presidency](https://en.wikipedia.org/w/index.php?oldid=1390787879) | 2 | 7.384 | 362 |
| Total | | 13 | 45.556 | 2.546 |

En Chernóbil y Versalles la verificación rechazó dos versiones antes de aprobar una afirmación apoyada en un extracto literal. En Cuba, dos bloques citaban F6 y el tercero indicaba que faltaban cifras con una lista vacía de fuentes. El parser rechazaba todo antes de la auditoría. Ahora omite solo el bloque sin referencias ni marcas de cita. Se reutilizó ese mismo borrador con el parser corregido y se hizo la verificación real pendiente. También se normalizan etiquetas individuales con corchetes. Se siguen rechazando citas inventadas o contradictorias.

La reproducción local de las tres secuencias devolvió las mismas respuestas y fuentes sin llamadas adicionales. La muestra sirve para diagnosticar fallos concretos. No demuestra precisión general ni estabilidad entre generaciones. Versalles se limitó a las reparaciones. El coste total estimado del desastre de Chernóbil no equivale al gasto soviético. Para Cuba, «restricciones de viaje» refleja mejor el texto que «prohibiciones», aceptado por el verificador. La aprobación automática no garantiza todos los matices.

La suite local completa pasó 71 de 71 pruebas en 240,487 segundos. Los cinco casos añadidos cubren nombres históricos y cuatro situaciones de validación de bloques y citas.

[Contextos locales](../data/evaluation/capacidad_general/contextos_urss.json) · [Llamadas y veredictos, incluida la reanudación de Cuba](../data/evaluation/capacidad_general/verificacion_urss.jsonl)
