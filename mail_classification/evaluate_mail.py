"""Evaluatie van mailclassifiers. Enige script dat 'mail' en 'truth' samen leest.

Gebruik:
  python evaluate_mail.py --data data/mails_100 --arm regex
  python evaluate_mail.py --data data/mails_hard_200 --arm regex --tag regex-v1
  python evaluate_mail.py --data data/mails_100 --pred voorspellingen.json   # arm van elders

Een eigen arm toevoegen: voeg hem toe aan ARMS (functie mail_dict -> label).
Resultaten worden naar experiments/ geschreven.
"""
import argparse, json, sys
from collections import Counter, defaultdict
from pathlib import Path

LABELS = ["sollicitatie", "spam", "overig", "te_controleren"]


BINARY_ARMS = {"spam_enron", "spam_enron_veilig"}   # armen met uitkomst spam / niet_spam (/ te_controleren)


def get_arm(naam):
    if naam == "regex":
        from mail_regex import classify
        return classify
    if naam == "spam_enron":
        from mail_spam_model import classify
        return classify
    if naam == "spam_enron_veilig":
        from mail_spam_model import classify_veilig
        return classify_veilig
    sys.exit(f"Onbekende arm {naam!r}. Beschikbaar: regex, spam_enron, spam_enron_veilig")


