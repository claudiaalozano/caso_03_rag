"""Configuración compartida de modelos y ubicaciones del proyecto."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EMBEDDING_MODEL = 'intfloat/multilingual-e5-small'
EMBEDDING_REVISION = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
EMBEDDING_DIMENSION = 384
EMBEDDING_LIMIT = 512
EMBEDDING_OVERLAP = 60
RERANKER_MODEL = 'cross-encoder/mmarco-mMiniLMv2-L12-H384-v1'
RERANKER_REVISION = '1427fd652930e4ba29e8149678df786c240d8825'


def destination(name, root=ROOT):
    if not re.fullmatch('[a-z][a-z0-9_]{0,30}', name):
        raise ValueError('Usa un nombre corto en minúsculas, sin rutas.')
    return root / 'databases' / ('vector_clean_' + name), 'economic_history_e5_clean_' + name
