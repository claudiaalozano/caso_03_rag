# Preparación de documentos con jerarquía

Estado: JSON y chunks preparados. No se han generado embeddings ni construido
una nueva colección durante esta fase. DuckDB y las colecciones existentes se conservan.

## Resultados ejecutados

| Producto | Resultado |
|---|---:|
| Entradas actuales de Wikipedia registradas | 434 |
| Artículos extraídos con la API oficial | 433 |
| Desambiguaciones excluidas | 1: Oil crisis |
| JSON individuales de secciones de Wikipedia | 10.440 |
| PDF procesados | 66 |
| Páginas físicas de PDF | 8.633 |
| JSON individuales de secciones de PDF | 2.507 |
| HTML existentes conservados en la unión | 15 |
| Documentos de la unión | 514 |
| Chunks únicos preparados | 24.166 |
| Procedencias adicionales de texto compartido | 220 |
| Solapamientos de 90 palabras comprobados | 4.675 |

El TXT consolidado está en
`data/processed/structured/wikipedia/wikipedia_completo.txt` (18,2 MiB).
Contiene los textos, títulos, jerarquías y URLs de los artículos. La entrada
excluida aparece como tal, sin presentarla como evidencia histórica válida.
Una copia TXT adicional de Great Depression coincide con el texto normalizado
del snapshot registrado; se conserva como procedencia local equivalente y no
se cuenta como otro artículo.

Los documentos y secciones están en:

```text
data/processed/structured/wikipedia/documents/
data/processed/structured/wikipedia/sections/<document_id>/
data/processed/structured/pdf/documents/
data/processed/structured/pdf/sections/<document_id>/
data/processed/chunks/structured_documents.jsonl
data/processed/chunks/structured_documents.summary.json
```

## Qué se conserva y qué se elimina

Wikipedia se consulta con `action=parse`, conservando ID de página, revisión,
anclas y jerarquía de encabezados. Se quitan imágenes, pies de imagen,
marcadores de citas, navegación y apartados bibliográficos. Los datos de tablas
y el cuerpo de las secciones permanecen; no se generan resúmenes ni información
nueva. Las exclusiones constan en el JSON del documento. No se inventan páginas
ni fechas de revisión cuando la respuesta de la API no las proporciona.

Los PDF conservan el texto nativo completo de cada página. Cada sección guarda
intervalos `char_start`/`char_end` dentro de `page_spans`, que permiten reconstruir
el texto extraído. Los chunks se limitan a una sección y una página física, con
un máximo de 550 palabras y overlap de 90. Dos páginas de gráficos previamente
señaladas para revisión permanecen en sus JSON, pero se apartan de los chunks.
La lectura de gráficos y de documentos escaneados no queda certificada por esta extracción.

## Fiabilidad de la jerarquía PDF

- 3 PDF con todos los títulos de marcadores localizados por el método.
- 27 con marcadores recuperados parcialmente y avisos para los límites no localizados.
- 23 con encabezados numerados detectados de forma heurística, pendientes de revisión.
- 13 sin jerarquía recuperable por este procedimiento, conservados por páginas.

Un título se confirma contrastándolo con una línea de encabezado de la página,
no con una mera mención dentro de un párrafo. Los límites ambiguos quedan sin
asignación en vez de prolongar indebidamente el capítulo anterior. Los campos
`structure_source` y `structure_confidence` acompañan a los fragmentos. La web
no presenta la jerarquía heurística como un capítulo confirmado.

Ejemplo comprobado visualmente: `inf1999e.pdf`, página física 12,
`Chapter I. Overview › I.2. The launch of the euro, the single monetary policy
and the Spanish economy`. La numeración física del PDF puede diferir de la
numeración impresa; la interfaz la identifica como «Página PDF».

## Trazabilidad hasta la respuesta

Los chunks conservan documento, página, capítulo cuando está confirmado,
sección, jerarquía, URL y revisión. El constructor de la base conserva estos
metadatos y los incorpora al contexto documental de E5. La expansión de vecinos
respeta documento y sección para no mezclar partes de una página.

El contexto del generador y el verificador incluye las ubicaciones. Flask
publica las referencias realmente citadas con página y jerarquía juntas, y la
interfaz las muestra sin alterar el diseño. Wikipedia utiliza enlaces al ancla
de la revisión; los PDF con URL utilizan `#page=N` para la página física.

Esto se aplicará a la recuperación real cuando se construya y seleccione una
base nueva. No enriquece retroactivamente los metadatos de V1 u otras colecciones.

## Comprobaciones y límites

Se ejecutaron 44 comprobaciones de regresión de Flask/recuperación y 8 pruebas
focalizadas en limpieza HTML, jerarquía, reconstrucción PDF, procedencia y citas.
No se añadieron archivos de tests al repositorio ni se llamó a Claude.
El constructor comprobó las 24.166 entradas y sus metadatos sin calcular vectores.

La auditoría adicional independiente de `pageprops` por lotes no se ejecutó
porque se rechazó el permiso de red. No se incluye entre las comprobaciones
superadas. Las cifras anteriores miden extracción y estructura, no exactitud
histórica de los artículos ni calidad de futuras respuestas generadas.

Los capítulos heurísticos, las localizaciones ambiguas y las páginas sin texto
legible requieren revisión antes de afirmar que toda la jerarquía está confirmada.

## Repetir la preparación cuando se decida

```bash
python -u -m src.ingestion.wikipedia_structured --descargar --workers 3
python -u -m src.preprocessing.pdf_structure
python -u -m src.chunking.create_structured_chunks
```

La primera orden reanuda las descargas pendientes. `--actualizar` solicita
revisiones actuales expresamente. La ausencia de pendientes no genera embeddings.
La construcción posterior de la base es un paso separado y queda pendiente.
