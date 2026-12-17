"""Índice léxico efímero y fusión por rangos. Sin datos del banco de pruebas."""
from array import array
from collections import Counter, defaultdict
import math
import re
import unicodedata
import json
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / 'economics'
_es = json.loads((_path / 'country_names_es.json').read_text(encoding='utf-8'))
_en = json.loads((_path / 'country_names_en.json').read_text(encoding='utf-8'))
COUNTRY_ALIASES = {name: _en[code] for name, code in _es.items() if code in _en}


def norm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


STOP = set("""the an and or from for on it its was are is that with as by this be been to in of at
de del el la los las un una unos unas por para en durante como que cual cuales se su sus con sin
entre sobre cuando donde quien fueron era fue es al lo hay le han ha si tambien desde hasta
porque tuvo tras mas primer primera pais paises ano anos cuanto cuantos describe explica compara
sucedio ocurrio afecto hizo segun principales papel factores caracteristicas relacion""".split())

# Vocabulario bilingüe de búsqueda. Las expansiones siempre acompañan al original.
LEXICON = dict(zip(
    "agricultura empleo desempleo quiebras bancos bancarias comercio inflacion crecimiento deuda produccion "
    "crisis petroleo oro dolar monedas moneda billetes precios interes tipos cambio flotantes guerra mundial "
    "reconstruccion mercado industria industrializacion depresion gran recesion financiera financiero "
    "economica economia economico asiatico asiatica consecuencias efectos causas objetivos reformas "
    "globalizacion exportaciones importaciones inversion consumo poblacion pib banco fondo monetario "
    "internacional desarrollo reserva federal politica fiscal pandemia patrones europea central".split(),
    "agriculture employment unemployment failures banks banking trade inflation growth debt production "
    "crisis oil gold dollar coins currency banknotes prices interest rates exchange floating war world "
    "reconstruction market industry industrialization depression great recession financial financial "
    "economic economy economic asian asian consequences effects causes objectives reforms "
    "globalization exports imports investment consumption population gdp bank fund monetary "
    "international development reserve federal policy fiscal pandemic standards european central".split(),
    strict=True))

# Traducciones de vocabulario histórico y topónimos. Se conserva la consulta
# española y cada término sigue compitiendo en la búsqueda híbrida normal.
LEXICON.update({
    "tratado": "treaty", "tratados": "treaties", "acuerdo": "agreement",
    "reparaciones": "reparations", "sanciones": "sanctions", "posguerra": "postwar",
    "economicas": "economic", "economicos": "economic", "impacto": "impact",
    "versalles": "versailles", "viena": "vienna", "munich": "munich",
    "ginebra": "geneva", "londres": "london", "moscu": "moscow",
    "misiles": "missile", "misil": "missile", "bloqueo": "blockade",
    "restricciones": "restrictions",
    "manufacturas": "manufacturing", "manufacturera": "manufacturing",
    "fabrica": "factory", "fabricas": "factories",
    "urss": "ussr soviet union", "urrs": "ussr soviet union",
    "sovietica": "soviet", "sovietico": "soviet", "sovieticos": "soviet",
    "chernobil": "chernobyl", "chornobil": "chernobyl",
    "accidente": "accident disaster", "desastre": "disaster",
    "coste": "cost", "costo": "cost", "costes": "costs", "costos": "costs",
    "perdidas": "losses", "disolucion": "dissolution", "planificacion": "planning",
    "arancel": "tariff", "aranceles": "tariffs", "proteccionismo": "protectionism",
    "proteccionista": "protectionist", "convertibilidad": "convertibility",
    "suspendio": "suspended", "colapso": "collapse", "quebro": "bankruptcy",
    "desregulacion": "deregulation", "privatizaciones": "privatization",
    "privatizacion": "privatization", "neoliberal": "neoliberalism",
    "estanflacion": "stagflation", "estancamiento": "stagnation",
    "keynesiano": "keynesian", "consenso": "consensus",
    "inmobiliario": "housing", "inmobiliaria": "housing", "burbuja": "bubble",
    "hipotecas": "mortgages", "hipotecario": "mortgage", "disrupciones": "disruptions",
    "instituciones": "institutions", "fmi": "imf", "omc": "wto", "acuerdos": "agreements",
    "fertilizantes": "fertilizers", "nitrogenados": "nitrogen", "quimico": "chemical",
    "trigo": "wheat", "arroz": "rice", "variedades": "varieties",
    "antibioticos": "antibiotics", "descubrimiento": "discovery",
    "productividad": "productivity", "informatica": "computing",
    "invencion": "invention", "invento": "invented", "laboratorios": "laboratories",
    "circuitos": "circuits", "exponencial": "exponential", "integrados": "integrated",
    "contenedor": "container", "contenedores": "containers", "estandarizacion": "standardization",
    "embargos": "embargo", "petrolera": "oil", "accidentes": "accidents",
    "nucleares": "nuclear", "fision": "fission", "semiconductores": "semiconductors",
    "relocalizacion": "relocation", "minerales": "minerals", "inversiones": "investments",
    "estado": "state government", "cercanos": "geographically closer",
    "instantaneo": "instantaneous", "ingenieria": "engineering",
    "computo": "computing", "procesamiento": "processing",
    "eeuu": "united states", "covid": "covid pandemic",
})

