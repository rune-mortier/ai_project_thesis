"""Meet CVSanitizer op de tekst die CVReader levert (dus wat de pipeline echt ziet)."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(os.getenv("HR_REPO", Path(__file__).resolve().parent.parent / "hr-ai-pipeline"))
sys.path.insert(0, str(REPO))

from evaluate import lang_masked, new, norm, partial_leak, tally, utility_scores
from src.services.cv_reader import CVReader
from src.services.cv_sanitizer import CVSanitizer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--llm", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--show-leaks", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    reader, sanitizer = CVReader(device="cpu"), CVSanitizer(use_llm=a.llm)
    leak, group, part = new(), new(), new()
    util = {"orig": new(), "san": new()}
    months = {"orig": 0, "san": 0}
    errors, leaks, n = [], [], 0
    t0 = time.perf_counter()

    for jpath in sorted(Path(a.data).glob("cv_*.json"))[:a.limit]:
        truth = json.loads(jpath.read_text(encoding="utf-8"))
        parsed = reader.read_pdf(jpath.with_suffix(".docx"), candidate_id=truth["id"])
        res = sanitizer.sanitize(parsed)
        if res.error:  # faalt gesloten: gaat naar HR, niet naar het model
            errors.append((truth["id"], res.error))
            continue
        n += 1
        check = lang_masked(res.sanitized_markdown, truth)
        for item in truth["sensitive"]:
            if item["category"] == "photo":  # de reader levert enkel tekst
                continue
            leaked = norm(item["value"]) in check
            tally(leak, item["category"], leaked)
            tally(group, item["group"], leaked)
            tally(group, "TOTAAL", leaked)
            tally(part, item["category"], partial_leak(item["value"], check))
            if leaked:
                leaks.append((truth["id"], item["category"], item["value"]))
        for label, text in (("orig", parsed.cleaned_markdown), ("san", res.sanitized_markdown)):
            found, m = utility_scores(text, truth)
            for kind, (hit, total) in found.items():
                util[label][kind][0] += hit
                util[label][kind][1] += total
            months[label] += m == truth["utility"]["total_months"]

    print(f"{n} cv's gemeten, {len(errors)} sanitizer-fouten, {time.perf_counter() - t0:.0f} s")
    for title, store in (("categorie", leak), ("groep", group),
                         ("categorie, streng (minstens de helft van de woorden staat er nog)", part)):
        print(f"\nRecall per {title}")
        for key, (hit, total) in sorted(store.items()):
            print(f"  {key:18} {100 * (total - hit) / total:5.1f}%  ({hit}/{total} gelekt)")
    print("\nBehouden info       origineel  opgeschoond")
    for kind, (hit, total) in util["orig"].items():
        print(f"  {kind:18} {100 * hit / total:6.1f}%   {100 * util['san'][kind][0] / total:6.1f}%")
    print(f"  {'maanden juist':18} {months['orig']}/{n}   {months['san']}/{n}")
    if a.show_leaks:
        for row in leaks:
            print("  LEK", row)
    if a.out:
        Path(a.out).write_text(json.dumps(
            {"n": n, "llm": a.llm, "errors": errors, "leak": leak, "partial": part, "group": group,
             "util": util, "months": months, "leaks": leaks}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()