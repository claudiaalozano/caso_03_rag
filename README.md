# Economic History AI — instalación en Ubuntu

Aplicación web de historia económica con Flask, HTML/CSS/JavaScript, DuckDB y
ChromaDB. Recupera evidencia mediante E5, BM25, RRF y reranker. Después utiliza
el proveedor configurado para redactar y verificar la respuesta.

Puedes elegir **Anthropic/Claude** u **Ollama** mediante variables de entorno.
El proveedor se usa tanto para generar como para verificar; no existe un salto
automático de Ollama a una API de pago. Las preguntas se responden con la evidencia
local y se mantienen las comprobaciones de citas y datos.

> Ejecuta los bloques en orden y desde la raíz del repositorio. La referencia
> de instalación es Ubuntu 24.04 LTS, x86_64 y Python 3.12. La ruta inicial usa
> CPU y no necesita una GPU NVIDIA. No copies el `.venv` de Windows.
> Las comprobaciones de código se han realizado en Windows; esta instalación
> completa de Ubuntu y la calidad con un modelo Ollama necesitan validación en
> ese equipo. No se afirma que cualquier modelo local tenga la misma fidelidad.

## 0. Qué necesita quien vaya a probarlo

Se necesitan tres cosas separadas:

1. El código de este repositorio con los cambios de configuración publicados.
2. El corpus procesado y la base DuckDB, proporcionados por el responsable del
   proyecto. **Clonar Git no descarga las bases ignoradas.**
3. Los modelos locales de recuperación y, según la opción elegida, una clave
   propia de Anthropic o un servidor Ollama con un modelo descargado.

### Preparar el paquete de datos — solo quien comparte el corpus

En Ubuntu o WSL, sitúate en la carpeta que contiene los datos completos del
proyecto. Detén los procesos que puedan escribir en esos datos antes de crear
la copia. Ejecuta:

```bash
tar --exclude='data/evaluation' --exclude='data/backups' \
  --exclude='data/processed/embeddings*' \
  -czf economic-history-data.tar.gz data databases/relational
sha256sum economic-history-data.tar.gz > economic-history-data.tar.gz.sha256
```

Comparte esos dos archivos por un medio adecuado para su tamaño. El paquete
contiene originales, metadatos, JSON, chunks y DuckDB. Los antiguos archivos
externos de embeddings se excluyen del paquete.
No contiene `.env`, claves, `.venv` ni los directorios nativos de Chroma.

La ruta nueva prepara el corpus completo en
`data/processed/chunks/structured_documents.jsonl`. Cuando ese archivo y su
resumen validado existen, el constructor lo selecciona automáticamente. Si no
existe, mantiene la compatibilidad con las seis entradas anteriores:

```text
data/processed/chunks/pdf_chunks.jsonl
data/processed/chunks/wikipedia_chunks_v2.jsonl
data/processed/chunks/wikipedia_chunks_v3_additions.jsonl
data/processed/chunks/wikipedia_chunks_v4_additions.jsonl
data/processed/chunks/wikipedia_historia_adiciones.jsonl
data/experiments/fuentes_catalogo/chunks/documentos.jsonl
```

La aplicación numérica necesita `databases/relational/economic_history.duckdb`.
Conserva también las bases de staging para las funciones que las consultan.
Los documentos originales y sus JSON sirven para revisar las fuentes y preparar
nuevos chunks; no necesitas archivos externos de embeddings para crear la base.

La base anterior `historia_04` tenía 35.665 segmentos. Ese recuento no corresponde
a la nueva extracción estructurada. Los totales nuevos deben tomarse del resumen
de chunks y del `ready.json` de la base terminada, sin asumir que coinciden.

## Recorrido actual — equipo ya instalado

**Personaliza los ejemplos:** `historia_articulos_02` es un nombre de base de
ejemplo y `8006` es el puerto usado actualmente en el equipo del proyecto.
Cada persona puede elegir otro nombre y un puerto libre. Usa el mismo nombre
al construir (`--nombre`), comprobar y arrancar (`--build`), y el mismo puerto
en `--port`, `RAG_PORT` y la URL del navegador. La ruta del proyecto también
depende de dónde lo hayas clonado. Estos valores no identifican un ordenador
concreto ni son requisitos para todos los usuarios.

