"""Importa documentos sin alterarlos desde Informacion_RAG_revisada.zip.

Ejecutar desde la raiz del repositorio:
  python importar_fuentes.py '/ruta/Informacion_RAG_revisada.zip'

El script NO hace git add, commit, ni push.
"""
from pathlib import Path
import zipfile
import io
import sys

ROOT = Path.cwd()
IMF = {'WEOhistorical.xlsx', 'WEOOct2025all.xlsx'}
UN = {'1597339934.072.pdf','1597340148.7946.pdf','mb199.pdf',
      'E_3501_Rev.1--ST_ECA_68-EN.pdf','WESP 2026_BOOK_FINAL_Jan_5th_WEB.pdf',
      'WESP2021_FullReport.pdf','WESP2022_10Jan_FINAL.pdf',
      'WESS_2017-FullReport.pdf','WPP2024_Demographic_Indicators_Medium.csv.gz',
      'WPP2024_Demographic_Indicators_notes.csv'}
ECB = {'The ECB After the Crisis.pdf',
       'The European Central Bank, the Eurosystem, the European System of Central Banks.pdf',
       'The First Twenty Years of the European Central Bank.pdf',
       'The Monetary Policy of the ECB (2011).pdf'}
BDE = {'inf1999e.pdf','inf2007e.pdf','inf2008e.pdf','inf2009e.pdf',
       'inf2012e.pdf','inf2014e.pdf','InfAnual_2022_En.pdf',
       'InfAnual_2025_En.pdf','InfAnual_Ing_2020.pdf',
       'Money in Spain. New historical statistics (1830–1998).pdf'}
JST = {'JSTcrisis_chronology.pdf','JST_documentationR6.pdf',
       'JST_RORE_Documentation_R6.pdf','NPLH_documentation.pdf',
       'RORE_documentation.pdf','JSTdatasetR6.xlsx'}
EXCLUDED = {'guiaMemoria.pdf','EGOV_SRV_26_EN_V36_WEB.pdf'}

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
