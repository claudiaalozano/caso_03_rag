# Diagnosticar una respuesta y reconstruir ChromaDB en PowerShell

Ejecuta cada bloque en la misma terminal de VS Code. Detente si un comando da error. El servidor habitual usa V1 en el puerto 8000. La reconstrucción se sirve en un proceso aparte en el 8001. Puedes mantener ambos abiertos. Reinicia cualquier proceso anterior para cargar los cambios de código.

## 1. Preparar la terminal

```powershell
Set-Location 'C:\Dev\caso_03_rag'
$python = '.\.venv\Scripts\python.exe'
$pregunta = '¿Cuáles fueron las causas de la Gran Depresión de 1929?'
$base = 'piloto_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
$base
& $python -m src.embeddings.check_anthropic_config
```

Guarda el nombre impreso por `$base` para volver a abrir esa construcción. La última orden comprueba la presencia de la clave en el entorno sin imprimirla ni verificar el acceso remoto. Solo necesitarás la clave para los pasos que invocan Claude. No la pegues en el código ni en el historial de PowerShell.

## 2. Aislar el problema en V1

```powershell
& $python -X utf8 -u -m src.evaluation.inspect_rag --inspect $pregunta
```

Esta orden carga los modelos locales y busca en una copia temporal de V1. La primera carga puede tardar. Revisa las fuentes F1, F2 y siguientes. Comprueba si hay texto que explique el origen, si distingue hipótesis de hechos y si solo habla de consecuencias. Una coincidencia de título no basta. La numeración se asigna por consulta y puede variar.

Si quieres averiguar dónde se produce el rechazo en el flujo real, utiliza esta orden opcional de pago.

```powershell
& $python -X utf8 -u -m src.evaluation.inspect_rag --ask $pregunta
```

Ejecuta la petición de Flask en el propio proceso. Puede realizar varias llamadas a Anthropic para redactar, verificar y reparar. La traza local puede incluir la pregunta, textos y razones del auditor. Evita compartirla sin revisar. Una lista de contexto vacía apunta a la recuperación. Si hay contexto, revisa el borrador, las citas y el dictamen. Si el auditor aprueba la respuesta pero Flask la rechaza, busca mensajes de texto o fuente no publicables. Un HTTP 503 es un fallo técnico.

## 3. Comprobar el código y los archivos

```powershell
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Revisa las pruebas antes de continuar' }
& $python -m src.embeddings.rebuild_chroma --check
if ($LASTEXITCODE -ne 0) { throw 'Revisa los archivos antes de continuar' }
```

El segundo comando comprueba hashes, modelo, revisión, segmentos, IDs, metadatos, dimensiones y normalización. Para el corpus actual se esperan 15.664 registros de V2, 1.788 de la ampliación V3 y 653 de la ampliación V4. Son 18.105 en total. Las adiciones contienen únicamente los artículos nuevos. Se usa V2 por su segmentación con páginas y secciones. V4 se había construido sobre V1, por eso su recuento difiere.

## 4. Crear otra base desde cero

```powershell
& $python -u -m src.embeddings.rebuild_chroma --create $base
if ($LASTEXITCODE -ne 0) { throw 'Construcción incompleta. No uses esta carpeta' }
Get-Content ".\databases\vector_clean_$base\ready.json"
```

Se crea un índice Chroma vacío y se cargan los archivos E5 validados, sin leer las colecciones antiguas ni cambiar DuckDB. El programa comprueba por ID los textos, metadatos y vectores almacenados. Solo escribe `ready.json` al completar la carga. Si se interrumpe, elige otro nombre para el siguiente intento. Nunca borres una carpeta para repetir el proceso.

Se reutilizan los vectores E5 de 384 dimensiones. Si cambian los textos o el modelo habrá que generar archivos de embeddings nuevos para ese corpus y usar el mismo modelo para las consultas. La clave de Anthropic sirve para la redacción y la auditoría. [Anthropic explica las opciones para embeddings](https://platform.claude.com/docs/en/build-with-claude/embeddings). Voyage AI por API requiere otra clave y enviaría los textos al proveedor.

## 5. Comparar y abrir la web

```powershell
& $python -X utf8 -u -m src.evaluation.inspect_rag --build $base --inspect $pregunta
```

Compara los pasajes con el paso 2 antes de gastar en generación. Para repetir el diagnóstico completo de pago añade la opción de la nueva base.

```powershell
& $python -X utf8 -u -m src.evaluation.inspect_rag --build $base --ask $pregunta
```

Para usar la web abre el servidor y deja esa terminal en ejecución.

```powershell
& $python -u -m src.evaluation.inspect_rag --build $base --serve 8001
```

En otra terminal, cuando Flask esté escuchando, consulta la colección y abre la interfaz.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8001/api/health'
Start-Process 'http://127.0.0.1:8001/'
```

Comprueba que el nombre lleva el sufijo elegido. Las preguntas documentales desde el navegador pueden generar consumo de Anthropic. Prueba también preguntas conocidas de otros periodos y un control fuera del corpus. Revisa las citas antes de considerar un cambio permanente.

## 6. Volver a V1

Detén el proceso del puerto 8001 con Ctrl+C. Si V1 ya estaba en marcha, abre http://127.0.0.1:8000/. Si necesitas iniciarla o cargar el código nuevo, detén primero el servidor anterior de ese puerto y ejecuta desde la raíz del proyecto lo siguiente.

```powershell
.\.venv\Scripts\python.exe -u -m src.api.main
```

La selección temporal termina al cerrar el proceso. Para abrir después una base ya construida, asigna a `$base` el nombre que guardaste y repite únicamente el paso 5.
