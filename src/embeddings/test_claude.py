
import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("ANTHROPIC_API_KEY"):
    raise RuntimeError("No se encontro ANTHROPIC_API_KEY")

client = anthropic.Anthropic(
    timeout=30.0,
    max_retries=0
)

try:
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=60,
        messages=[
            {
                "role": "user",
                "content": "Responde solamente: Conexion correcta."
            }
        ]
    )

    print("\nRESPUESTA DE CLAUDE:")
    for block in response.content:
        if block.type == "text":
            print(block.text)

    print("\nMODELO:", response.model)
    print("Tokens entrada:", response.usage.input_tokens)
    print("Tokens salida:", response.usage.output_tokens)

except anthropic.AuthenticationError:
    print("ERROR: La clave API no es valida o esta revocada.")

except anthropic.PermissionDeniedError:
    print("ERROR: La clave no tiene permisos suficientes.")

except anthropic.RateLimitError:
    print("ERROR: Se ha alcanzado un limite de uso.")

except anthropic.APIStatusError as error:
    print("ERROR HTTP:", error.status_code)
    print("Revisa la configuracion y facturacion en Anthropic.")

except anthropic.APIConnectionError:
    print("ERROR: No se pudo establecer conexion con Anthropic.")
