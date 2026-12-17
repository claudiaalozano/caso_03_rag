# Aplicación local en Ubuntu

Las instrucciones completas y ordenadas están en el [README](../README.md):
instalación, datos compartidos, descarga de modelos, configuración, construcción
de Chroma y arranque.

Con el entorno y los datos ya preparados:

```bash
source .venv/bin/activate
python -u -m src.api.main --build ubuntu_01 --port 8005
```

Abre http://127.0.0.1:8005/. Si tu reconstrucción se llama `historia_04`, usa
`--build historia_04`. El nombre debe corresponder a una base terminada.

La aplicación lee `.env`; `.env.example` muestra las variables disponibles.
`LLM_PROVIDER` selecciona `anthropic` u `ollama` y `LLM_MODEL` el modelo utilizado
para redactar y verificar. El cambio no altera los embeddings E5.

```bash
curl --fail http://127.0.0.1:8005/api/health
```

El estado muestra colección, proveedor y modelo, sin claves. Las variables
exportadas en la terminal tienen prioridad sobre `.env`. Reinicia Flask después
de cambiar la configuración.

Los argumentos `--build` y `--port` tienen prioridad sobre `RAG_BUILD` y
`RAG_PORT`. Sin argumento ni variable, los valores predeterminados son V1 y
8000. La colección elegida se consulta mediante una copia temporal; no se
modifica la original. Las consultas de la web mantienen DuckDB en modo lectura.

El historial vive en el navegador y depende del puerto. La API solo recibe la
pregunta actual. Las respuestas y verificaciones con Anthropic pueden consumir
varias llamadas de pago. La interfaz mantiene sus recursos y licencias en
`src/frontend`.