# Las expresiones compuestas conservan el orden en la consulta semántica.
# Los sinónimos sirven para localizar pasajes, no para equiparar indicadores.
PHRASES = {
    "primera guerra mundial": "world war i wartime",
    "segunda guerra mundial": "world war ii wartime",
    "guerra fria": "cold war",
    "union sovietica": "soviet union ussr",
    "alemania oriental": "east germany gdr",
    "alemania occidental": "west germany frg",
    "produccion industrial": "industrial production manufacturing output",
    "produccion agricola": "agricultural output",
    "produccion de petroleo": "oil production",
    "comercio exterior": "foreign trade",
    "patron oro": "gold standard", "banco mundial": "world bank",
    "organizacion mundial del comercio": "world trade organization",
    "banco de inversion": "investment bank", "bancos centrales": "central banks",
    "apertura comercial": "trade liberalization", "gasto publico": "government spending",
    "demanda agregada": "aggregate demand", "compra masiva": "large scale purchases",
    "compra de deuda": "bond purchases", "revolucion verde": "green revolution",
    "alto rendimiento": "high yield", "esperanza de vida": "life expectancy",
    "transporte maritimo": "shipping", "tiempo real": "real time",
    "cadenas de suministro": "supply chains", "politica industrial": "industrial policy",
    "fragmentacion geoeconomica": "geoeconomic fragmentation",
    "inteligencia artificial": "artificial intelligence", "minerales criticos": "critical minerals",
    "transicion energetica": "energy transition", "ee uu": "united states",
}


def tokens(s):
    return [t for t in re.findall('[a-z0-9]{2,}', norm(s)) if t not in STOP]


def expand(q, countries):
    words = tokens(q)
    normalized = ' ' + ' '.join(re.findall('[a-z0-9]+', norm(q))) + ' '
    extra = [value for phrase, value in PHRASES.items() if ' ' + phrase + ' ' in normalized]
    covered = set(' '.join(extra).split())
    extra.extend(LEXICON[w] for w in words if w in LEXICON and w != LEXICON[w]
                 and LEXICON[w] not in covered)
    return ' '.join([q, *sorted(countries), *dict.fromkeys(extra)])


def enumeration_queries(question):
    """Consultas breves para elementos de una enumeración temática larga."""
    if len(question.split()) < 16 or question.count(',') < 2 or ' | ' in question:
        return []
    parts = re.split(r',\s*|\s+y\s+(?=(?:el|la|los|las)\s)', question, flags=re.I)
    if len(parts) < 3:
        return []
    return [part.strip(' ¿?.') for part in parts if tokens(part)][:5]


def broad_impact_query(question):
    """Añade contexto económico a preguntas generales de impacto."""
    q = norm(question)
    if re.search(r'\b(?:como afecto|como impacto|cual fue el impacto|'
                 r'que consecuencias tuvo)\b', q) and len(tokens(question)) <= 9:
        return question + ' economic impact employment output income'
    return None


def missing_topics(question, selected):
    """Localizar términos de una enumeración ausentes del cuerpo de los pasajes."""
    parts = enumeration_queries(question)
    if not parts or not selected:
        return []
    present = set(tokens(' '.join(d['text'] for d in selected)))
    missing = []
    for part in parts:
        # Separar el primer elemento de la cláusula que introduce la lista.
        subject = re.split(r'\by\s+(?=c[oó]mo\b|qu[eé]\b)', part, flags=re.I)[-1]
        terms = set(tokens(expand(subject, ())))
        if terms and not terms.intersection(present):
            missing.append(subject)
    return missing[:3]


