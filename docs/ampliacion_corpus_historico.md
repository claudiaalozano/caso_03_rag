# Ampliación del corpus histórico

## Evidencia petrolera recuperada

Se reprodujo la consulta sin Claude en V1 y V2. En ambas la búsqueda híbrida generó 18 candidatos. El documento *Oil Shock of 1973-74 _ Federal Reserve History.pdf* apareció en BM25/vector/RRF, el reranker conservó segmentos de páginas 1–2 y la selección final incluye el segmento de página 2 con el mecanismo causal. El contexto conserva sus identificadores de segmento y metadatos de página. Para V1 los IDs finales incluyen `9840a2e2ec3e02ba_p2_c0_s0` y `9840a2e2ec3e02ba_p2_c0_s1`; ambos corresponden a la p. 2. V2 conserva el mismo segmento causal, además de p. 1. No hubo pérdida en la construcción del contexto.

La expansión adyacente fallaba al enviar a Chroma un `where` con dos campos de nivel superior. Chroma requiere un operador compuesto. Se corrigió `src/hybrid.py` para filtrar documento y página con `$and`. La prueba local llega ahora hasta selección final sin Claude y conserva la página. Este resultado es de recuperación, no una prueba de calidad de respuesta generada.

## Fuentes oficiales descargadas

Se descargaron páginas HTML del Office of the Historian, Departamento de Estado de EE. UU.:

- [The Dawes Plan, the Young Plan, German Reparations, and Inter-allied War Debts](https://history.state.gov/milestones/1921-1936/dawes), guardada como `data/incoming/dawes-plan-official.html`. Expone el programa Dawes, préstamos estadounidenses, reparaciones alemanas y deudas interaliadas. El contenido enriquece la explicación y cronología del circuito financiero. El corpus ya tiene artículos de reparaciones, pero esta historia institucional aporta detalles distintos. La página informa que la serie «Milestones» está retirada y ya no se mantiene.
- [Marshall Plan, 1948](https://history.state.gov/milestones/1945-1952/marshall-plan), guardada como `data/incoming/marshall-plan-official.html`. Resume el anuncio de 1947, la Economic Cooperation Act de 1948, financiación y recuperación europea. El corpus ya contiene el Plan Marshall y reconstrucción, así que hay solapamiento sustancial. Aporta relato oficial y cronología breve, pero no se demostró cobertura factual nueva que justifique embeddings adicionales.

Ambas páginas identifican la institución editora en el propio HTML. Se verificaron título y contenido descargado. No exponen fecha de publicación clara en la página. Las páginas retiradas no son documentos originales contemporáneos. Antes de indexar, conviene almacenar el HTML con URL, fecha de consulta, institución y aviso de retirada.

## Estado de procesamiento e indexación

Los HTML se descargaron y se verificó que contuvieran texto legible. **Todavía no se convirtieron a JSON/chunks/embeddings ni se indexaron en V3.** Esta sesión no completó la cadena de procesamiento ni generó la colección experimental; por tanto, no hay recuento nuevo de fragmentos o vectores y no se puede comparar Recall, MRR o evidencia al contexto de V3. El Dawes Plan parece aportar material potencialmente nuevo; el Plan Marshall se solapa con fuentes existentes. No se debe presentar ninguno como indexado.

V1 y V2, sus bases vectoriales, DuckDB y los embeddings existentes permanecen intactos. V1 sigue activa. No se llamaron modelos generativos.
