"""Carga aislada del pipeline E5 para no compartir su configuración mutable."""
import importlib.util
from pathlib import Path


def load_base():
    path = Path(__file__).with_name('generate_embeddings_v2.py')
    spec = importlib.util.spec_from_file_location('embedding_pipeline_v2', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
