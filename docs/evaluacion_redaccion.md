# Economic History AI · Prueba de redacción

## Cómo se hizo la comparación

Las seis consultas se probaron con Flask, DuckDB y la colección V1. La evaluación se hizo por etapas con Claude. Se conservaron los pasajes originales para comparar la redacción y se reprodujeron los borradores ya obtenidos cuando solo cambiaba la verificación. En la pregunta sobre Alemania se corrigió además el reconocimiento del país y se repitió la recuperación.

Las transcripciones corresponden a ejecuciones reales, incluidas las negativas. No son una garantía de que Claude repita el texto. Las referencias se numeran dentro de cada respuesta. El control automático cotejó identificador, documento, URL, página y texto de cada pasaje con los registros recuperados. La interpretación semántica se revisó con el verificador del RAG.

En cinco de las seis pruebas hubo respuesta aprobada. El caso de 1929 conservó el rechazo. Pasaron 33 pruebas de Python y ocho comprobaciones del renderizador en Chrome sin ventana.

## 1. ¿Qué es el contagio financiero internacional?

La respuesta pasa de 183 a 63 palabras. La cita única cubre la definición y el ejemplo. La expresión «turbulencias financieras» sigue siendo técnica.

### Antes

Según el documento, el contagio financiero internacional es el proceso mediante el cual perturbaciones financieras locales se propagan a múltiples instituciones, activos, mercados y economías a nivel global.

El documento relaciona este contagio con varios mecanismos específicos:

En primer lugar, la **reasignación drástica del riesgo en contexto de alto apalancamiento** [F1] generó una reducción severa de liquidez en los mercados monetarios. Esto ocurrió cuando la evaluación del riesgo cambió abruptamente tras el desencadenante de los impagos de hipotecas subprime estadounidenses.

En segundo lugar, la **complejidad de los instrumentos financieros y la opacidad en la distribución de riesgos** [F1] amplificaron la propagación. El documento señala específicamente que "la complejidad de algunos de los instrumentos en el epicentro de la turbulencia (productos estructurados) y la opacidad con la que los riesgos se distribuyeron a través del modelo originate-to-distribute" intensificaron el contagio.

El documento destaca que a pesar de que la turbulencia financiera comenzó en 2007 con una fuente "relativamente local" en el mercado hipotecario estadounidense, "pronto fue evidente el alcance para el contagio", afectando finalmente a un rango amplio de instituciones, activos, mercados y economías.

- **[F1]** banco_espana · inf2008e.pdf · pág. 11

### Después

El contagio financiero internacional es la propagación rápida de turbulencias financieras desde un mercado o institución hacia otros sistemas y economías. En el caso de 2007, la crisis que comenzó en el mercado hipotecario estadounidense se extendió a múltiples instituciones, activos, mercados y países debido al alto endeudamiento del sistema y a la complejidad de instrumentos que distribuían riesgos de forma opaca [F1].

- **[F1]** banco_espana · inf2008e.pdf · pág. 11

## 2. ¿Cuáles fueron las causas de la crisis financiera de 2008?

Desaparece la introducción sobre la evidencia y se eliminan las citas extensas. El segundo párrafo aún resulta denso. F1 y F5 son fragmentos distintos de una misma revisión.

### Antes

# Causas de la crisis financiera de 2008

Según la evidencia documental, las causas principales fueron:

1. **El colapso de la burbuja inmobiliaria estadounidense y la crisis de crédito hipotecario de alto riesgo**: [F1] indica que "el factor precipitante de la Crisis Financiera de 2007-2008 fue el estallido de la burbuja inmobiliaria estadounidense y la subsecuente crisis de las hipotecas subprime, que ocurrió debido a una alta tasa de incumplimiento y los consiguientes embargos de préstamos hipotecarios, particularmente hipotecas de tasa ajustable". [F5] amplía que "valores respaldados por hipotecas (MBS) vinculados a bienes raíces estadounidenses, y una vasta red de derivados vinculados a esos MBS, colapsaron en valor".

2. **Fallos generalizados en regulación financiera y gestión de riesgos**: [F1] señala que la Comisión de Investigación de la Crisis Financiera concluyó que fue causada por "fallos generalizados en la regulación y supervisión financiera", "fallos dramáticos en la gobernanza corporativa y gestión de riesgos en muchas instituciones financieras de importancia sistémica", así como "una combinación de endeudamiento excesivo, inversiones arriesgadas y falta de transparencia" por parte de instituciones financieras y hogares.

