"""Análisis posterior. Las referencias y las valoraciones no entran en la búsqueda."""
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import mean

HERE = Path(__file__).parent
VERSIONS = ("v1", "v2")
BIB = {"references", "external links", "further reading", "bibliography",
       "notes", "citations", "works cited", "footnotes", "sources"}


def compact(text):
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", text.lower()))


def location(m):
    if "page" in m:
        return f"p. {m['page']}"
    if "section_index" not in m:
        return "sin metadatos de sección"
    return f"§{m['section_index']} " + (" › ".join(json.loads(m["section_path"])) or "sin título")


def matches(row, refs):
    m = row["metadata"]
    text = compact(row["text"])
    return {i for i, ref in refs.items() if m["document"] == ref["document"]
            and m.get("page") == ref["page"] and compact(ref["anchor"]) in text}


def metrics(rows, refs):
    if not refs:
        return None, None
    hits = [matches(row, refs) for row in rows[:10]]
    recall = len(set().union(*hits[:5])) / len(refs)
    rr = next((1 / rank for rank, found in enumerate(hits, 1) if found), 0)
    return recall, rr


def bibliographic(row, env):
    path = json.loads(row["metadata"].get("section_path", "[]"))
    if any(s.strip().lower() in BIB for s in path):
        return "sección"
    text = row["text"]
    if env["bibliography_like"](text):
        return "texto"
    if len(re.findall(r"\b(?:isbn|doi:|jstor|s2cid|retrieved from|archived from)", text, re.I)) >= 3:
        return "citas"
    if re.search(r"\bbibliography\b", text, re.I):
        return "mixto"
    return ""


def alternative(candidates, env, sections_only=False):
    # Prueba de sensibilidad, sin volver a puntuar ni borrar registros.
    def postpone(row):
        reason = bibliographic(row, env)
        return reason == "sección" if sections_only else bool(reason)

    ranked = sorted(candidates, key=postpone)
    counts = Counter()
    selected = []
    for row in ranked:
        m = row["metadata"]
        key = m.get("document_path") or m["document"]
        if counts[key] < env["MAX_PER_DOCUMENT"]:
            selected.append(row)
            counts[key] += 1
        if len(selected) == 10:
            break
    return selected


def fingerprint(row):
    return hashlib.sha256(row["text"].encode()).hexdigest()


def evaluate(out, questions, env):
    refs = json.loads((HERE / "references_v1_v2.json").read_bytes())
    reviews = HERE / "review_v1_v2.csv"
    judgements = {}
    if reviews.exists():
        with reviews.open(encoding="utf-8") as file:
            for r in csv.DictReader(file):
                judgements[r["version"], int(r["question"]), r["id"], r["sha256"]] = r
    details, scores = [], []
    for version in VERSIONS:
        lines = (out / f"{version}.jsonl").read_bytes().splitlines()
        if len(lines) != len(questions):
            raise ValueError(f"{version}: faltan consultas")
        for n, line in enumerate(lines, 1):
            result = json.loads(line)
            if result["question"] != questions[n - 1]:
                raise ValueError("Han cambiado las preguntas")
            pool = result["candidates"]
            by_id = {x["id"]: x for x in pool}
            top = [by_id[sid] for sid in result["top"]]
            targets = {i: ref for i, ref in enumerate(refs, 1) if ref["question"] == n}
            recall, rr = metrics(top, targets)
            alt_r, alt_rr = metrics(alternative(pool, env), targets)
            sec_r, sec_rr = metrics(alternative(pool, env, sections_only=True), targets)
            found = set().union(*(matches(x, targets) for x in pool))
            pdf_refs = {i for i, ref in targets.items() if ref["page"]}
            hit5 = set().union(*(matches(x, targets) for x in top[:5]))
            scores.append(dict(version=version, question=n, recall=recall, rr=rr,
                               sensitivity_recall=alt_r, sensitivity_rr=alt_rr,
                               sections_recall=sec_r, sections_rr=sec_rr,
                               flagged_sections=sum(bibliographic(x, env) == "sección" for x in pool),
                               anchors=sorted(targets), in_pool=sorted(found), hit5=sorted(hit5),
                               pdf_missing=sorted(pdf_refs - found),
                               pdf_outside=sorted((pdf_refs & found) - hit5),
                               candidates=len(pool), countries=result["countries"],
                               queries=result["queries"]))
            for rank, row in enumerate(top[:5], 1):
                m = row["metadata"]
                review = judgements.get((version, n, row["id"], fingerprint(row)), {})
                details.append(dict(
                    question=n, query=questions[n - 1], version=version, rank=rank,
                    id=row["id"], document=m["document"], source=m["source"],
                    type=m["document_type"], location=location(m), url=m.get("url"),
                    distance=row.get("cosine_posthoc", row["distance"]),
                    distance_origin="post hoc" if "cosine_posthoc" in row else "Chroma",
                    cross=row["rerank_score"], context=row["context_score"],
                    rrf=row["rrf_score"], total=row["total_score"],
                    bibliographic=bibliographic(row, env), anchors=sorted(matches(row, targets)),
                    **{k: review.get(k, "?") for k in ("country", "period", "topic", "evidence")},
                    text=row["text"], sha256=fingerprint(row)))
    return details, scores


