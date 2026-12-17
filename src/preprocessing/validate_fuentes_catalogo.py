"""Valida la correspondencia de todos los JSON con sus documentos originales."""
from collections import Counter

from src.ingestion import fuentes_catalogo as catalog
from src.preprocessing import extract_fuentes_catalogo as extraction


def main():
    entries = catalog.read(catalog.WORK/'descargas.json',{})
    errors = []
    counts = Counter()
    expected = set()
    for row in entries.values():
        if row['fuente']['tipo'] != 'documentos':
            continue
        try:
            original = extraction.extract_record(row)
            group = row['fuente']['grupo']
            path = extraction.OUT/group/(original['document_id']+'.json')
            expected.add(path.resolve())
            if not path.is_file():
                raise ValueError('Falta el JSON')
            if catalog.read(path) != original:
                raise ValueError('El JSON difiere de una extracción nueva del original')
            counts[group] += 1
        except (OSError,ValueError,RuntimeError,KeyError) as err:
            errors.append(dict(document=row['fuente']['titulo'],error=str(err)))
    extra = {p.resolve() for p in extraction.OUT.rglob('*.json')} - expected
    quality = catalog.read(catalog.WORK/'revision_pdf.json',[])
    result = dict(validated=dict(counts),total=sum(counts.values()),errors=errors,
                  extra_json=[str(p) for p in sorted(extra)],
                  low_text_pages=len(quality),
                  chart_pages_pending=[r for r in quality if r.get('manual_review')=='grafico_no_recuperado_como_texto'])
    catalog.save(catalog.WORK/'validacion_json.json',result)
    for group,count in counts.items():
        print(group,count,flush=True)
    print('JSON verificados',result['total'],'errores',len(errors),'JSON ajenos al registro',len(extra),flush=True)
    print('Gráficos señalados para revisión',len(result['chart_pages_pending']),flush=True)
    print('Esta validación comprueba texto y procedencia. No certifica la lectura de gráficos y tablas.')
    if errors or extra:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