def heading(m):
    return ' '.join(str(m.get(k) or '') for k in
                    ('document', 'section_title', 'section_path', 'source', 'country', 'year'))


def complementary_source(pool, selected, query, years, cutoff):
    """Un candidato directo de otra fuente, nunca un vecino con puntuación heredada."""
    def source(row):
        return row['metadata'].get('document_path') or row['metadata'].get('document')

    represented = {source(row) for row in selected}
    if not selected or len(represented) == len(selected):
        return None
    terms = set(tokens(query)) - set(years)
    for row in sorted(pool, key=lambda x: -x.get('rrf_score', 0)):
        ranks = row.get('ranks', {})
        if (source(row) in represented or row.get('adjacent_to')
                or row.get('rerank_score', 0) <= 0 or row.get('context_score', 0) < 0
                or not {'vector', 'bm25'} <= ranks.keys()
                or min(ranks['vector'], ranks['bm25']) > 4
                or max(ranks['vector'], ranks['bm25']) > cutoff
                or any(row['text'] == item['text'] for item in selected)):
            continue
        body = set(tokens(row['text']))
        if len(terms & body) >= 2 and (not years or body.intersection(years)):
            return row
    return None


class Index:
    def __init__(self, collection):
        self.rows = {}
        self.postings = defaultdict(lambda: array('I'))
        sizes = []
        for offset in range(0, collection.count(), 1000):
            page = collection.get(offset=offset, limit=1000, include=['documents', 'metadatas'])
            for rid, body, meta in zip(page['ids'], page['documents'], page['metadatas'], strict=True):
                if not body or not meta or not meta.get('document'):
                    continue
                terms = tokens(body)
                counts = Counter(terms)
                counts.update(tokens(heading(meta)) * 2)
                for term, freq in counts.items():
                    self.postings[term].extend((len(sizes), freq))
                sizes.append(len(terms))
                self.rows[rid] = dict(id=rid, text=body, metadata=meta)
        self.ids = list(self.rows)
        avg = sum(sizes) / max(1, len(sizes))
        self.length = [1.4 * (.35 + .65 * n / max(avg, 1)) for n in sizes]

    def search(self, query, k):
        scores = defaultdict(float)
        for t in dict.fromkeys(tokens(query)):
            p = self.postings.get(t)
            if not p:
                continue
            idf = math.log((len(self.ids) + 1) / (len(p) / 2 + .5))
            for j in range(0, len(p), 2):
                i, tf = p[j], p[j+1]
                scores[i] += idf * tf * 2.4 / (tf + self.length[i])
        return [self.ids[i] for i in sorted(scores, key=scores.get, reverse=True)[:k]]


_cached = None


def index(collection_id, collection):
    global _cached
    if _cached is None or _cached[0] != collection_id:
        _cached = (collection_id, Index(collection))
    return _cached[1]


def retrieve(collection, model, queries, k, limit, retry=False):
    idx = index(str(collection.id), collection)
    queries = list(dict.fromkeys(queries))
    vectors = model.encode(['query: ' + q for q in queries], normalize_embeddings=True).tolist()
    result = collection.query(query_embeddings=vectors, n_results=k, include=['distances'])
    ranks = defaultdict(dict)
    distances = {}
    for ids, ds in zip(result['ids'], result['distances'], strict=True):
        for pos, (rid, distance) in enumerate(zip(ids, ds), 1):
            ranks[rid]['vector'] = min(pos, ranks[rid].get('vector', k))
            distances[rid] = min(distance, distances.get(rid, float('inf')))
    for q in queries[1:] or queries:
        for pos, rid in enumerate(idx.search(q, k), 1):
            ranks[rid]['bm25'] = min(pos, ranks[rid].get('bm25', k))
    pool = []
    for rid, votes in ranks.items():
        if rid not in idx.rows:
            continue
        row = idx.rows[rid]
        if len(row['text'].split()) < 6:
            continue
        score = sum(1 / (30 + pos) for pos in votes.values())
        pool.append(dict(row, ranks=votes, distance=distances.get(rid, 1.0), rrf_score=score))
    pool.sort(key=lambda i: -i['rrf_score'])
    # Reservar plazas a cada vía incluso si no coinciden sus primeros resultados.
    reserved = {i['id'] for i in pool if min(i['ranks'].values()) <= (7 if retry else 4)}
    for row in pool:
        if len(reserved) >= limit:
            break
        reserved.add(row['id'])
    return [row for row in pool if row['id'] in reserved]


