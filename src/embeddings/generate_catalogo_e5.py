"""Embeddings E5 de la ampliación validada, sin modificar ChromaDB."""
import argparse
import json
from collections import Counter
from itertools import zip_longest

import numpy as np

from src.embeddings.catalogo_inputs import prepare
from src.embeddings.generate_wikipedia_embeddings_v3 import load_base
from src.ingestion import fuentes_catalogo as catalog
from src.chunking.create_fuentes_catalogo_chunks import OUTPUT as CHUNKS

OUT = catalog.ROOT / 'data/processed/embeddings_fuentes_catalogo_e5'


def segment_records(base, tokenizer, chunks):
    for row in chunks:
        meta = row['metadata']
        context = 'passage: '+row['prefix']
        for i,(text,start,end,left,right,length) in enumerate(base.segments(tokenizer,context,row['text'])):
            yield dict(id=f"{meta['chunk_id']}_s{i}",text=text,prefix=context,
                metadata=dict(meta,segment_index=i),token_start=start,token_end=end,
                input_tokens=length,segment_char_start=left,segment_char_end=right)


def validate(base, chunks, tokenizer):
    ids=set()
    maximum=0
    types=Counter()
    filenames=set()
    current=None
    path=OUT/'manifest.jsonl'
    with path.open(encoding='utf-8') as stream:
        for expected,saved in zip_longest(segment_records(base,tokenizer,chunks),map(json.loads,stream)):
            if expected is None or saved is None or any(saved.get(k)!=v for k,v in expected.items()):
                raise ValueError('El manifiesto no reproduce los segmentos originales')
            if saved['id'] in ids:
                raise ValueError('ID duplicado')
            shard,offset=divmod(len(ids),base.SHARD)
            name=f'vectors_{shard:04d}.npy'
            if saved['vector_file']!=name or saved['vector_row']!=offset:
                raise ValueError('Orden vectorial incorrecto')
            if current!=name:
                array=np.load(OUT/name,allow_pickle=False)
                base.check_vectors(array,len(array))
                filenames.add(name)
                current=name
            if base.digest(array[offset].tobytes())!=saved['vector_sha256']:
                raise ValueError('Hash del vector incorrecto')
            ids.add(saved['id'])
            maximum=max(maximum,saved['input_tokens'])
            types[saved['metadata']['document_type']]+=1
    if not ids or len(array)!=offset+1 or filenames!={p.name for p in OUT.glob('vectors_*.npy')}:
        raise ValueError('Archivos vectoriales incompletos o sobrantes')
    summary=dict(model=base.MODEL,revision=base.REVISION,dimension=base.DIM,dtype='float32',
                 normalized=True,original_chunks=len(chunks),unique_ids=len(ids),
                 segments=dict(types),max_input_tokens=maximum,limit=base.LIMIT,
                 overlap_tokens=base.OVERLAP,shards=len(filenames),
                 input_chunks_path=CHUNKS.relative_to(catalog.ROOT).as_posix(),
                 input_sha256=base.digest(CHUNKS.read_bytes()),
                 manifest_sha256=base.digest(path.read_bytes()))
    catalog.save(OUT/'summary.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
    print('Embeddings E5 generados y validados. ChromaDB no se ha modificado.',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--generar',action='store_true')
    mode.add_argument('--validar',action='store_true')
    args=parser.parse_args()
    chunks=prepare()
    print('Chunks preparados',len(chunks),flush=True)
    print('Modelo intfloat/multilingual-e5-small · 384 dimensiones · 512 tokens · overlap 60',flush=True)
    if not args.generar and not args.validar:
        print('Comprobación completada. No se han generado vectores.',flush=True)
        return
    base=load_base()
    base.OUT=OUT
    base.records=lambda tokenizer:segment_records(base,tokenizer,chunks)
    model=base.load_model()
    if args.generar:
        base.generate(model)
    validate(base,chunks,model.tokenizer)


if __name__=='__main__':
    main()
