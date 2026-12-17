"""Proveedor de generación y verificación configurable solo en el backend."""
import math
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import requests
from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    provider: str
    model: str
    timeout: float
    ollama_url: str
    ollama_context: int
    ollama_think: bool | None


@lru_cache(maxsize=1)
def settings():
    load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)
    provider = os.getenv('LLM_PROVIDER', 'anthropic').strip().lower()
    if provider not in ('anthropic', 'ollama'):
        raise ValueError('LLM_PROVIDER debe ser anthropic u ollama')
    default = os.getenv('CLAUDE_MODEL', 'claude-haiku-4-5-20251001') if provider == 'anthropic' else ''
    model = os.getenv('LLM_MODEL', default).strip()
    if not model:
        raise ValueError('Configura LLM_MODEL con el nombre del modelo del proveedor')
    timeout = float(os.getenv('LLM_TIMEOUT_SECONDS', '60' if provider == 'anthropic' else '300'))
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('LLM_TIMEOUT_SECONDS debe ser un número positivo finito')
    url = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').rstrip('/')
    context = 16384
    think = None
    if provider == 'ollama':
        parsed = urlsplit(url)
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname
                or parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise ValueError('OLLAMA_BASE_URL debe ser una URL HTTP sin credenciales ni parámetros')
        context = int(os.getenv('OLLAMA_NUM_CTX', '16384'))
        if context <= 0:
            raise ValueError('OLLAMA_NUM_CTX debe ser un entero positivo')
        raw = os.getenv('OLLAMA_THINK', '').strip().lower()
        if raw not in ('', 'true', 'false'):
            raise ValueError('OLLAMA_THINK debe estar vacío o ser true o false')
        think = None if not raw else raw == 'true'
    return Settings(provider, model, timeout, url, context, think)


@lru_cache(maxsize=4)
def anthropic_client(timeout):
    import anthropic
    if not os.getenv('ANTHROPIC_API_KEY'):
        raise RuntimeError('Falta ANTHROPIC_API_KEY para el proveedor anthropic')
    return anthropic.Anthropic(timeout=timeout, max_retries=1)


@lru_cache(maxsize=1)
def ollama_session():
    session = requests.Session()
    # Las peticiones al servidor local no deben pasar por un proxy del entorno.
    session.trust_env = False
    return session


def generate(system_prompt, user_content, max_tokens=800):
    config = settings()
    if config.provider == 'anthropic':
        message = anthropic_client(config.timeout).messages.create(
            model=config.model, max_tokens=max_tokens, system=system_prompt,
            messages=[{'role': 'user', 'content': user_content}])
        text = '\n'.join(b.text for b in message.content if b.type == 'text').strip()
        if message.stop_reason != 'end_turn' or not text:
            raise RuntimeError('Respuesta incompleta del proveedor')
        return text

    payload = dict(model=config.model, stream=False,
                   messages=[{'role': 'system', 'content': system_prompt},
                             {'role': 'user', 'content': user_content}],
                   options=dict(num_predict=max_tokens, num_ctx=config.ollama_context))
    if config.ollama_think is not None:
        payload['think'] = config.ollama_think
    with ollama_session().post(config.ollama_url + '/api/chat', json=payload,
                              timeout=(min(10, config.timeout), config.timeout)) as response:
        response.raise_for_status()
        result = response.json()
    if not isinstance(result, dict) or result.get('error'):
        raise RuntimeError('Respuesta inválida del proveedor Ollama')
    message = result.get('message')
    text = message.get('content') if isinstance(message, dict) else None
    if (result.get('done') is not True or result.get('done_reason') != 'stop'
            or not isinstance(text, str) or not text.strip() or message.get('tool_calls')):
        raise RuntimeError('Respuesta incompleta del proveedor Ollama')
    # El campo thinking no se usa como respuesta ni como evidencia documental.
    return text.strip()
