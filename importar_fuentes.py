def group(name):
    if name in EXCLUDED: return None
    if name.startswith('dataset_') and 'IMF.RES_WEO' in name or name in IMF: return 'imf'
    if name.startswith('Download-GDP') or name in UN: return 'un'
    if name.startswith('P_Data_Extract_From_World_Development_Indicators'): return 'world_bank'
    if name == 'mpd2023_web.xlsx': return 'maddison'
    if name.endswith('Federal Reserve History.pdf'): return 'federal_reserve'
    if name in ECB: return 'ecb'
    if name in BDE: return 'banco_espana'
    if name in JST: return 'macrohistory'
    return 'UNKNOWN'

def save(folder, name, data):
    dest=ROOT/'data'/'raw'/folder/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        if dest.read_bytes() != data:
            raise FileExistsError(f'Ya existe con contenido diferente: {dest}')
        print('IGUAL  ',dest.relative_to(ROOT))
    else:
        dest.write_bytes(data)
        print('COPIADO',dest.relative_to(ROOT))


def main(path):
    if not (ROOT/'.git').is_dir():
        raise SystemExit('Ejecuta el script desde la raiz del repositorio (donde esta .git).')
    counts={}
    unclassified=[]
    excluded=[]
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            if item.is_dir(): continue
            name=Path(item.filename).name
            folder=group(name)
            if folder is None:
                excluded.append(name)
                continue
            if folder=='UNKNOWN':
                unclassified.append(name)
                continue
            content=z.read(item)
            if folder=='world_bank' and name.endswith('.zip'):
                with zipfile.ZipFile(io.BytesIO(content)) as internal:
                    for entry in internal.infolist():
                        if entry.is_dir() or not entry.filename.lower().endswith('.csv'): continue
                        save(folder,Path(entry.filename).name,internal.read(entry))
                        counts[folder]=counts.get(folder,0)+1
            else:
                save(folder,name,content)
                counts[folder]=counts.get(folder,0)+1
    print('\nArchivos por fuente:',counts)
    print('Excluidos:',excluded)
    print('Sin clasificar (no copiados):',unclassified)
    print('No se ha publicado ni subido ningun documento a GitHub.')

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Uso: python importar_fuentes.py "/ruta/Informacion_RAG_revisada.zip"')
    main(Path(sys.argv[1]).expanduser())