def load_set(folder):
    items = []
    for p in sorted(Path(folder).glob("mail_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        items.append((p.name, d["mail"], d["truth"]))
    if not items:
        sys.exit(f"Geen mail_*.json gevonden in {folder}")
    return items


def metrics(rows):
    """rows = lijst van (waar, voorspeld, structuur)."""
    cm = {t: Counter() for t in LABELS}
    for t, p, _ in rows:
        cm[t][p] += 1
    out = {"n": len(rows), "per_klasse": {}}
    out["accuracy"] = sum(cm[l][l] for l in LABELS) / len(rows)
    for l in LABELS:
        tp = cm[l][l]
        fn = sum(cm[l].values()) - tp
        fp = sum(cm[t][l] for t in LABELS if t != l)
        out["per_klasse"][l] = {
            "support": tp + fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        }
    out["confusion"] = {t: {p: cm[t][p] for p in LABELS} for t in LABELS}
    out["soll_in_spam"] = cm["sollicitatie"]["spam"]
    out["soll_gemist"] = sum(cm["sollicitatie"].values()) - cm["sollicitatie"]["sollicitatie"]
    out["soll_te_controleren"] = cm["sollicitatie"]["te_controleren"]
    out["spam_in_inbox_soll"] = cm["spam"]["sollicitatie"]
    out["te_controleren_totaal"] = sum(cm[t]["te_controleren"] for t in LABELS)
    return out


def binary_report(items, preds, naam, data):
    """Uitkomst per mail: spam / te_controleren / niet_spam. Waarheid: label == spam."""
    uitkomst = lambda p: p if p in ("spam", "te_controleren") else "niet_spam"
    per_label = {l: Counter() for l in LABELS}
    for f, mail, truth in items:
        per_label[truth["label"]][uitkomst(preds[f])] += 1
    tp = per_label["spam"]["spam"]
    tc = per_label["spam"]["te_controleren"]
    fn = per_label["spam"]["niet_spam"]
    fp = sum(per_label[l]["spam"] for l in LABELS if l != "spam")
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + tc + fn) if tp + tc + fn else None
    print(f"\n=== {naam} op {Path(data).name} (n={len(items)}) ===")
    print(f"Sollicitaties in de spammap: {per_label['sollicitatie']['spam']} van "
          f"{sum(per_label['sollicitatie'].values())}   (eis: 0)")
    print(f"Spam in de spammap: {tp}, bij te_controleren (HR ziet het): {tc}, "
          f"gemist (doorgelaten): {fn}   van {tp + tc + fn}")
    print(f"Spam-precision in de spammap: {pct(prec)}")
    print("\nWaar elke uitkomst valt, per echte klasse")
    print(f"  {'':16}{'spam':>6}{'te_contr.':>11}{'niet_spam':>11}")
    for l in LABELS:
        c = per_label[l]
        print(f"  {l:16}{c['spam']:>6}{c['te_controleren']:>11}{c['niet_spam']:>11}")
    return {"arm": naam, "data": data, "n": len(items), "binary": True,
            "soll_in_spam": per_label["sollicitatie"]["spam"],
            "spam_in_spam": tp, "spam_te_controleren": tc, "spam_gemist": fn,
            "spam_precision": prec,
            "per_klasse": {l: dict(per_label[l]) for l in LABELS}}


def pct(x):
    return "  n.v.t." if x is None else f"{100 * x:6.1f}%"


def print_report(m, titel):
    print(f"\n=== {titel} (n={m['n']}) ===")
    print(f"Accuracy: {pct(m['accuracy'])}   (eis Q02: >= 95%)")
    print(f"Sollicitaties in spam: {m['soll_in_spam']}   (eis: 0)")
    print(f"Sollicitaties niet als sollicitatie gelabeld: {m['soll_gemist']} "
          f"(waarvan {m['soll_te_controleren']} bij te_controleren = nog zichtbaar voor HR)")
    print(f"Mails bij te_controleren (werk voor HR): {m['te_controleren_totaal']}")
    print("\nConfusion matrix (rij = waar, kolom = voorspeld)")
    print(f"{'':16}" + "".join(f"{l:>16}" for l in LABELS))
    for t in LABELS:
        print(f"{t:16}" + "".join(f"{m['confusion'][t][p]:>16}" for p in LABELS))
    print("\nKlasse            precision   recall   support")
    for l in LABELS:
        k = m["per_klasse"][l]
        print(f"{l:16} {pct(k['precision'])} {pct(k['recall'])}   {k['support']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--arm", default=None)
    ap.add_argument("--pred", default=None, help="json {bestandsnaam: label}")
    ap.add_argument("--tag", default="", help="bv. regex-v1")
    ap.add_argument("--out", default="experiments")
    ap.add_argument("--fouten", type=int, default=10, help="aantal foutieve mails tonen")
    a = ap.parse_args()

    items = load_set(a.data)
    if a.pred:
        preds = json.loads(Path(a.pred).read_text(encoding="utf-8"))
        naam = Path(a.pred).stem
    else:
        arm = get_arm(a.arm)
        # classifier krijgt ENKEL het mail-deel
        preds = {f: arm(mail) for f, mail, _ in items}
        naam = a.arm

    if a.arm in BINARY_ARMS:
        res = binary_report(items, preds, naam, a.data)
        wrong = [(f, t["label"], str(m.get("subject", ""))[:60]) for f, m, t in items
                 if (preds[f] == "spam" and t["label"] != "spam")
                 or (preds[f] not in ("spam", "te_controleren") and t["label"] == "spam")]
        if wrong and a.fouten:
            print(f"\nEerste {min(a.fouten, len(wrong))} fouten (bestand, echte klasse, onderwerp)")
            for f, l, subj in wrong[:a.fouten]:
                print(f"  {f}: {l} [{preds[f]}] {subj}")
        Path(a.out).mkdir(exist_ok=True)
        pad = Path(a.out) / f"{naam}_{Path(a.data).name}{('_' + a.tag) if a.tag else ''}.json"
        res["fouten"] = [list(x) for x in wrong]
        pad.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nResultaat opgeslagen in {pad}")
        return

    rows, fouten = [], []
    for f, mail, truth in items:
        p = preds.get(f, "te_controleren")
        if p not in LABELS:
            p = "te_controleren"          # ongeldig label = onzeker
        t = truth["label"]
        s = truth.get("structuur") or truth.get("structure") or "?"
        rows.append((t, p, s))
        if t != p:
            fouten.append((f, t, p, s, str(mail.get("subject", mail.get("onderwerp", "")))[:60]))

    m = metrics(rows)
    print_report(m, f"{naam} op {Path(a.data).name}")

    per_s = defaultdict(list)
    for t, p, s in rows:
        per_s[s].append(t == p)
    print("\nAccuracy per structuur")
    for s, v in sorted(per_s.items()):
        print(f"  {s:18} {pct(sum(v) / len(v))}  (n={len(v)})")
    m["per_structuur"] = {s: sum(v) / len(v) for s, v in per_s.items()}

    if fouten and a.fouten:
        print(f"\nEerste {min(a.fouten, len(fouten))} fouten (bestand, waar -> voorspeld, structuur, onderwerp)")
        for f, t, p, s, subj in fouten[:a.fouten]:
            print(f"  {f}: {t} -> {p} [{s}] {subj}")

    Path(a.out).mkdir(exist_ok=True)
    pad = Path(a.out) / f"{naam}_{Path(a.data).name}{('_' + a.tag) if a.tag else ''}.json"
    pad.write_text(json.dumps({"arm": naam, "data": a.data, "tag": a.tag, **m,
                               "fouten": [list(x) for x in fouten]}, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print(f"\nResultaat opgeslagen in {pad}")


if __name__ == "__main__":
    main()