Estos comandos son para Ubuntu, desde la raíz y con el entorno activado. Si la
indexación anterior sigue activa, espera a que termine o detenla con Ctrl+C en
su terminal antes de regenerar entradas. No borres bases anteriores.

```bash
source .venv/bin/activate
# Confirma que la ayuda incluye --solo-articulos:
python -m src.ingestion.wikipedia_structured --help
# Actualiza todos los artículos: no añadas --limit.
python -u -m src.ingestion.wikipedia_structured --actualizar --workers 3 --solo-articulos
cat data/processed/structured/wikipedia/resumen.json
python -u -m src.preprocessing.pdf_structure
python -u -m src.chunking.create_structured_chunks
cat data/processed/chunks/structured_documents.summary.json
# Solo después de validar los resúmenes; el nombre debe estar libre:
python -u -m src.embeddings.build_database --nombre historia_articulos_02
# Espera a «Base terminada» antes de continuar:
python -m src.setup.check_installation --build historia_articulos_02
python -u -m src.api.main --build historia_articulos_02 --port 8006
```

Abre [Economic History AI](http://127.0.0.1:8006/). Ejecuta los comandos de uno en
uno: no continúes tras un error. El proveedor de respuestas se configura en `.env`
como explica el apartado 6. Este recorrido no modifica DuckDB ni V1/V2.

En Windows PowerShell, sustituye la activación por:

```powershell
cd C:\Dev\caso_03_rag
.\.venv\Scripts\Activate.ps1
```

Los comandos `python -m ...` son iguales. Para consultar un resumen en PowerShell,
usa `Get-Content RUTA -Encoding UTF8` en lugar de `cat RUTA`.

## 1. Instalar herramientas del sistema

```bash
sudo apt update
sudo apt install -y git curl ca-certificates python3.12 python3.12-venv python3-pip libgomp1
python3.12 --version
uname -m
```

Si `python3.12` no está disponible, comprueba la versión de Ubuntu antes de
continuar. No sustituyas automáticamente Python 3.12 por Python 3.14: las ruedas
binarias y la compatibilidad de las dependencias pueden ser diferentes.

## 2. Clonar el repositorio y crear el entorno

```bash
git clone https://github.com/claudiaalozano/caso_03_rag.git
cd caso_03_rag
python3.12 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install --upgrade pip setuptools wheel
```

En las siguientes sesiones:

```bash
cd ~/caso_03_rag
source .venv/bin/activate
```

Adapta la ruta si clonaste el proyecto en otra carpeta.

## 3. Instalar las dependencias de Python

Para esta ruta CPU:

```bash
python -m pip install 'torch==2.15.0' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ubuntu.txt
python -m pip check
```

`requirements-ubuntu.txt` contiene las dependencias directas con las versiones
que usa el proyecto. `requirements.txt` conserva la exportación completa anterior.
Si una versión no tiene una distribución para tu plataforma, conserva el error
de pip y revisa sistema, arquitectura e índice: no cambies versiones al azar ni
continúes después de una instalación fallida.

La aceleración GPU es opcional. PyTorch y Ollama gestionan sus GPU de forma
independiente. Para NVIDIA o AMD utiliza las instrucciones oficiales de cada
producto para tu tarjeta; instalar CUDA no habilita una tarjeta AMD.

## 4. Importar el paquete del corpus

Coloca los dos archivos recibidos en la raíz del repositorio. Desde allí:

```bash
sha256sum -c economic-history-data.tar.gz.sha256
tar -tzf economic-history-data.tar.gz | head -n 25
tar -xzf economic-history-data.tar.gz
```

Este paso corresponde a una instalación nueva. La extracción puede sobrescribir
archivos con el mismo nombre: no la ejecutes sobre otro corpus de trabajo sin
hacer antes una copia. Usa el paquete preparado por el responsable del proyecto.

Comprueba los archivos principales:

```bash
ls databases/relational/economic_history.duckdb
ls data/processed/structured/wikipedia/estado.json
ls data/processed/structured/pdf
# Si recibiste también los chunks actuales:
ls data/processed/chunks/structured_documents.jsonl
ls data/processed/chunks/structured_documents.summary.json
```

Sin el paquete, puedes descargar nuevas referencias del catálogo, pero no
reproducir el corpus histórico completo con los archivos ignorados que faltan.

## 5. Descargar E5 y el reranker

Este comando requiere Internet, descarga los modelos y no genera vectores:

```bash
python -u -m src.setup.download_models
```

Se utilizan estas revisiones:

| Función | Modelo | Revisión |
|---|---|---|
| Embeddings, 384 dimensiones | `intfloat/multilingual-e5-small` | `614241f622f53c4eeff9890bdc4f31cfecc418b3` |
| Reranker | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | `1427fd652930e4ba29e8149678df786c240d8825` |

Se guardan en la caché de Hugging Face del usuario. La recuperación utiliza esa
caché en modo local. Descarga y ejecución deben usar el mismo usuario y entorno.
Si has exportado `HF_HUB_OFFLINE=1`, retíralo antes de descargar:

```bash
unset HF_HUB_OFFLINE
```

**Cambiar el modelo generativo no cambia los embeddings.** Los vectores del
corpus existente siguen siendo E5; usar un modelo generativo Qwen en Ollama no
convierte esos vectores en embeddings Qwen. Otro modelo de embeddings exigiría
un pipeline y una colección compatibles, independientes de los actuales.

## 6. Configurar el proveedor de respuestas

Crea tu archivo local de configuración una sola vez:

```bash
cp -n .env.example .env
chmod 600 .env
nano .env
```

No compartas ni subas `.env`. No hace falta ejecutar `source .env`: Python lo
lee automáticamente. Las variables exportadas con `export` tienen prioridad.
Elige **una** de las siguientes opciones.

### Opción A — Anthropic / Claude

En `.env`:

```dotenv
LLM_PROVIDER=anthropic
LLM_MODEL=claude-haiku-4-5-20251001
ANTHROPIC_API_KEY=TU_CLAVE_PERSONAL
LLM_TIMEOUT_SECONDS=300
RAG_BUILD=historia_articulos_02
RAG_PORT=8006
```

Utiliza un identificador de modelo disponible en tu cuenta. Cada pregunta con
evidencia puede requerir varias llamadas de pago para generación y verificación.
Si falta la clave, el backend no cambia silenciosamente a otro proveedor.
`CLAUDE_MODEL` se mantiene como alternativa heredada si `LLM_MODEL` no está definido.

### Opción B — Ollama local

Instala Ollama siguiendo su [documentación oficial para Linux](https://docs.ollama.com/linux).
Los comandos del instalador oficial pueden ejecutarse así:

```bash
curl -fsSL https://ollama.com/install.sh -o /tmp/install-ollama.sh
sh /tmp/install-ollama.sh
sudo systemctl enable --now ollama
curl --fail http://127.0.0.1:11434/api/tags
```

Si tu sistema no utiliza systemd, arráncalo en otra terminal con `ollama serve`
y mantenla abierta. No arranques dos servidores sobre el mismo puerto.

Descarga un modelo de texto, por ejemplo [Qwen3 4B](https://ollama.com/library/qwen3:4b):

```bash
ollama pull qwen3:4b
ollama list
```

En `.env`:

```dotenv
LLM_PROVIDER=ollama
LLM_MODEL=qwen3:4b
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_NUM_CTX=16384
OLLAMA_THINK=false
LLM_TIMEOUT_SECONDS=300
RAG_BUILD=historia_articulos_02
RAG_PORT=8006
```

No se necesita clave de Anthropic para esta opción. La aplicación llama a
`/api/chat` desde Python, sin herramientas ni búsquedas externas. Conserva el
servidor Ollama accesible en la dirección configurada.

`OLLAMA_NUM_CTX` debe permitir que quepan las instrucciones, los pasajes y la
respuesta; aumentarlo consume memoria. Un modelo pequeño puede omitir partes
de una pregunta o fallar al verificar JSON. Cambiar de proveedor exige evaluar
su fidelidad: no se desactivan controles para hacer que responda.

`OLLAMA_THINK` acepta `true`, `false` o un valor vacío para usar el ajuste del
modelo. La aplicación utiliza únicamente `message.content`, nunca el campo
`thinking`, como respuesta. Las respuestas vacías o cortadas por el límite de
tokens producen un error técnico; no se publican como respuestas verificadas.

## 6.1. Preparar documentos con capítulos y subsecciones

Si el paquete recibido ya contiene `structured_documents.jsonl` validado y sus
JSON originales, no necesitas repetir las descargas. Para preparar o ampliar
la estructura desde los documentos y artículos registrados, ejecuta en orden:

```bash
python -u -m src.ingestion.wikipedia_structured --descargar --workers 3 --solo-articulos
python -u -m src.preprocessing.pdf_structure
python -u -m src.chunking.create_structured_chunks
```

La primera orden utiliza directamente la API oficial de Wikipedia. No genera
un TXT intermedio por artículo. Guarda **un único JSON completo por artículo**, con todas sus secciones y
subsecciones dentro. Cada sección conserva título, texto, nivel, identificador,
padre y ruta jerárquica, además de ancla y URL. La procedencia incluye la URL
permanente y la revisión. No crea archivos independientes por sección con
`--solo-articulos`.
Elimina imágenes, pies de imagen, marcadores de notas, navegación y apartados
bibliográficos; conserva el texto de las secciones y los datos de las tablas.
Las exclusiones quedan registradas. Wikipedia siempre tiene `page: null`.

El corpus de artículos actualmente registrados es de 434 entradas. Puedes
exportar el TXT completo de lo disponible sin conectarte a Internet con:

```bash
python -u -m src.ingestion.wikipedia_structured --solo-articulos
```

El único TXT consolidado se guarda en:

```text
data/processed/structured/wikipedia/wikipedia_completo.txt
```

Incluye título, idioma, URL y el contenido de cada artículo. Si la descarga API
está incompleta, identifica claramente las copias locales usadas como respaldo;
no las presenta como extracciones nuevas por API. Las descargas se reanudan
según `estado.json`. Para volver a consultar revisiones actuales expresamente:

```bash
python -u -m src.ingestion.wikipedia_structured --actualizar --workers 3 --solo-articulos
```

Los documentos y los archivos auxiliares de PDF quedan organizados así:

```text
data/processed/structured/wikipedia/documents/<document_id>.json
data/processed/structured/pdf/documents/<document_id>.json
data/processed/structured/pdf/sections/<document_id>/<section_id>.json
```

En Wikipedia la jerarquía se representa con una lista `sections` dentro del
artículo: `section_title`, `text`, `section_level`, `parent_section_id` y
`section_path`. No es un conjunto de documentos separados ni un árbol con una
clave `subsections`: los campos de padre y nivel permiten reconstruir ese árbol.

Las copias antiguas de `wikipedia/sections/` y revisiones anteriores de
`documents/` pueden seguir en disco. No se eliminan automáticamente. El chunker
selecciona los artículos vigentes registrados en `estado.json`, no todos los JSON
que encuentre. No hace falta borrar esas copias para generar el corpus actual.

Tras Wikipedia, revisa `resumen.json`: `pending: 0`, `errors: {}` y
`complete: true`; con esta opción `section_json_files` debe ser `0`. Esto no
significa que falten secciones: están dentro de cada artículo. El último resumen
local registró 434 entradas, 433 artículos y una exclusión; es una referencia de
esa ejecución, no un total fijo para futuras descargas.

Los PDF conservan páginas físicas completas y sus intervalos de texto por
sección. Se utilizan los marcadores del PDF, contrastando el título con el texto
de la página. Los encabezados numerados sin marcadores se señalan para revisión.
Cuando no puede recuperarse una jerarquía, se mantiene la página sin inventar
capítulos. El orden nativo del texto evita la mezcla por coordenadas de columnas
que se ha observado en varios documentos; los gráficos y escaneos siguen
requiriendo revisión u OCR cuando no hay texto recuperable.

Los resúmenes de extracción están en los directorios `wikipedia` y `pdf`. El
chunker exige que ambas extracciones estén completas y no omite silenciosamente
artículos pendientes. Añade también los HTML de Reserva Federal ya extraídos.
Cada chunk conserva una sección y una página física como máximo. La cita final
publica la página **y** la jerarquía disponible, con enlace a la sección de
Wikipedia o a la página del PDF si se dispone de una URL.

La estructura nueva solo llega al recuperador después de crear otra base con
estos chunks. Las colecciones anteriores no cambian al extraer los documentos.

## 7. Generar la base de datos completa desde los chunks

**Ejecuta esta etapa solo cuando las extracciones y los chunks estén completos.**
No cambies los JSON ni los chunks mientras se construye una base. Cada ejecución
requiere un nombre de destino que todavía no exista.

En `src/embeddings` hay un único comando: **crear una base Chroma nueva**.
Calcula los embeddings E5 por lotes en memoria y los inserta directamente en
Chroma junto con textos, IDs y metadatos. No crea archivos `.npy`, checkpoints
ni manifiestos externos de embeddings. Los pesos del modelo descargados en el
paso 5 siguen siendo necesarios y permanecen en la caché de Hugging Face.

```bash
python -u -m src.embeddings.build_database --nombre historia_articulos_02
```

El constructor utiliza el corpus estructurado validado cuando está disponible.
En su ausencia, utiliza las seis entradas anteriores y exige que existan todas; no omite silenciosamente una ampliación ni añade archivos antiguos de
chunks solo porque aparezcan en la misma carpeta. Primero valida IDs,
procedencias y páginas. Después calcula segmentos de hasta 512 tokens con
solapamiento de 60, normaliza vectores de 384 dimensiones y comprueba su lectura
tras cada inserción. No llama al proveedor generativo ni modifica DuckDB.

Comprueba que termine y exista:

```bash
cat databases/vector_clean_historia_articulos_02/ready.json
```

`ready.json` es un marcador de integridad **dentro del directorio de la base**,
con recuentos y configuración; no contiene vectores. Solo aparece al finalizar.
Si se interrumpe el proceso, el destino sin ese marcador queda incompleto y
no se puede usar desde Flask. La construcción no se reanuda desde vectores
externos: se vuelve a calcular en una base con un nombre nuevo.

El corpus anterior partía de 23.360 chunks. Al limpiar y estructurar los
documentos cambian los recuentos: el chunker y el constructor informan los
valores realmente procesados. El nombre de la colección será
`economic_history_e5_clean_historia_articulos_02`.

Para usar un lote menor si falta memoria:

```bash
python -u -m src.embeddings.build_database --nombre ubuntu_lote6 --batch-size 6
```

Para incluir entradas distintas o una ampliación adicional, indica **todos**
los archivos que debe contener esa nueva base:

```bash
python -u -m src.embeddings.build_database --nombre corpus_propio \
  --chunks data/processed/chunks/pdf_chunks.jsonl \
           data/experiments/fuentes_catalogo/chunks/documentos.jsonl
```

Ese ejemplo contiene solo los dos archivos indicados. Para el corpus completo
estructurado más otra entrada, indica `structured_documents.jsonl` y el archivo
nuevo. Para la ruta anterior, enumera las seis entradas y el archivo nuevo.
Los IDs repetidos producen un error; los textos iguales con distinta procedencia
se contabilizan y conservan sus identificadores originales.

No se sobrescribe ninguna base existente. Para cada nueva versión elige otro
nombre y cambia `RAG_BUILD` o `--build` después de comprobar el resultado.

### 7.1. Comprobar que Chroma está completa

Después de «Base terminada», compara el recuento de Chroma con su marcador:

```bash
python - <<'PY'
import json
from pathlib import Path
import chromadb
from chromadb.config import Settings

path = Path("databases/vector_clean_historia_articulos_02")
ready = json.loads((path / "ready.json").read_text(encoding="utf-8"))
client = chromadb.PersistentClient(
    path=str(path), settings=Settings(anonymized_telemetry=False)
)
collection = client.get_collection(ready["collection"], embedding_function=None)
count = collection.count()
print("Colección:", ready["collection"])
print("Esperados:", ready["count"], "Guardados:", count)
if count != ready["count"]:
    raise SystemExit("ERROR: los recuentos no coinciden")
print("COMPLETA: recuento coincidente con la construcción validada")
PY
```

Este control no genera respuestas ni recalcula vectores. La validación de
vectores, dimensiones, normalización, textos y metadatos se realiza durante la
construcción. Un recuento correcto no demuestra la calidad de las respuestas.

Si falta `ready.json`, comprueba el nombre de la carpeta y la terminal del
constructor: puede seguir trabajando o haberse interrumpido. No crees el marcador
manualmente ni borres la base. El constructor actual no tiene opción de reanudar
una carpeta existente. Conserva el error original y usa un nombre nuevo si debes
reconstruirla. Para copiar una base terminada, conserva **toda su carpeta**, con
`chroma.sqlite3`, subcarpetas de índices y `ready.json`.

## 8. Comprobar la instalación sin generar respuestas

Para Anthropic:

```bash
python -m src.setup.check_installation --build historia_articulos_02
```

Para Ollama:

```bash
python -m src.setup.check_installation --build historia_articulos_02 --ollama
```

Se comprueban cachés de modelos, lectura de DuckDB y archivos de la colección.
En modo Ollama también se consulta la lista de modelos instalados. No se genera
texto. La presencia de una clave no certifica que la API de Anthropic funcione.

## 9. Arrancar la web

Cada usuario debe configurar en su propio `.env` el nombre de una base que ya
haya terminado de construir y un puerto libre de su equipo. Por ejemplo:

```dotenv
RAG_BUILD=historia_articulos_02
RAG_PORT=8006
```

Sustituye ambos valores si elegiste otros. `RAG_BUILD` es el nombre corto pasado
a `--nombre`, no la ruta ni el nombre completo de la colección. El puerto no
depende de la base: puede cambiar sin reconstruirla.

Con `.env` configurado:

```bash
python -u -m src.api.main
```

O indicando explícitamente la base y el puerto (estas opciones tienen prioridad
sobre `.env`; adapta los valores del ejemplo):

```bash
python -u -m src.api.main --build historia_articulos_02 --port 8006
```

Espera al mensaje `Running on ...` y abre la dirección que indique. Para el
puerto del ejemplo es [http://127.0.0.1:8006/](http://127.0.0.1:8006/).
`127.0.0.1` siempre apunta al ordenador desde el que abres el navegador; no
permite acceder a la instalación de otra persona. Si eliges otro puerto,
sustitúyelo también en las URL y en los comandos `curl`.

En otra terminal, para este ejemplo:

```bash
curl --fail http://127.0.0.1:8006/api/health
```

La respuesta muestra la colección, `llm_provider` y `llm_model`, sin claves ni
rutas internas. El estado confirma la configuración del proceso; no realiza
una llamada generativa al proveedor.

Si no configuras `RAG_BUILD` ni pasas `--build`, se conserva V1 por defecto y
necesitarás sus archivos en `databases/vector`. Sin `RAG_PORT` ni `--port`,
el puerto predeterminado es 8000. Si ya tienes la base `historia_04` reconstruida
en Ubuntu, puedes seleccionarla con `--build historia_04`.

Para detener la aplicación usa Ctrl+C. El servidor escucha solo en el equipo
local; este procedimiento no publica la aplicación en Internet.

## 10. Probar una pregunta y las fuentes

En otra terminal, este control fuera del dominio debe rechazarse sin llamar al LLM:

```bash
curl --fail-with-body http://127.0.0.1:8006/api/question \
  -H 'Content-Type: application/json' \
  --data '{"question":"¿Qué tiempo hace hoy?"}'
```

Para una prueba real de respuesta, que consume API si elegiste Anthropic:

```bash
curl --fail-with-body http://127.0.0.1:8006/api/question \
  -H 'Content-Type: application/json' \
  --data '{"question":"¿Qué dos instituciones se crearon en Bretton Woods?"}'
```

Revisa `text` y `passages`. Comprueba qué afirma cada frase, si las fuentes lo
respaldan y si responde todas las partes solicitadas. Una respuesta emitida no
es por sí sola una respuesta correcta. El rechazo documental es exactamente:

```text
No dispongo de evidencia suficiente para responder
```

Un HTTP 503 señala un fallo técnico del flujo o del proveedor; no prueba falta
de evidencia. Comprueba la terminal del servidor sin publicar credenciales.

## 11. Cambiar de modelo más adelante

Detén Flask, descarga el modelo deseado si es local y cambia estas variables.
Por ejemplo, para probar otro tamaño de Qwen3 en la terminal actual:

```bash
ollama pull qwen3:8b
export LLM_PROVIDER=ollama
export LLM_MODEL=qwen3:8b
python -u -m src.api.main --build historia_articulos_02 --port 8006
```

El tamaño debe ajustarse a la memoria de tu equipo. También puedes editar `.env`
en lugar de usar `export`. Reinicia Flask después de cualquier cambio.

Para volver a utilizar lo indicado en `.env`:

```bash
unset LLM_PROVIDER LLM_MODEL
python -u -m src.api.main
```

No hay que regenerar embeddings para cambiar el modelo generativo. El nombre
por sí solo no cambia de proveedor: `LLM_PROVIDER` y `LLM_MODEL` deben corresponder.

### Variables disponibles

| Variable | Uso |
|---|---|
| `LLM_PROVIDER` | `anthropic` u `ollama`; predeterminado `anthropic` |
| `LLM_MODEL` | Modelo de redacción y verificación |
| `ANTHROPIC_API_KEY` | Clave privada, solo para Anthropic |
| `CLAUDE_MODEL` | Nombre heredado si no se define `LLM_MODEL` con Anthropic |
| `LLM_TIMEOUT_SECONDS` | Espera por llamada: 60 s Anthropic / 300 s Ollama por defecto |
| `OLLAMA_BASE_URL` | Dirección del servidor; predeterminado `http://127.0.0.1:11434` |
| `OLLAMA_NUM_CTX` | Contexto de Ollama; predeterminado 16.384 tokens |
| `OLLAMA_THINK` | Vacío, `true` o `false`; sin valor utiliza el ajuste del modelo |
| `RAG_BUILD` | Nombre corto de una reconstrucción; vacío mantiene V1 |
| `RAG_PORT` | Puerto de Flask, predeterminado 8000 |
| `RAG_DEBUG` | Depuración local; mantener `0` normalmente |

## 12. Ampliar el corpus — opcional, después de probar la instalación

No necesitas repetir estas etapas si ya recibiste los chunks validados. Los
extractores y los generadores de chunks pueden reescribir sus salidas; trabaja
con una copia del corpus si quieres conservar intacto el paquete de referencia.
No modifiques los chunks mientras se está construyendo la base.

### 12.1. Descargar referencias del catálogo

```bash
python -u -m src.ingestion.fuentes_catalogo auditar
python -u -m src.ingestion.fuentes_catalogo descargar --grupo wikipedia_en
python -u -m src.ingestion.fuentes_catalogo descargar --grupo wikipedia_es
python -u -m src.ingestion.fuentes_catalogo descargar --grupo web_federalreservehistory
python -u -m src.ingestion.fuentes_catalogo descargar --grupo pdf
```

Revisa `data/experiments/fuentes_catalogo/errores.json`. Un 403 o una página
inexistente no se considera una descarga válida. Hay fuentes del FMI que
quedaron pendientes por 403; no se presentan como disponibles.

### 12.2. Extraer Wikipedia y PDF con jerarquía

```bash
python -u -m src.ingestion.wikipedia_structured --descargar --workers 3 --solo-articulos
python -u -m src.preprocessing.pdf_structure
```

Revisa los resúmenes y avisos descritos en el paso 6.1. En las nuevas descargas
de Wikipedia del catálogo también se guarda directamente JSON desde la API;
los TXT antiguos se conservan como originales.

Para otros HTML del catálogo puedes utilizar `extract_fuentes_catalogo` y
`validate_fuentes_catalogo`. El extractor PDF del catálogo y `extract_pdf` también
utilizan el mismo módulo de jerarquía. Los PDF sin texto necesitan OCR y los
capítulos detectados de forma heurística necesitan revisión.

### 12.3. Generar chunks con procedencia completa

```bash
python -u -m src.chunking.create_structured_chunks
```

Hasta 550 palabras con solapamiento de 90, sin cruzar páginas ni secciones.
Las procedencias compartidas y los intervalos exactos de las páginas se conservan.

### 12.4. Generar otra base completa

Después de validar los nuevos chunks, construye de nuevo la base completa:

```bash
python -u -m src.embeddings.build_database --nombre historia_articulos_03
python -u -m src.api.main --build historia_articulos_03 --port 8006
```

El primer comando calcula E5 e indexa directamente. No existe una etapa separada
que guarde embeddings fuera de la base. Si añadiste otro archivo de chunks sin integrarlo en el corpus estructurado,
utiliza `--chunks` e incluye todas las entradas que deban formar parte de la base. El comando de generación no extrae documentos
ni crea chunks automáticamente.

La base anterior se conserva. Selecciona la nueva tras evaluar sus resultados.
Cambiar la colección no cambia automáticamente los indicadores ni los datos
numéricos de DuckDB.

### Datos estadísticos

Las descargas estadísticas se pueden solicitar por separado, por ejemplo:

```bash
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/banco_mundial
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/fmi_weo
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/eurostat
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/fred
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/maddison
python -u -m src.ingestion.fuentes_catalogo descargar --grupo serie/jst
```

Descargarlas no las incorpora a DuckDB. Los módulos de `src/tabular` son
cargadores para esquemas y archivos concretos: no existe un comando universal
que importe cualquier serie del catálogo. No los ejecutes sobre una base de
referencia sin validar antes el esquema, indicador, unidades y años. Para probar
la web utiliza la base proporcionada; no hace falta volver a cargarla.

## Estructura del código

```text
src/
  api/            Flask, adaptación HTTP y selección de colección.
  rag/            Recuperación híbrida, proveedor LLM y verificación.
  economics/      Consultas DuckDB, países, series y análisis de gobiernos.
  frontend/       HTML, CSS, JavaScript y librerías locales con licencias.
  setup/          Descarga de modelos y comprobación de instalación.
  config/         Modelos, revisiones y ubicaciones compartidas.
  ingestion/      Descarga de documentos y datos de staging.
  preprocessing/ Extracción estructurada y validación documental.
  chunking/       Fragmentación de documentos, páginas y secciones.
  embeddings/     Único constructor de Chroma desde chunks; E5 en memoria.
  tabular/        Normalización y carga estadística.
```

Los chats se guardan localmente en el navegador y dependen del puerto. La API
recibe solo la pregunta actual, sin contexto conversacional acumulado. Las
claves permanecen en el backend. El frontend no consulta directamente las bases
ni el proveedor generativo.

Referencias técnicas: [API Chat de Ollama](https://docs.ollama.com/api/chat),
[configuración de thinking](https://docs.ollama.com/capabilities/thinking),
[Messages API de Anthropic](https://platform.claude.com/docs/en/api/messages/create).
