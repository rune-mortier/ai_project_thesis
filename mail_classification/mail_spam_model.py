"""Bestaand spammodel als arm: kauffinger/xlm-roberta-base-finetuned-enron
(XLM-RoBERTa base, getraind op Enron-spam; Engels, bedoeld voor meertalig gebruik).

Krijgt ENKEL het 'mail'-deel. Geeft "spam" of "niet_spam".
Een mail wordt pas spam bij een score >= THRESHOLD; alles eronder gaat verder.
Dit model beslist nooit alleen: bij spam met bijlage of bekende afzender hoort te_controleren.

Snelle test van de labels:  python mail_spam_model.py
"""
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL_ID = "kauffinger/xlm-roberta-base-finetuned-enron"
THRESHOLD = 0.9
_model = _tok = _spam_idx = None


def _load():
    global _model, _tok, _spam_idx
    if _model is None:
        _tok = AutoTokenizer.from_pretrained(MODEL_ID)
        _model = AutoModelForSequenceClassification.from_pretrained(MODEL_ID)
        _model.eval()
        namen = {i: str(n).lower() for i, n in _model.config.id2label.items()}
        gevonden = [i for i, n in namen.items() if "spam" in n and "ham" not in n and "not" not in n]
        if len(gevonden) == 1:
            _spam_idx = gevonden[0]
        else:
            _spam_idx = 1       # SetFit/enron_spam: 0 = ham, 1 = spam. Controleer met de test hieronder.
            print(f"Let op: labelnamen {namen} zeggen niet welk getal spam is; index 1 aangenomen.")
    return _model, _tok, _spam_idx


def spam_probability(mail):
    model, tok, spam_idx = _load()
    tekst = f"{mail.get('subject', '')}\n{mail.get('body', '')}"
    x = tok(tekst, return_tensors="pt", truncation=True, max_length=512)
    with torch.no_grad():
        p = torch.softmax(model(**x).logits, dim=-1)[0]
    return float(p[spam_idx])


def classify(mail, threshold=THRESHOLD):
    return "spam" if spam_probability(mail) >= threshold else "niet_spam"


def classify_veilig(mail, threshold=THRESHOLD):
    """Vooraf vastgelegde combinatie: model + veiligheidsregel (zie spam_decision in mail_headers.py).
    Spamscore onder de drempel      -> niet_spam (gaat verder naar classificatie)
    Spam, maar bijlage of bekende afzender -> te_controleren (HR ziet het)
    Anders spam                      -> spam (verplaatsen, nooit verwijderen)
    """
    from mail_headers import BEKENDE_DOMEINEN, sender_domain
    if spam_probability(mail) < threshold:
        return "niet_spam"
    if mail.get("attachments") or sender_domain(mail.get("from")) in BEKENDE_DOMEINEN:
        return "te_controleren"
    return "spam"


if __name__ == "__main__":
    model, tok, idx = _load()
    print("labels:", model.config.id2label, "| spam-index:", idx)
    tests = [
        "Verhoog uw omzet met 300% - gratis offerte. Vraag vandaag nog aan!",
        "Beste, ik solliciteer graag voor de functie technieker. Mijn cv zit in bijlage.",
        "Uw factuur is vervallen - betaal nu binnen 24 uur",
        "Vraag over openingsuren: wanneer kan ik jullie bereiken?",
        "Win a free iPhone now!!! Click here to claim your prize",
        "Dear HR, please find my CV attached for the technician position.",
    ]
    for t in tests:
        print(round(spam_probability({"subject": t, "body": ""}), 3), "|", t[:60])