"""Wat mist of wist het model op dev_50? Gebruik: python debug_llm.py"""
import json
from pathlib import Path

from evaluate import extract_months, norm, overlap, spans_of
from llm_baseline import detect
from ner_baseline import sanitize
from regex_baseline import docx_text

for jpath in sorted(Path("data/dev_50").glob("cv_*.json")):
    truth = json.loads(jpath.read_text(encoding="utf-8"))
    text = docx_text(jpath.with_suffix(".docx"))
    dets = detect(text)
    clean = sanitize(text, dets)
    cid = truth["id"]
    for it in truth["sensitive"]:   # 1. gevoelige zinnen die blijven staan
        if it["category"] in ("name", "religion", "union", "health", "family") and norm(it["value"]) in norm(clean):
            print("MIST", cid, it["category"], repr(it["value"]))
    gt = [sp for it in truth["sensitive"] if it["category"] != "photo" for sp in spans_of(it["value"], text)]
    for s, e, c, v in dets:         # 2. gewist zonder dat het gevoelig was
        if c != "name" and not any(overlap((s, e), g) for g in gt):
            print("TEN ONRECHTE", cid, c, repr(v))
    if extract_months(clean) != truth["utility"]["total_months"]:   # 3. maanden stuk
        print("MAANDEN", cid, truth["utility"]["total_months"], "->", extract_months(clean))
        print("   gewist:", [(c, v) for _, _, c, v in dets if "/" in v or "-" in v])