"""Regelbaseline voor mailclassificatie (ondergrens, bewust simpel).

Krijgt ENKEL het 'mail'-deel te zien, nooit 'truth'. Labels:
sollicitatie, spam, overig, te_controleren.
Zet een git-tag (regex-v1) voor je de hard-set bekijkt.
"""
import re

LABELS = ["sollicitatie", "spam", "overig", "te_controleren"]

SOLLICITATIE_WOORDEN = re.compile(
    r"sollicit|vacature|\bcv\b|curriculum|kandidaat|motivatie|application|apply|resume", re.I)
CV_BIJLAGE = re.compile(r"(\bcv\b|curriculum|resume|lebenslauf)", re.I)
SPAM_WOORDEN = re.compile(
    r"korting|gratis|winnen|gewonnen|promo|aanbieding|uitschrijven|unsubscribe|"
    r"click here|klik hier|free\b|offer|lottery|bitcoin|crypto|\b\d+\s?%\s?off", re.I)


def _get(d, *keys, default=""):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def view(mail):
    """Haalt de velden uit een mail-dict, tolerant voor veldnamen."""
    bijlagen = _get(mail, "attachments", "bijlagen", "attachment_names", default=[])
    if isinstance(bijlagen, str):
        bijlagen = [bijlagen]
    bijlagen = [b if isinstance(b, str) else str(_get(b, "name", "naam")) for b in bijlagen]
    return {
        "van": str(_get(mail, "from", "from_addr", "sender", "van")),
        "onderwerp": str(_get(mail, "subject", "onderwerp")),
        "tekst": str(_get(mail, "text", "body", "tekst")),
        "bijlagen": bijlagen,
    }


def classify(mail):
    v = view(mail)
    tekst = f"{v['onderwerp']}\n{v['tekst']}"
    cv_bijlage = any(CV_BIJLAGE.search(b) for b in v["bijlagen"])
    soll = bool(SOLLICITATIE_WOORDEN.search(tekst)) or cv_bijlage
    spam = bool(SPAM_WOORDEN.search(tekst))
    if soll and spam:
        return "te_controleren"          # tegenstrijdige signalen
    if soll:
        return "sollicitatie"
    if spam:
        return "spam"
    if v["bijlagen"]:
        return "te_controleren"          # bijlage zonder duidelijk signaal
    return "overig"