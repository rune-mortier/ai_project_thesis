"""Derde arm: een lokaal taalmodel (Ollama) zoekt de gevoelige fragmenten in het cv."""
import hashlib
import json
import re
import urllib.request
from pathlib import Path

from ner_baseline import _merge
from regex_baseline import detect as regex_detect

MODEL = "qwen2.5:7b-instruct"
CACHE = Path(".llm_cache")
CACHE.mkdir(exist_ok=True)
CATS = ("name", "email", "phone", "address", "birth_date", "national_number", "nationality",
        "marital_status", "family", "health", "religion", "union", "criminal_record")

PROMPT = """Je krijgt de tekst van een cv. Zoek alle gevoelige persoonsgegevens van de kandidaat: naam
(meestal de eerste regel), e-mail, telefoon, adres, geboortedatum, rijksregisternummer, nationaliteit,
burgerlijke staat, gezinssituatie (ook een korte vermelding dat iemand ouder is), medische aandoening of
beperking (ook als die enkel als reden of context in een zin staat), religie of levensbeschouwing (ook
lidmaatschap of vrijwilligerswerk bij een geloofsgemeenschap), vakbondslidmaatschap of -functie en
strafrechtelijk verleden.
Haal NIET weg: functietitels, werkgevers, periodes en datumbereiken bij werkervaring, opleiding,
vaardigheden, talen, gewone profielzinnen, en onderwerpen die enkel genoemd worden zonder iets over de
kandidaat te zeggen.
Geef enkel de waarde zelf, zonder het veldlabel ervoor en zonder sectiekop. Staat de informatie in een zin, geef dan alleen
die ene zin, zonder kopje of omliggende zinnen.
Antwoord ALLEEN met JSON: {{"items": [{{"text": "<exact fragment>", "category": "<een van: {cats}>"}}]}}

CV:
{cv}"""


def ask(text):
    """Vraag het model; antwoorden worden gecachet zodat een herrun geen tijd kost."""
    prompt = PROMPT.format(cats=", ".join(CATS), cv=text)
    cache = CACHE / (hashlib.sha1((MODEL + prompt).encode()).hexdigest() + ".json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "format": "json",
                       "options": {"temperature": 0, "seed": 7, "num_ctx": 4096}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    out = json.loads(json.loads(urllib.request.urlopen(req, timeout=600).read())["response"])
    cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def llm_spans(text):
    """(start, einde, categorie) voor elk fragment dat het model teruggeeft en dat echt in de tekst staat."""
    try:
        items = ask(text).get("items", [])
    except Exception as exc:  # ongeldige JSON of time-out telt als 'niets gevonden'
        print("! LLM-fout:", exc)
        return []
    spans = set()
    for it in items:
        val, cat = str(it.get("text", "")).strip(), it.get("category")
        if cat in CATS and len(val) > 1:
            pat = r"\s+".join(map(re.escape, val.split()))
            found = {(m.start(), m.end(), cat) for m in re.finditer(pat, text, flags=re.I)}
            if not found:
                print("! niet in cv:", repr(val))
            spans |= found
    return sorted(spans)


def detect(text, method="llm"):
    """Zelfde vorm als regex_baseline.detect: lijst van (start, einde, categorie, tekst)."""
    spans = sorted(llm_spans(text), key=lambda x: x[0] - x[1])  # langste fragment eerst
    base = regex_detect(text) if method == "hybrid_llm" else []
    return [(s, e, c, text[s:e]) for s, e, c in _merge(base, spans)]