def report(out, questions, env):
    details, scores = evaluate(out, questions, env)
    with (out / "fragmentos.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=details[0].keys())
        writer.writeheader()
        writer.writerows(details)
    (out / "metricas.json").write_text(json.dumps(scores, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Recuperación documental · V1 frente a V2",
        "",
        "Se evalúan los pasajes recuperados, sin generar respuestas. El CSV contiene el texto "
        "íntegro de los 200 fragmentos y los dos JSONL conservan los candidatos puntuados, "
        "el orden hasta diez y el contexto real construido con los cinco primeros.",
        "",
        "## Método",
        "",
        "Se ejecutan las funciones originales de rag_documental.py en un entorno aislado sobre "
        "una copia de las dos colecciones. Se usa intfloat/multilingual-e5-small con query: y "
        "normalización L2, coseno, pregunta original y reformulación inglesa. Se piden 50 resultados "
        "por consulta. Se buscan además hasta 10 candidatos léxicos por documento dedicado (máximo 8). "
        "Se descartan fragmentos de menos de 35 palabras, se reordenan hasta 100 con "
        "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 y se eligen cinco, máximo tres por documento. "
        "Para MRR se prolonga ese orden hasta diez y se comprueba que los cinco primeros coinciden. "
        "No se modifica el ranking con las referencias.",
        "",
        "### Referencias y límites",
        "",
        "Se localizaron 32 pasajes en las fuentes locales antes de examinar los rankings. "
        "Se comprobó su presencia en ambas colecciones. Cada referencia exige el título, la página "
        "si es PDF y una cadena continua de letras y cifras normalizadas del pasaje. "
        "No se exige un ID de chunk ni sección para evitar favorecer a V2. Un pasaje repetido "
        "cuenta una sola vez. Las citas de referencia se pueden revisar al final del informe.",
        "",
        "Recall@5 es la fracción de referencias de la pregunta localizadas en los cinco primeros. "
        "MRR@10 promedia el inverso de la primera posición con referencia, o cero si falta. "
        "Se promedian 19 preguntas por igual. La 19 carece de referencia directa comprobada. "
        "Son métricas de localización de una muestra incompleta, sin validación humana independiente. "
        "Una explicación válida con redacción distinta puede puntuar cero. Tampoco una coincidencia "
        "garantiza que se pueda contestar toda la pregunta.",
        "",
        "## Resumen",
        "",
        "|Colección|Recall@5|MRR@10|Preguntas con acierto @5|PDF en top 5|Bibliografía señalada|Sección con título|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    diagnostics = []
    for v in VERSIONS:
        sample = [s for s in scores if s["version"] == v and s["anchors"]]
        rows = [r for r in details if r["version"] == v]
        avg = {k: mean(s[k] for s in sample) for k in
               ("recall", "rr", "sensitivity_recall", "sensitivity_rr", "sections_recall", "sections_rr")}
        print(v, avg)
        lines.append(f"|{v}|{avg['recall']:.4f}|{avg['rr']:.4f}|"
                     f"{sum(bool(s['hit5']) for s in sample)}/19|"
                     f"{sum(r['type']=='pdf' for r in rows)}/100|"
                     f"{sum(bool(r['bibliographic']) for r in rows)}/100|"
                     f"{sum(r['location'].startswith('§') and 'sin título' not in r['location'] for r in rows)}|")
        diagnostics.extend([
            f"- **{v}**. Fuentes por fragmentos finales: "
            + ", ".join(f"{k} ({n})" for k, n in Counter(r["source"] for r in rows).most_common()) + ".",
            f"- **{v}**. Referencias PDF ausentes de los candidatos puntuados "
            f"{[i for s in sample for i in s['pdf_missing']]}. Presentes pero fuera del top 5 "
            f"{[i for s in sample for i in s['pdf_outside']]}.",
            f"- **{v}**. Al posponer pasajes marcados como bibliográficos, "
            f"Recall@5 {avg['sensitivity_recall']:.4f} y MRR@10 {avg['sensitivity_rr']:.4f}.",
            f"- **{v}**. Al usar solo el nombre de la sección para relegarlos, "
            f"Recall@5 {avg['sections_recall']:.4f} y MRR@10 {avg['sections_rr']:.4f}. "
            f"Señales por ruta entre los candidatos de las 20 preguntas "
            f"({sum(s['flagged_sections'] for s in scores if s['version']==v)} apariciones).",
        ])
    lines.extend(["", "### Sensibilidad a la selección de preguntas", "",
                  "Diferencia V2 menos V1. El intervalo muestra el mínimo y el máximo al retirar "
                  "por turno una de las 19 preguntas con referencias. Mide sensibilidad a la muestra, "
                  "sin inferir significación estadística.", ""])
    for metric, label in (("recall", "Recall@5"), ("rr", "MRR@10")):
        a, b = [[s[metric] for s in scores if s["version"] == v and s["anchors"]] for v in VERSIONS]
        diff = [y-x for x, y in zip(a, b, strict=True)]
        omit = [mean(diff[:i] + diff[i+1:]) for i in range(len(diff))]
        lines.append(f"- {label} {mean(diff):+.4f} · intervalo [{min(omit):+.4f}, {max(omit):+.4f}] · "
                     f"mejor en {sum(x>0 for x in diff)}, peor en {sum(x<0 for x in diff)}, "
                     f"empate en {diff.count(0)}.")
    notes = HERE / "analysis_v1_v2.md"
    signature = hashlib.sha256("".join(r["sha256"] for r in details).encode()).hexdigest()
    if notes.exists() and notes.read_text(encoding="utf-8").startswith(f"<!-- top5-sha256 {signature} "):
        lines.extend(["", notes.read_text(encoding="utf-8")])
    else:
        lines.extend(["", "El orden o los textos han cambiado. Revisar la interpretación antes de decidir."])
    lines.extend(["", "## Diagnóstico por fuente y sensibilidad", "", *diagnostics, "",
        "La simulación separada relega al final de los candidatos las rutas bibliográficas "
        "y los textos señalados por bibliography_like, un rótulo Bibliography o tres marcas "
        "de citas (ISBN, DOI u otras), sin cambiar sus puntuaciones. "
        "Puede afectar a pasajes mixtos y no identifica todas las listas. "
        "La ausencia de un pasaje entre los candidatos puntuados incluye posibles descartes "
        "previos al reranker. La frecuencia de una fuente no mide su pertinencia.",
        "", "## Resultados por pregunta", "",
        "D es la mejor distancia coseno registrada por Chroma entre las reformulaciones. "
        "El asterisco indica distancia calculada después para un candidato únicamente léxico. "
        "CE es la salida del reranker. Final = CE + contexto léxico + 20 × RRF. "
        "La distancia no es una probabilidad. El CSV conserva los valores sin redondear.",
        "",
        "Lectura orientativa de cada pasaje, revisable y separada de las métricas. "
        "G/T/F indican ámbito geográfico, periodo y fenómeno. S = centrado, P = parcial, "
        "N = ajeno, ? = incierto, – = sin restricción. Una mención aislada no basta. "
        "E = explicación, D = descripción o datos, M = mixto con bibliografía, B = bibliografía. "
        "E no implica que explique lo solicitado. La columna Alerta registra el detector automático.",
    ])
    for i, question in enumerate(questions, 1):
        lines.extend(["", f"### {i}. {question}"])
        for s in (x for x in scores if x["question"] == i):
            v = s["version"]
            metric = (f"Recall@5 {s['recall']:.3f} · RR@10 {s['rr']:.3f}" if s["anchors"] else "Sin referencia")
            lines.extend(["", f"**{v.upper()}** · {s['candidates']} candidatos · {metric} · "
                          f"Referencias recuperadas @5 {s['hit5']}", "",
                          "|#|Documento|Localización|D|CE|Final|G/T/F|Tipo|Alerta|",
                          "|---|---|---|---:|---:|---:|---|---|---|"])
            for r in details:
                if r["question"] != i or r["version"] != v:
                    continue
                mark = "∗" if r["distance_origin"] == "post hoc" else ""
                lines.append(f"|{r['rank']}|{r['document']}|{r['location']}|{r['distance']:.4f}{mark}|"
                             f"{r['cross']:.3f}|{r['total']:.3f}|{r['country']}/{r['period']}/{r['topic']}|"
                             f"{r['evidence']}|{r['bibliographic']}|")
            lines.append("")
            for r in details:
                if r["question"] == i and r["version"] == v:
                    lines.append(f"{r['rank']}. «{' '.join(r['text'].split())[:170]}…»")
    lines.extend(["", "## Pasajes de referencia", ""])
    for i, ref in enumerate(json.loads((HERE / "references_v1_v2.json").read_bytes()), 1):
        loc = f"p. {ref['page']}" if ref["page"] else f"§{ref['section_index']}"
        lines.extend([f"{i}. P{ref['question']} · {ref['document']} · {loc} · "
                      f"{ref['reason']}. «{ref['anchor']}»"])
    (out / "informe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