def window(row, query, size=120):
    """El cross-encoder puntúa una ventana. El verificador recibe el pasaje íntegro."""
    words = row['text'].split()
    terms = set(tokens(query))
    starts = list(range(0, max(1, len(words)-size), size//2)) + [max(0, len(words)-size)]
    best = max((' '.join(words[i:i+size]) for i in starts),
               key=lambda s: len(terms.intersection(tokens(s))))
    return heading(row['metadata'])[:145] + ' | ' + best


def adjacent_rows(collection, seed, radius=1):
    """Recupera solo vecinos contiguos verificables del mismo documento/sección."""
    meta = seed['metadata']
    if collection is None or not meta.get('document'):
        return []
    if meta.get('document_type') == 'pdf':
        page = meta.get('page')
        if type(page) is not int:
            return []
        clauses=[{'document':meta['document']},{'page':page}]
        for field in ('document_id','section_id'):
            if meta.get(field):
                clauses.append({field:meta[field]})
        found = collection.get(where={'$and': clauses},
                              include=['documents', 'metadatas'])
        siblings = [dict(id=i, text=t, metadata=m) for i,t,m in
                    zip(found['ids'],found['documents'],found['metadatas'],strict=True)]
        siblings.sort(key=lambda x: (x['metadata'].get('chunk_index',0),x['metadata'].get('segment_index',0),x['id']))
        pos = next((i for i,x in enumerate(siblings) if x['id']==seed['id']),None)
    elif meta.get('document_type') == 'wikipedia':
        if meta.get('revision_id') is None or meta.get('section_index') is None:
            return []
        keys = ('document','revision_id','section_index')
        where = {'$and':[{'document':meta['document']},
                         {'revision_id':meta['revision_id']},
                         {'section_index':meta['section_index']}]}
        for field in ('document_id','section_id'):
            if meta.get(field):
                where['$and'].append({field:meta[field]})
        found = collection.get(where=where,include=['documents','metadatas'])
        siblings = [dict(id=i,text=t,metadata=m) for i,t,m in
                    zip(found['ids'],found['documents'],found['metadatas'],strict=True)]
        siblings.sort(key=lambda x:(x['metadata'].get('chunk_index',0),x['metadata'].get('segment_index',0),x['id']))
        pos = next((i for i,x in enumerate(siblings) if x['id']==seed['id']),None)
    else:
        return []
    if pos is None:
        return []
    return [x for i,x in enumerate(siblings) if 0 < abs(i-pos) <= radius]


def select_diverse(candidates, limit, per_document=2, per_section=1):
    """Greedy relevance with quotas and a penalty for redundant lexical content."""
    chosen=[]; doc_counts=Counter(); section_counts=Counter(); token_sets=[]
    ranked=sorted(candidates,key=lambda x:x.get('total_score',0),reverse=True)
    while ranked and len(chosen)<limit:
        options=[]
        for item in ranked:
            m=item['metadata'];doc=m.get('document_path') or m.get('document')
            location = (m.get('section_index'), m.get('page'))
            # Missing location metadata must not collapse unrelated records
            # into one synthetic section.
            section=(doc,*location) if any(v is not None for v in location) else (
                doc, item.get('id') or m.get('document') or hash(item['text']))
            if doc_counts[doc]>=per_document or section_counts[section]>=per_section:
                continue
            terms=set(tokens(item['text']))
            redundancy=max((len(terms&s)/max(1,len(terms|s)) for s in token_sets),default=0)
            # La bonificación debe estar acotada, incluso para bibliografías
            # extensas con muchos nombres propios, fechas e identificadores.
            complement=sum(1 for t in terms if all(t not in s for s in token_sets))/max(1,len(terms))
            utility=item.get('total_score',0)+.35*complement-2*redundancy
            options.append((utility,item,doc,section,terms))
        if not options:break
        _,item,doc,section,terms=max(options,key=lambda x:x[0])
        chosen.append(item);doc_counts[doc]+=1;section_counts[section]+=1;token_sets.append(terms)
        ranked.remove(item)
    return chosen
