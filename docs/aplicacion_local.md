# Economic History AI

## Arranque desde VS Code

Abre la carpeta del proyecto y ejecuta estos comandos en la terminal PowerShell de VS Code.

```powershell
Set-Location C:\Dev\caso_03_rag
.\.venv\Scripts\python.exe -m src.api.main
```

Abre [Economic History AI](http://127.0.0.1:8000/) en Chrome. Si tenías abierta la versión anterior, recarga la pestaña. Mantén la terminal abierta y pulsa Ctrl+C para detener Flask. El servidor de desarrollo solo escucha en este equipo.

Para instalar las dependencias de la aplicación en el entorno existente del RAG ejecuta una vez `.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt`. La clave de Anthropic se carga desde el entorno o el archivo local `.env`. No la incluyas en el frontend.

## Consultas y privacidad

- Envía con Enter. Shift+Enter añade una línea.
- La web guarda los chats en el almacenamiento local del navegador. Otras personas con acceso al mismo perfil pueden leerlos. Si cambias de puerto, host o navegador, el historial visible cambia.
- El servidor recibe solo la pregunta actual. Incluye país, periodo e indicador en cada consulta.
- La primera consulta documental carga los modelos locales y crea una copia temporal privada del directorio vectorial para que Chroma no escriba en los originales. Se necesita espacio libre para la copia. Mantén el índice en reposo durante la copia y reinicia el servidor si cambia.
- El servidor consulta la colección `economic_history_e5_v1`. Usa un máximo de cinco fragmentos después del reranking. Si faltan secciones en V1, solo muestra los encabezados que coinciden con el título, la revisión y una ubicación inequívoca del pasaje en los JSON locales.
- Pulsa una cita para desplegar su fragmento. Los enlaces los proporciona la ficha de la fuente. Copiar una respuesta incluye las referencias y evita copiar los fragmentos extensos de la evidencia.
- Para las cifras usa los resolutores de DuckDB en modo lectura. En consultas numéricas y mixtas la serie estadística tiene la referencia [F1]. En las mixtas, los documentos empiezan en [F2].
- Solo con evidencia previa, el backend envía a Claude la pregunta, los textos seleccionados y sus referencias. Para verificar también envía el borrador. Cada consulta respaldada puede consumir varias llamadas de pago. No envía el historial ni los vectores.
- El servidor comprueba referencias, cifras de la serie y validación del verificador. La revisión de significado mediante un modelo puede equivocarse. Consulta los fragmentos citados para contrastar la interpretación. Los rechazos previos a la generación no consumen llamadas de Claude.

## API y pruebas

`GET /api/health` indica si Flask responde y muestra el nombre de la colección configurada. La disponibilidad de los modelos y de Claude se comprueba al consultar.

`POST /api/question` recibe un objeto JSON con una única clave `question` y devuelve `text` y `passages`. Límite de 1.500 caracteres y 12 KiB por cuerpo JSON.

Para probar Flask sin llamadas de pago ejecuta `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_api.py -v`. Las pruebas usan el cliente de Flask, DuckDB real y simulaciones de la recuperación documental y de Claude.

La interfaz sirve copias locales de markdown-it 15.1.0 y DOMPurify 3.5.1 con sus licencias en `frontend/vendor/`. Desactiva el HTML incrustado, los enlaces y las imágenes del Markdown. Después filtra el resultado a una lista de etiquetas sin atributos y construye las citas como botones desde las fuentes verificadas. Para probar el formato y la sanitización en Chrome ejecuta `.\.venv\Scripts\python.exe tests\check_markdown_browser.py`.