3. **Contexto de precios de riesgo deprimidos y apalancamiento excesivo**: [F3] describe que "la situación de fijación de precios insuficientes del riesgo" prevalecía, impulsada por "tasas de interés reales históricamente bajas" y "precios de activos reales y financieros en niveles históricamente altos", mientras que "el grado de apalancamiento obtenido por el sistema financiero también era alto".

- **[F1]** English Wikipedia · [2008 financial crisis](https://en.wikipedia.org/w/index.php?oldid=1388459300)
- **[F3]** banco_espana · inf2008e.pdf · pág. 11
- **[F5]** English Wikipedia · [2008 financial crisis](https://en.wikipedia.org/w/index.php?oldid=1388459300)

### Después

El detonante principal fue el colapso del mercado inmobiliario estadounidense y la crisis de hipotecas de riesgo. Cuando los precios de las viviendas cayeron, los impagos se dispararon, especialmente en préstamos con tasa variable, provocando un efecto en cadena que contagió los mercados financieros globales [F5].

Los antecedentes incluyen decisiones regulatorias que relajaron las normas de financiación inmobiliaria, la derogación de restricciones que permitió a los bancos mezclar operaciones de bajo riesgo con inversiones especulativas, y tipos de interés históricamente bajos que incentivaron el crédito excesivo [F5].

Lo que agravó la crisis fue el complejo entramado de derivados y valores respaldados por hipotecas ligados al mercado inmobiliario estadounidense. Cuando colapsaron, la iliquidez se extendió a instituciones financieras globales, culminando con el colapso de Lehman Brothers [F5].

Según la comisión investigadora estadounidense, fracasaron la supervisión regulatoria, la gestión de riesgos en instituciones clave, la transparencia en transacciones y el sistema de rendición de cuentas en todos los niveles del sector financiero [F1].

- **[F1]** English Wikipedia · [2008 financial crisis](https://en.wikipedia.org/w/index.php?oldid=1388459300) · Federal actions towards the crisis · Causes
- **[F5]** English Wikipedia · [2008 financial crisis](https://en.wikipedia.org/w/index.php?oldid=1388459300)

## 3. ¿Por qué se produjo la Gran Depresión de 1929?

El verificador rechazó una atribución causal que mezclaba antecedentes y mecanismos posteriores. El mensaje de rechazo se mantuvo sin citas. Había fragmentos disponibles, pero el borrador no superó la revisión.

### Antes

No dispongo de evidencia suficiente para responder

### Después

No dispongo de evidencia suficiente para responder

## 4. ¿Cuánto cayó el PIB de España en 2020?

El Banco Mundial registra una variación anual del −10,94 %. La respuesta evita la doble negación y no atribuye la caída a un hecho ajeno a la serie.

### Antes

No dispongo de evidencia suficiente para responder

### Después

El PIB de España registró una variación del **−10,94 %** en 2020 [F1].

- **[F1]** World Bank · GDP growth (annual %)

## 5. ¿Cuánto creció el PIB alemán en 2015 y por qué?

Se reconoció el gentilicio alemán. El crecimiento procede del Banco Mundial y la explicación de la OCDE. Los dos factores mencionados son las exportaciones y la demanda de los hogares.

### Antes

No dispongo de evidencia suficiente para responder

### Después

El PIB alemán creció el **1,66 %** en 2015 [F1].

El crecimiento se sustentó en dos pilares. Las exportaciones mantuvieron un desempeño sólido gracias a la depreciación del euro y a la fortaleza tradicional alemana en transporte, equipos electrónicos y químicos. Simultáneamente, la demanda de los hogares ganó impulso por el aumento real de salarios —impulsado por la caída de precios del petróleo y la introducción del salario mínimo— y por el crecimiento de la inversión en vivienda [F2].

- **[F1]** World Bank · GDP growth (annual %)
- **[F2]** oecd · OECD_Economic_Survey_Germany_2016.pdf · pág. 19

## 6. ¿Cuáles fueron las consecuencias de la crisis del petróleo de 1973?

La revisión redujo la respuesta a dos efectos respaldados por la página 66. En la transcripción aún aparecen el rótulo y el anglicismo que después se normalizaron antes de la auditoría.

### Antes

No dispongo de evidencia suficiente para responder

### Después

**Respuesta:**

La inflación se duplicó en las economías desarrolladas entre 1971 y 1975 [F2]. El crecimiento económico cayó drásticamente y el desempleo aumentó considerablemente, generando stagflation: una combinación de bajo crecimiento, desempleo elevado e inflación alta [F2].

- **[F2]** un · WESS_2017-FullReport.pdf · pág. 66
