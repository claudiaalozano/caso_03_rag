"""Embeddings Qwen3 de los chunks nuevos del catálogo, sin indexación."""
import argparse
import json
from collections import Counter
from itertools import zip_longest

import numpy as np

from src.embeddings import generate_qwen3 as qwen
from src.ingestion import fuentes_catalogo as catalog
from src.chunking.create_fuentes_catalogo_chunks import OUTPUT

OUT = qwen.base.DATA / 'embeddings_fuentes_catalogo_qwen3'


def prepare():
    from src.embeddings.catalogo_inputs import prepare as read_inputs
    return read_inputs(OUTPUT)


def validate(rows):
    summary=catalog.read(OUT/'summary.json')
    path=OUT/'manifest.jsonl'
    if summary['model']!=qwen.MODEL or summary['dimension']!=1024 or summary['count']!=len(rows):
        raise ValueError('Modelo, dimensión o recuento incompatible')
    if catalog.digest(path.read_bytes())!=summary['manifest_sha256']:
        raise ValueError('Manifiesto alterado')
    seen=set()
    cached_name=None
    with path.open(encoding='utf-8') as stream:
        for expected,saved in zip_longest(rows,map(json.loads,stream)):
            if expected is None or saved is None:
                raise ValueError('Longitud del manifiesto incorrecta')
            if (saved['id'] in seen or saved['id']!=expected['id'] or saved['text']!=expected['text']
                    or saved['metadata']!=expected['metadata']
                    or saved['input_text']!=expected['prefix']+expected['text']):
                raise ValueError('Manifiesto sin correspondencia con los chunks')
            seen.add(saved['id'])
            file=OUT/saved['vector_file']
            if not file.resolve().is_relative_to(OUT.resolve()):
                raise ValueError('Ruta vectorial fuera de la carpeta de resultados')
            if cached_name!=str(file):
                array=np.load(file,allow_pickle=False)
                if (array.dtype!=np.float32 or array.ndim!=2 or array.shape[1]!=1024
                        or not np.isfinite(array).all()
                        or not np.allclose(np.linalg.norm(array,axis=1),1,atol=1e-5)):
                    raise ValueError('Lote vectorial inválido')
                cached_name=str(file)
            if catalog.digest(array[saved['vector_row']].tobytes())!=saved['vector_sha256']:
                raise ValueError('No coincide el vector del segmento')
    print('Embeddings validados',len(seen),'dimensión 1024, normalizados',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--generar',action='store_true')
    mode.add_argument('--validar',action='store_true')
    parser.add_argument('--dispositivo',choices=('cpu','cuda'),default='cpu')
    args=parser.parse_args()
    rows=prepare()
    print('Chunks preparados',len(rows),flush=True)
    print('Tipos',dict(Counter(r['metadata']['document_type'] for r in rows)),flush=True)
    if args.generar:
        qwen.OUT=OUT
        qwen.generate(rows,device=args.dispositivo)
        validate(rows)
    elif args.validar:
        validate(rows)
    else:
        print('Comprobación completada. No se han generado vectores.',flush=True)


if __name__=='__main__':
    main()
