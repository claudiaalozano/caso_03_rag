# Economic History AI

RAG híbrido de historia económica con Flask, HTML/CSS/JavaScript, DuckDB,
ChromaDB, embeddings locales E5, reranker y generación verificada con Claude.

## Arrancar la web

Desde la raíz del proyecto en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m src.api.main --build historia_04 --port 8005
```

Abre http://127.0.0.1:8005 cuando termine de cargar. La colección `historia_04`
construida localmente contiene 35.665 segmentos. El comando sin argumentos
(`python -m src.api.main`) conserva V1 y el puerto 8000 por defecto.

La clave de Anthropic permanece en `.env`. La reorganización no requiere
reinstalar el entorno. Las versiones del entorno se conservan en `requirements.txt`.

## Estructura

```text
src/
  api/            Servidor Flask, adaptación HTTP y selección de colección.
  rag/            Recuperación híbrida, reranking, generación y verificación.
  economics/      Consultas DuckDB, países, series y análisis de gobiernos.
  frontend/       HTML, CSS, JavaScript y librerías locales con sus licencias.
  ingestion/      Descarga de fuentes y preparación de datos de staging.
  preprocessing/ Extracción PDF/Wikipedia/HTML y validación documental.
  chunking/       Fragmentación de documentos, secciones y páginas.
  embeddings/     Generación E5 y construcción de bases independientes.
  tabular/        Normalización y carga de datos estadísticos.
data/             Originales, metadatos y resultados de procesamiento.
databases/        Bases relacionales y vectoriales existentes.
docs/             Instrucciones operativas.
```

## Pipeline documental

Ejecuta cada etapa por separado y revisa sus avisos antes de continuar.

```powershell
# Descargar las referencias pendientes del catálogo.
python -u -m src.ingestion.fuentes_catalogo auditar
python -u -m src.ingestion.fuentes_catalogo descargar --grupo wikipedia_en

# Extraer los documentos registrados y comprobar los JSON.
python -u -m src.preprocessing.extract_fuentes_catalogo
python -u -m src.preprocessing.validate_fuentes_catalogo

# Crear y validar los chunks del catálogo, hasta 550 palabras y overlap de 90.
python -u -m src.chunking.create_fuentes_catalogo_chunks

# Comprobar las entradas E5; añadir --generar solo cuando se quieran generar vectores.
python -u -m src.embeddings.generate_catalogo_e5

# Comprobar la unión con los embeddings anteriores, sin modificar Chroma.
python -u -m src.embeddings.build_catalogo_e5
```

`generate_catalogo_e5 --generar` genera los vectores del catálogo. Para construir
una colección nueva, `build_catalogo_e5 --crear NOMBRE_NUEVO` exige un destino
que no exista. No sustituye automáticamente la colección de la web.

Los extractores `extract_pdf` y `extract_wikipedia_json` procesan los originales
de `data/raw`; el catálogo ampliado también usa documentos guardados en
`data/experiments/fuentes_catalogo`. Los scripts de extracción y chunking pueden
reescribir sus salidas: no deben ejecutarse a la vez que la generación de embeddings.

Los módulos de `src/tabular` preparan o cargan estadísticas. Los cargadores
escriben en DuckDB si se ejecutan explícitamente; la aplicación web no los ejecuta.

## Limpieza del código

Se han retirado los tests, los pilotos Qwen3, los scripts de inspección y las
evaluaciones puntuales, junto con informes históricos de esas pruebas. Los datos,
las colecciones y los embeddings se conservan. Los validadores que forman parte
del procesamiento de documentos siguen disponibles.

Los módulos económicos se importan desde `src.economics` y el motor desde
`src.rag.rag_documental`. El frontend se sirve desde `src/frontend`. No se añade
ninguna ruta manual a `sys.path`.

Consulta [la guía de la aplicación](docs/aplicacion_local.md) y
[la guía del catálogo](docs/descarga_fuentes_catalogo.md).
