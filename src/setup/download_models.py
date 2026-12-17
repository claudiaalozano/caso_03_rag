"""Descarga los modelos de recuperación; no genera vectores ni llama al LLM."""
from huggingface_hub import snapshot_download

from src.config import (
    EMBEDDING_MODEL, EMBEDDING_REVISION, RERANKER_MODEL, RERANKER_REVISION,
)


def main():
    for model, revision in ((EMBEDDING_MODEL, EMBEDDING_REVISION),
                            (RERANKER_MODEL, RERANKER_REVISION)):
        print('Descargando', model, revision, flush=True)
        snapshot_download(repo_id=model, revision=revision)
    print('Modelos locales preparados. No se han generado embeddings.')


if __name__ == '__main__':
    main()
