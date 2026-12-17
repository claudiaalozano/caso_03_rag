# Aplicación local

Desde la raíz del proyecto, en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m src.api.main --build historia_04 --port 8005
```

Espera a que aparezca `Running on http://127.0.0.1:8005` y abre
http://127.0.0.1:8005/. Mantén la terminal abierta. Ctrl+C detiene el servidor.
La carga inicial de los modelos puede tardar.

Sin `--build`, la aplicación mantiene V1 y el puerto 8000 por defecto:

```powershell
.\.venv\Scripts\python.exe -m src.api.main
```

GET /api/health muestra la colección configurada. La selección de otra base se
hace al arrancar un proceso nuevo; no cambia el valor por defecto ni reconstruye
colecciones. El antiguo comando `src.evaluation.inspect_rag` se sustituye por
`src.api.main --build NOMBRE --port PUERTO`.

## Organización

La interfaz está en `src/frontend`, el servidor en `src/api`, el motor RAG en
`src/rag` y las consultas estadísticas en `src/economics`.

Para usar el motor desde Python:

```python
from src.rag.rag_documental import ask_rag
```

## Datos y seguridad

La configuración de Anthropic se lee del entorno o del archivo local `.env`.
La clave no se envía al navegador. Las dependencias se conservan en
`requirements.txt`; no es necesario reinstalarlas para esta reorganización.

Las consultas utilizan DuckDB en modo lectura. Chroma se consulta sobre una
copia temporal para evitar escrituras en las bases originales. Los modelos
locales se cargan una vez por proceso. Claude recibe la pregunta y la evidencia
seleccionada; la generación y la verificación pueden consumir varias llamadas
de pago. No recibe todos los vectores.

El historial se conserva en el navegador y depende del origen, incluido el puerto.
Cada petición contiene solo la pregunta actual. El backend no mantiene contexto
conversacional entre preguntas.

POST /api/question acepta una única clave `question`, con un máximo de 1.500
caracteres y 12 KiB por cuerpo JSON. Las fuentes publicadas corresponden a las
citas verificadas. La interfaz mantiene Markdown seguro y sus dependencias
locales con licencias en `src/frontend/vendor`.
