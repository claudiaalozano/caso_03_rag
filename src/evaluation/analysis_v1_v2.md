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
