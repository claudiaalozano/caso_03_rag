
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("ANTHROPIC_API_KEY")

if not api_key:
    print("ERROR: No se encontro ANTHROPIC_API_KEY en .env")
else:
    print("Configuracion de Claude encontrada correctamente.")
    print("La clave no se mostrara por seguridad.")
    print("No se ha realizado ninguna llamada de pago.")
