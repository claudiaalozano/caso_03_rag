# Descarga del catálogo de fuentes

Se ha copiado fuentes.json desde Descargas a data/incoming/fuentes.json. Ambas copias
tienen SHA-256 F82AAC5A366A1A4B16250F33B267B211FDE248C86EC9E022205AA9E7933BA547.
El inventario contiene 409 referencias y 387 URLs distintas. Los metadatos declarados
en el archivo se conservan como tales. No acreditan una descarga en este proyecto.

La primera auditoría local encuentra 100 referencias inglesas de Wikipedia disponibles
y 6 ensayos de la Reserva Federal en PDF. Quedan 303 referencias pendientes de descargar
o de comprobar. Wikipedia puede resolver redirecciones a otros artículos ya existentes.
Las coincidencias exactas de contenido se revisan después de descargar.

## Comandos en PowerShell

Desde la raíz del proyecto y con el entorno activo, ejecutar una orden cada vez.
Las descargas se guardan en data/experiments/fuentes_catalogo y no se indexan.

```powershell
python -u -m src.ingestion.fuentes_catalogo auditar
python -u -m src.ingestion.fuentes_catalogo descargar --grupo wikipedia_en
python -u -m src.ingestion.fuentes_catalogo descargar --grupo wikipedia_es
python -u -m src.ingestion.fuentes_catalogo descargar --grupo web_federalreservehistory
python -u -m src.ingestion.fuentes_catalogo descargar --grupo pdf
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/banco_mundial
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/fmi_weo
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/eurostat
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/fred
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/maddison
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/jst
python -u -m src.ingestion.fuentes_catalogo auditar
Get-Content .\data\experiments\fuentes_catalogo\errores.json -Encoding UTF8
```

Para reintentar un grupo se repite su comando. El programa comprueba los archivos
registrados con sus hashes. Conserva los errores de los demás grupos. Las descargas
que terminen con error no se consideran completadas. Una versión diferente en el
destino se registra como conflicto y no se sobrescribe. Los ensayos HTML se conservan
sin presentarlos como texto limpio. Los ZIP del Banco Mundial se guardan y sus CSV
se extraen con nombres internos seguros, conservando el nombre original en el registro.

Los documentos y las series necesitan procesamiento y validación posteriores.
Un archivo descargado no demuestra que ya pueda responderlo el RAG. No se han modificado
DuckDB, ChromaDB ni los chunks durante la descarga.

## Pruebas ejecutadas

Tres pruebas locales pasaron con descargas simuladas. Comprueban el rechazo de páginas
de error, la separación de idiomas y la descarga de ZIP compartidos, su extracción,
la reanudación y la detección de archivos alterados. Una cuarta prueba comprueba el registro
de un PDF aportado manualmente. El plan completo está en data/experiments/fuentes_catalogo/plan.csv.

## Resultado tras la ejecución manual

El usuario ejecutó los grupos de descarga. El inventario final muestra 399 de 409 referencias
disponibles. Permanecen pendientes el PDF WEO de octubre de 2020 y las nueve referencias de
FMI DataMapper, con errores HTTP 403. No se han dado por completadas esas diez referencias.

El registro contiene 272 entradas de descarga. Se han comprobado 294 archivos únicos,
incluidos los CSV extraídos de los ZIP, sin archivos ausentes ni discrepancias SHA-256.
El registro cuenta 204 TXT, 15 HTML, 28 PDF, 10 ZIP, 8 JSON, 5 CSV y 2 XLSX. Las referencias
comparten algunos archivos y URLs, por lo que 399 no es el número de documentos nuevos.
Posteriormente se extrajeron y validaron 247 documentos, que generaron 9.655 chunks
y 14.510 segmentos E5. La reconstrucción independiente `historia_04` reúne 35.665
segmentos del corpus anterior y de esta ampliación. Las series estadísticas
descargadas no se incorporan a DuckDB por el mero hecho de descargarlas.

## Procesamiento actual

Los comandos vigentes están en el README de la raíz. La aplicación se arranca con:

```powershell
python -u -m src.api.main --build historia_04 --port 8005
```

Para crear una base completa nueva desde los chunks se utiliza únicamente
`python -u -m src.embeddings.build_database --nombre NOMBRE_NUEVO`.
Los embeddings se calculan en memoria y se guardan dentro de ChromaDB;
el flujo actual no genera archivos externos de vectores ni necesita los antiguos.

Los tests y las evaluaciones puntuales mencionados en el historial de esta guía
se retiraron durante la limpieza del repositorio. Los validadores del pipeline
documental se mantienen en `src/preprocessing` y `src/chunking`.
