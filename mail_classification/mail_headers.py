"""Leest de spam- en bulksignalen uit de internetMessageHeaders van Microsoft Graph.

Gebruik: spam_info(message["internetMessageHeaders"]) -> dict met signalen
         spam_decision(info, has_attachment, from_domain) -> label voor de pijplijn
Zet nooit echte headers in de repo; de test onderaan gebruikt enkel fictieve waarden.
"""
import re

# Vooraf bepaalde lijst van bekende afzenders; vervangen door de lijst van Crops zodra die er is.
# Interimkantoren = die van de generator (OFFICES), crops.be = interne collega's.
BEKENDE_DOMEINEN = {"linkedin.com", "jobsbycrops.be", "crops.be",
                    "synergie.be", "talentbruginterim.be", "werkpuntselectie.be", "flexpartners.be"}


def sender_domain(from_field):
    """'Naam <a@b.be>' of 'a@b.be' -> 'b.be' (kleine letters, leeg bij niets)."""
    m = re.search(r"@([\w.-]+)", str(from_field or ""))
    return m.group(1).lower() if m else ""


def _get(h, name):
    return h.get(name.lower(), "")


def _verdict(auth, key):
    m = re.search(rf"\b{key}=(\w+)", auth)
    return m.group(1) if m else None


def spam_info(headers):
    """headers = lijst van {name, value} uit Graph. Ontbrekende velden worden None."""
    h = {}
    for x in headers or []:
        h.setdefault(x["name"].lower(), x["value"])  # eerste waarde wint (bv. dubbele DKIM-Signature)
    rep = _get(h, "X-Forefront-Antispam-Report")
    scl = re.search(r"SCL:(-?\d+)", rep)
    if scl is None:  # terugval op de aparte header
        scl = re.fullmatch(r"\s*(-?\d+)\s*", _get(h, "X-MS-Exchange-Organization-SCL"))
    sfv = re.search(r"SFV:(\w+)", rep)
    bcl = re.search(r"BCL:(\d+)", _get(h, "X-Microsoft-Antispam"))
    auth = _get(h, "Authentication-Results")
    return {
        "scl": int(scl.group(1)) if scl else None,
        "sfv": sfv.group(1) if sfv else None,
        "bcl": int(bcl.group(1)) if bcl else None,
        "bulk_category": _get(h, "X-MS-Exchange-Organization-BulkCategory") or None,
        "list_unsubscribe": "list-unsubscribe" in h,
        "list_id": "list-id" in h,
        "auto_submitted": _get(h, "Auto-Submitted") or None,
        "spf": _verdict(auth, "spf"),
        "dkim": _verdict(auth, "dkim"),
        "dmarc": _verdict(auth, "dmarc"),
    }


def is_bulk(info):
    """Massamail of automatische mail: nooit een persoonlijke sollicitatie."""
    return bool(info["list_unsubscribe"] or info["list_id"] or info["bulk_category"]
                or (info["auto_submitted"] and info["auto_submitted"] != "no"))


def spam_decision(info, has_attachment=False, from_domain=""):
    scl = info["scl"]
    if scl is None:
        return "te_controleren"          # header ontbreekt: nooit als 'geen spam' behandelen
    if scl >= 5:                         # Microsoft zegt spam, maar niet blindelings vertrouwen
        if has_attachment or from_domain in BEKENDE_DOMEINEN:
            return "te_controleren"
        return "spam"                    # verplaatsen, nooit verwijderen
    return "naar_classificatie"          # SCL -1 t/m 1 (2-4 komt zelden voor)


if __name__ == "__main__":
    def mk(**kv):
        return [{"name": k.replace("_", "-"), "value": v} for k, v in kv.items()]

    nieuwsbrief = mk(Authentication_Results="spf=pass; dkim=pass; dmarc=pass",
                     List_Unsubscribe="<https://example.com/u>",
                     X_MS_Exchange_Organization_BulkCategory="Promotions",
                     X_Microsoft_Antispam="BCL:3;ARA:1;",
                     X_Forefront_Antispam_Report="CIP:1.2.3.4;SCL:1;SFV:NSPM;DIR:INB;")
    intern = mk(Auto_Submitted="auto-generated",
                X_Forefront_Antispam_Report="SCL:-1;SFV:SKN;DIR:INB;")
    persoonlijk = mk(X_Forefront_Antispam_Report="SCL:1;SFV:NSPM;DIR:INB;")
    spam = mk(X_Forefront_Antispam_Report="SCL:6;SFV:SPM;DIR:INB;")

    for naam, hd in [("nieuwsbrief", nieuwsbrief), ("auto/intern", intern),
                     ("persoonlijk", persoonlijk), ("spam", spam), ("geen headers", [])]:
        i = spam_info(hd)
        print(f"{naam:13} scl={i['scl']!s:5} bulk={is_bulk(i)!s:5} -> "
              f"{spam_decision(i, has_attachment=(naam == 'spam'))}")