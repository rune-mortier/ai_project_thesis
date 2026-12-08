"""
Generator voor synthetische mails (NL/EN) met ground truth, voor de mailclassificatie.

Per mail: mail_NNN.json met twee delen
  "mail":  wat de classifier mag zien (van, aan, onderwerp, tekst, bijlagenamen, ontvangen)
  "truth": het juiste label en de eigenschappen van de mail (structuur, variant, vacature, ...)
De classifier leest ENKEL "mail". "truth" is voor evaluate_mail.py.

Klassen: sollicitatie, spam, overig, te_controleren (zie LABELS.md).
Structuren (zeven, afwisselend, dus bij n=100 ongeveer 14 per structuur):
  direct, forwarded, office, chatbot (sollicitatie), spam, overig, ambigu (te_controleren)

Gebruik: python mail_generator.py --n 100 --seed 42 --out data/mails_100
         python mail_generator.py --n 200 --seed 7 --hard --out data/mails_hard_200
         python mail_generator.py --n 30 --seed 11 --hard --out data/mails_dev_30   (prompt afstellen)

Alle gegevens zijn fictief. Afzenders zoals linkedin.com of jobsbycrops.be zijn gesimuleerd:
er wordt niets verstuurd. De mailadressen van personen en bedrijven komen uit Faker.
"""
import argparse
import json
import random
import re
import unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

from mail_data import (AMBIGU_REASONS, CV_FILES, HARD_CV_FILES, LOCALES, MONTHS, OFFICES, SPAM_FILES,
                       STRUCT_LABEL, STRUCTURES, TEMPLATES, VACANCIES)

RECIPIENT = "jobs@crops.be"
HARD_SHARE = 0.7  # aandeel mails in --hard dat de moeilijke sjablonen gebruikt


def slug(text):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode())


def make_sender(kind, fake, rng, first, last, name, office, company):
    """Afzender-string voor een afzendertype uit de sjablonen."""
    if kind == "person":
        local = rng.choice([f"{slug(first)}.{slug(last)}", f"{slug(first)}{slug(last)}", f"{slug(first)[0]}.{slug(last)}"])
        return f"{name} <{local}@{fake.free_email_domain()}>"
    if kind == "colleague":
        f2, l2 = fake.first_name(), fake.last_name()
        return f"{f2} {l2} <{slug(f2)}.{slug(l2)}@crops.be>"
    if kind == "linkedin":
        return "LinkedIn <jobs-noreply@linkedin.com>"
    if kind == "office":
        return f"{office} <recruiting@{slug(office)}.be>"
    if kind == "noreply":
        return "Crops jobsite <noreply@jobsbycrops.be>"
    return f"{company} <info@{fake.domain_name()}>"  # company, supplier


def make_attachments(structure, use_hard, first, last, subject, body, rng, n):
    """Bijlagenamen. Moeilijke mails hebben vaker geen of een nietszeggende bijlage."""
    if structure in ("direct", "forwarded", "office", "chatbot"):
        if rng.random() < (0.3 if use_hard else 0.1):
            return []
        pool = HARD_CV_FILES if use_hard else CV_FILES
        return [rng.choice(pool).format(first=first, last=last)]
    if structure == "spam":
        return [rng.choice(SPAM_FILES).format(n=n)] if rng.random() < 0.3 else []
    if structure == "overig":
        return [f"factuur_{n}.pdf"] if re.search(r"factuur|invoice", subject, re.I) else []
    if not body.strip() or re.search(r"bijlage|attached", body, re.I):  # ambigu
        return [rng.choice(HARD_CV_FILES).format(first=first, last=last)]
    return []


def make_mail(i, rng, fake, lang, structure, hard, seed):
    label = STRUCT_LABEL[structure]
    first, last = fake.first_name(), fake.last_name()
    name = f"{first} {last}"
    vid, title, vtype = rng.choice(VACANCIES[lang])
    use_hard = structure != "ambigu" and hard and rng.random() < HARD_SHARE
    pool = TEMPLATES[structure][lang]["hard" if use_hard else "base"]
    idx = rng.randrange(len(pool))
    kind, subj_t, body_t = pool[idx]
    n = rng.randint(1000, 9999)
    fmt = dict(name=name, first=first, last=last, title=title, vid=vid, sid=f"S{rng.randint(10000, 99999)}",
               years=rng.randint(1, 12), month=MONTHS[lang][rng.randrange(12)], office=rng.choice(OFFICES),
               company=fake.company(), name2=fake.name(), name3=fake.name(), n=n)
    subject, body = subj_t.format(**fmt), body_t.format(**fmt)
    attachments = make_attachments(structure, use_hard, first, last, subject, body, rng, n)
    received = datetime(2026, 12, 7, 8, 0) + timedelta(minutes=rng.randint(0, 60 * 24 * 5))

    if structure == "ambigu":
        variant = "ambiguous"
    elif not use_hard:
        variant = "base"
    else:
        variant = "other_phrase" if label == "sollicitatie" else "trap_keyword"
    names_vacancy = label == "sollicitatie" and ("{title}" in subj_t + body_t or "{vid}" in subj_t + body_t)
    reason = AMBIGU_REASONS[idx] if structure == "ambigu" else None
    truth = {"id": f"mail_{i:03d}", "lang": lang, "structure": structure, "label": label, "variant": variant,
             "hard": hard, "seed": seed, "has_attachment": bool(attachments),
             "vacancy": vid if names_vacancy else None,
             "type": (vtype if names_vacancy else "spontaan") if label == "sollicitatie" else None,
             "n_candidates": 3 if reason == "multiple_candidates" else (1 if label == "sollicitatie" else 0),
             "reason": reason}
    mail = {"from": make_sender(kind, fake, rng, first, last, name, fmt["office"], fmt["company"]),
            "to": RECIPIENT, "subject": subject, "body": body, "attachments": attachments,
            "received": received.isoformat(timespec="minutes")}
    return {"truth": truth, "mail": mail}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/mails")
    ap.add_argument("--hard", action="store_true", help="moeilijke set: sollicitaties zonder trefwoorden, valstrikken")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    per_structure, per_label = Counter(), Counter()
    for i in range(1, a.n + 1):
        seed = a.seed * 1000 + i
        rng = random.Random(seed)
        lang = "nl" if i % 2 else "en"                              # afwisselend NL/EN
        structure = STRUCTURES[((i - 1) // 2) % len(STRUCTURES)]    # elke structuur in beide talen
        Faker.seed(seed)
        rec = make_mail(i, rng, Faker(LOCALES[lang]), lang, structure, a.hard, seed)
        (out / f"mail_{i:03d}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        per_structure[structure] += 1
        per_label[rec["truth"]["label"]] += 1
    print(f"{a.n} mails + ground truth geschreven naar {out}")
    print("per structuur:", dict(per_structure))
    print("per label:    ", dict(per_label))


if __name__ == "__main__":
    main()