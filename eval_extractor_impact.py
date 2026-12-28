"""Meet of CVExtractor evenveel uit het opgeschoonde cv haalt als uit het origineel.

Per cv: zelfde extractor, zelfde model, twee invoerteksten. Herstart gaat verder waar de vorige run
stopte (resultaten staan per cv in --out).

Gebruik: python eval_extractor_impact.py --data data/hard_22 --out experiments/exp13_extractor.json
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(os.getenv("HR_REPO", Path(__file__).resolve().parent.parent / "hr-ai-pipeline"))
sys.path.insert(0, str(REPO))

from src.services.cv_extractor import CVExtractor
from src.services.cv_reader import CVReader
from src.services.cv_sanitizer import CVSanitizer
from src.services.matcher import skill_in_list


def summarize(result, truth):
    """Alleen wat de meting nodig heeft uit de extractor-uitvoer."""
    skills = result.hard_skills + result.soft_skills
    title = result.primary_title.strip().lower()
    return {
        "hard": result.hard_skills, "soft": result.soft_skills, "title": result.primary_title,
        "found": [s for s in truth["utility"]["skills"] if skill_in_list(s, skills)],
        "title_ok": any(j["title"].lower() in title for j in truth["utility"]["jobs"]),
        "error": result.metadata.error,
    }


def measure(jpath, reader, sanitizer, extractor):
    truth = json.loads(jpath.read_text(encoding="utf-8"))
    parsed = reader.read_pdf(jpath.with_suffix(".docx"), candidate_id=truth["id"])
    clean = sanitizer.sanitize(parsed)
    if clean.error:
        return {"error": clean.error}
    text = clean.sanitized_markdown
    model_cv = parsed.model_copy(update={"cleaned_markdown": text, "raw_markdown": text})
    return {"error": None, "truth": truth["utility"]["skills"],
            "orig": summarize(extractor.extract(parsed), truth),
            "san": summarize(extractor.extract(model_cv), truth)}


def report(rows):
    ok = {i: r for i, r in rows.items()
          if not r["error"] and not r["orig"]["error"] and not r["san"]["error"]}
    n = len(ok)
    print(f"\n{n} cv's vergeleken, {len(rows) - n} overgeslagen door een fout")
    if not n:
        return
    total = sum(len(r["truth"]) for r in ok.values())
    print("                              origineel  opgeschoond")
    found = [sum(len(r[k]["found"]) for r in ok.values()) for k in ("orig", "san")]
    print(f"  echte skills gevonden       {100 * found[0] / total:6.1f}%    {100 * found[1] / total:6.1f}%"
          f"   ({found[0]} en {found[1]} van {total})")
    titles = [sum(r[k]["title_ok"] for r in ok.values()) for k in ("orig", "san")]
    print(f"  functietitel juist          {titles[0]:4}/{n}   {titles[1]:4}/{n}")
    size = [sum(len(r[k]["hard"]) for r in ok.values()) / n for k in ("orig", "san")]
    print(f"  hard skills per cv          {size[0]:6.1f}     {size[1]:6.1f}")

    diff = [len(r["san"]["found"]) - len(r["orig"]["found"]) for r in ok.values()]
    print(f"\n  cv's met minder / evenveel / meer echte skills na opschonen: "
          f"{sum(d < 0 for d in diff)} / {sum(d == 0 for d in diff)} / {sum(d > 0 for d in diff)}")
    same = sum(r["orig"]["title"].lower() == r["san"]["title"].lower() for r in ok.values())
    print(f"  zelfde functietitel in beide: {same}/{n}")
    marker = [i for i, r in ok.items()
              if "VERWIJDERD" in " ".join(r["san"]["hard"] + r["san"]["soft"] + [r["san"]["title"]]).upper()]
    print(f"  cv's met [VERWIJDERD] als skill of titel: {len(marker)} {marker[:10]}")
    for i, r in ok.items():
        lost = [s for s in r["orig"]["found"] if s not in r["san"]["found"]]
        won = [s for s in r["san"]["found"] if s not in r["orig"]["found"]]
        if lost or won or r["orig"]["title_ok"] != r["san"]["title_ok"]:
            print(f"  VERSCHIL {i}: kwijt {lost}, extra {won}, "
                  f"titel {r['orig']['title']!r} -> {r['san']['title']!r}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()

    out = Path(a.out)
    rows = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    paths = sorted(Path(a.data).glob("cv_*.json"))[:a.limit]
    todo = [p for p in paths if p.stem not in rows]
    reader, sanitizer, extractor = CVReader(device="cpu"), CVSanitizer(use_llm=True), CVExtractor()
    t0 = time.perf_counter()
    for k, jpath in enumerate(todo, 1):
        rows[jpath.stem] = measure(jpath, reader, sanitizer, extractor)
        out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        if k % 10 == 0 or k == len(todo):
            print(f"{k}/{len(todo)} klaar, {time.perf_counter() - t0:.0f} s", flush=True)
    report(rows)


if __name__ == "__main__":
    main()