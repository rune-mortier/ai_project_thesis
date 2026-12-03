"""Meet een opschoner tegen de ground truth.

Per cv: wat lekt er nog (recall), wat is ten onrechte gewist (precision, over-redactie)
en wat gaat er verloren aan bruikbare info (skills, talen, opleiding, functies, maanden).
De tabellen staan in eval_report.py.

Gebruik: python evaluate.py --data data/hard_200 --method regex --out experiments/exp04.json
         (optioneel: --limit 20, --show-leaks)
"""
import argparse
import json
import re
from collections import defaultdict
from functools import partial
from pathlib import Path

from eval_report import report
from regex_baseline import docx_has_picture, docx_text

NOW_IDX = 2026 * 12 + 10  # november 2026 = TODAY in de generator
JOB_RX = re.compile(r"\((\d{2})/(\d{4}) - (?:(\d{2})/(\d{4})|heden|present)\)")


def new():
    """Teller per sleutel: [treffers, totaal]."""
    return defaultdict(lambda: [0, 0])


def tally(store, key, hit):
    store[key][1] += 1
    store[key][0] += bool(hit)


def norm(t):
    return re.sub(r"\s+", " ", t).strip().lower()


def spans_of(value, text):
    """Alle posities waar een waarde in de tekst staat (witruimte-onafhankelijk)."""
    pat = r"\s+".join(map(re.escape, value.split()))
    return [(m.start(), m.end()) for m in re.finditer(pat, text, flags=re.I)]


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def partial_leak(value, text):
    """Minstens de helft van de woorden van de waarde staat er nog in."""
    toks = [w for w in re.findall(r"\w+", norm(value)) if len(w) > 1]
    return bool(toks) and sum(w in norm(text) for w in toks) / len(toks) >= 0.5


def lang_masked(clean, truth):
    """Opgeschoonde tekst zonder de taalvermeldingen, zodat de taal 'Nederlands'
    niet als lek van de nationaliteit 'Nederlands' telt."""
    t = norm(clean)
    for x in truth["utility"]["languages"]:
        t = t.replace(norm(f"{x['lang']} ({x['level']})"), " ")
    return t


def extract_months(text):
    """Totaal aantal maanden ervaring uit de periodes tussen haakjes na elke functie."""
    total, n = 0, 0
    for m in JOB_RX.finditer(text):
        start = int(m.group(2)) * 12 + int(m.group(1)) - 1
        end = int(m.group(4)) * 12 + int(m.group(3)) - 1 if m.group(3) else NOW_IDX
        total += end - start
        n += 1
    return total if n else None


def utility_scores(text, truth):
    """Per soort (skill, language, education, job) hoeveel feiten nog in de tekst staan."""
    u, t, found = truth["utility"], norm(text), new()
    items = ([("skill", s) for s in u["skills"]]
             + [("language", f"{x['lang']} ({x['level']})") for x in u["languages"]]
             + [("education", e) for e in u["education"]]
             + [("job", f"{j['title']} - {j['company']}") for j in u["jobs"]])
    for kind, val in items:
        tally(found, kind, norm(val) in t)
    return found, extract_months(text)


def get_cleaner(method):
    """(detect, sanitize) voor regex, ner, hybrid, llm of hybrid_llm."""
    if method == "regex":
        from regex_baseline import detect, sanitize
        return detect, sanitize
    if method in ("llm", "hybrid_llm"):
        from llm_baseline import detect
    else:
        from ner_baseline import detect
    from ner_baseline import sanitize
    return partial(detect, method=method), sanitize


def evaluate(data_dir, method="regex", limit=None, show_leaks=False):
    detect, sanitize = get_cleaner(method)
    leak, group, part, indirect, variant, det = (new() for _ in range(6))
    util = {"orig": new(), "san": new()}
    months = {"orig": [0, 0], "san": [0, 0]}  # [aantal exact juist, som van de fouten]
    removed = wrong = extra = n_cv = 0
    leaks = []

    for jpath in sorted(Path(data_dir).glob("cv_*.json"))[:limit]:
        docx = jpath.with_suffix(".docx")
        if not docx.exists():
            print(f"! geen docx bij {jpath.name}, overgeslagen")
            continue
        truth = json.loads(jpath.read_text(encoding="utf-8"))
        text = docx_text(docx)
        dets = detect(text)
        clean = sanitize(text, dets)
        check = lang_masked(clean, truth)
        has_pic = docx_has_picture(docx)
        n_cv += 1
        gt_spans = []  # (start, einde, categorie) van de echte gevoelige waarden

        # 1. recall: staat de gevoelige waarde nog in de opgeschoonde tekst?
        for item in truth["sensitive"]:
            cat, val = item["category"], item["value"]
            if cat == "photo":  # tekstopschoning kan geen foto verwijderen: apart houden
                if has_pic is not None:
                    tally(leak, cat, True)
                continue
            leaked = norm(val) in check
            tally(leak, cat, leaked)
            tally(group, item["group"], leaked)
            tally(variant, item.get("variant", "base"), leaked)
            tally(indirect, "indirect" if item.get("indirect") else "direct", leaked)
            tally(part, cat, partial_leak(val, check))
            gt_spans += [(*sp, cat) for sp in spans_of(val, text)]
            if leaked:
                leaks.append((truth["id"], cat, val))

        # 2. precision en over-redactie: raakt elke detectie een echte gevoelige waarde?
        covered = {i for a, b, _ in gt_spans for i in range(a, b)}  # posities van echte waarden
        for s, e, cat, _ in dets:
            if cat == "name":
                continue  # titel-heuristiek, apart rapporteren is niet zinvol
            tally(det, cat, any(overlap((s, e), (a, b)) and c == cat for a, b, c in gt_spans))
            removed += e - s
            extra += sum(i not in covered for i in range(s, e))  # gewist maar niet gevoelig
            if not any(overlap((s, e), (a, b)) for a, b, _ in gt_spans):
                wrong += e - s

        # 3. bruikbare informatie: voor en na het opschonen
        gt_months = truth["utility"]["total_months"]
        for label, txt in (("orig", text), ("san", clean)):
            found, m = utility_scores(txt, truth)
            for kind, (f, t) in found.items():
                util[label][kind][0] += f
                util[label][kind][1] += t
            months[label][0] += m == gt_months
            months[label][1] += abs((m or 0) - gt_months)

    if show_leaks:
        print("\nLekken (cv, categorie, waarde):")
        for row in leaks:
            print("  ", row)
    n = max(n_cv, 1)
    return {"n_cv": n_cv, "method": method, "leak": leak, "leak_group": group,
            "leak_partial": part, "leak_indirect": indirect, "leak_variant": variant, "det": det,
            "over_redaction_chars": extra / removed if removed else 0.0,
            "util_orig": util["orig"], "util_san": util["san"],
            "months": {"n": n_cv, "exact_orig": months["orig"][0], "exact_san": months["san"][0],
                       "mae_orig": months["orig"][1] / n, "mae_san": months["san"][1] / n}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/synthetic")
    ap.add_argument("--method", default="regex",
                    choices=("regex", "ner", "hybrid", "llm", "hybrid_llm"))
    ap.add_argument("--limit", type=int, help="enkel de eerste N cv's")
    ap.add_argument("--show-leaks", action="store_true")
    ap.add_argument("--out", help="schrijf ruwe resultaten naar JSON")
    a = ap.parse_args()
    r = evaluate(a.data, a.method, a.limit, a.show_leaks)
    report(r)
    if a.out:
        Path(a.out).write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nResultaten geschreven naar {a.out}")


if __name__ == "__main__":
    main()