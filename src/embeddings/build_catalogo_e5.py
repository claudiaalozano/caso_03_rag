"""Comprueba la unión E5 y construye una base independiente si se solicita."""
import argparse
import json
from collections import Counter, defaultdict

import numpy as np

from src.embeddings import rebuild_chroma as rebuild
from src.embeddings import generate_catalogo_e5 as additions
from src.embeddings import generate_embeddings_v2 as base
from src.embeddings.catalogo_inputs import prepare
from src.ingestion import ampliar_historia as history
from src.ingestion import fuentes_catalogo as catalog


def new_records():
    summary=catalog.read(additions.OUT/'summary.json')
    if (summary['model'],summary['revision'],summary['dimension'],summary['normalized']) != (
            base.MODEL,base.REVISION,base.DIM,True):
        raise ValueError('Modelo de embeddings incompatible')
    if catalog.digest(additions.CHUNKS.read_bytes())!=summary['input_sha256']:
        raise ValueError('Chunks alterados después de generar los vectores')
    manifest=additions.OUT/'manifest.jsonl'
    if catalog.digest(manifest.read_bytes())!=summary['manifest_sha256']:
        raise ValueError('Manifiesto de la ampliación alterado')
    chunks={r['metadata']['chunk_id']:r for r in prepare()}
    seen=set()
    previous={}
    loaded=None
    files=set()
    count=0
    with manifest.open(encoding='utf-8') as stream:
        for row in map(json.loads,stream):
            meta=row['metadata']
            cid=meta['chunk_id']
            source=chunks[cid]
            index=meta['segment_index']
            left,right=row['segment_char_start'],row['segment_char_end']
            if (row['id']!=f'{cid}_s{index}' or row['id'] in seen
                    or not row['text'].strip() or row['text']!=source['text'][left:right]
                    or not 0<=left<right<=len(source['text'])
                    or row['prefix']!='passage: '+source['prefix']
                    or meta!=dict(source['metadata'],segment_index=index)
                    or not 0<row['input_tokens']<=base.LIMIT):
                raise ValueError('Segmento sin correspondencia: '+row['id'])
            prior=previous.get(cid)
            if prior:
                if index!=prior[0]+1 or prior[1]-row['token_start']!=base.OVERLAP:
                    raise ValueError('Solapamiento o secuencia incorrectos')
            elif index!=0 or left!=0 or row['token_start']!=0:
                raise ValueError('Primer segmento incorrecto')
            previous[cid]=(index,row['token_end'],right)
            shard,offset=divmod(count,base.SHARD)
            name=f'vectors_{shard:04d}.npy'
            if row['vector_file']!=name or row['vector_row']!=offset:
                raise ValueError('Posición vectorial incorrecta')
            if loaded!=name:
                array=np.load(additions.OUT/name,allow_pickle=False)
                base.check_vectors(array,len(array))
                loaded=name
                files.add(name)
            vector=array[offset]
            if base.digest(vector.tobytes())!=row['vector_sha256']:
                raise ValueError('Vector alterado: '+row['id'])
            seen.add(row['id'])
            count+=1
            yield row['id'],row['text'],base.chroma_metadata(meta),vector
    if count!=summary['unique_ids'] or not count or len(array)!=offset+1:
        raise ValueError('Número de vectores incorrecto')
    if files!={p.name for p in additions.OUT.glob('vectors_*.npy')}:
        raise ValueError('Hay lotes vectoriales sin correspondencia')
    if previous.keys()!=chunks.keys() or any(v[2]!=len(chunks[cid]['text']) for cid,v in previous.items()):
        raise ValueError('Chunks incompletos o ausentes')
    print('Ampliación validada',count,flush=True)


def combined():
    seen=set()
    inputs={**rebuild.INPUTS,history.VECTORS:(history.ADDITIONS,)}
    for stream in (rebuild.records(inputs),new_records()):
        for row in stream:
            if row[0] in seen:
                raise ValueError('ID repetido entre el corpus y la ampliación: '+row[0])
            seen.add(row[0])
            yield row


def check():
    kinds=Counter()
    locations=defaultdict(list)
    for sid,text,meta,_ in combined():
        kinds[meta['document_type']]+=1
        locations[base.digest(text.encode('utf-8'))].append(sid)
    duplicates=[ids for ids in locations.values() if len(ids)>1]
    report=dict(total=sum(kinds.values()),by_type=dict(kinds),
                duplicate_text_groups=len(duplicates),duplicate_ids=duplicates,
                duplicate_policy='Se conservan los registros con IDs y procedencias distintos')
    catalog.save(catalog.WORK/'union_e5.json',report)
    print('Total de registros verificados',report['total'],flush=True)
    print('Por tipo',dict(kinds),'grupos de texto idéntico',len(duplicates),flush=True)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--crear',metavar='NOMBRE',help='Construye una base nueva tras comprobar la unión')
    args=parser.parse_args()
    if args.crear and rebuild.destination(args.crear)[0].exists():
        parser.error('Ese destino ya existe. Escoge otro nombre')
    check()
    if args.crear:
        rebuild.build(args.crear,record_source=combined)
    else:
        print('Comprobación completada. ChromaDB no se ha modificado.',flush=True)


if __name__=='__main__':
    main()
