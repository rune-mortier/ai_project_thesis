from optimum.onnxruntime import ORTModelForSequenceClassification
from transformers import AutoTokenizer
import torch

model_id = "premmm/xlm-roberta-spam-int8"
model = ORTModelForSequenceClassification.from_pretrained(model_id, file_name="model_quantized.onnx")
tok = AutoTokenizer.from_pretrained(model_id)

print("labels:", model.config.id2label)

def score(text):
    x = tok(text, return_tensors="pt", truncation=True, max_length=512)
    return torch.softmax(model(**x).logits, dim=-1)[0].tolist()

tests = [
    "Verhoog uw omzet met 300% - gratis offerte. Vraag vandaag nog aan!",
    "Beste, ik solliciteer graag voor de functie technieker. Mijn cv zit in bijlage.",
    "Uw factuur is vervallen - betaal nu binnen 24 uur",
    "Vraag over openingsuren: wanneer kan ik jullie bereiken?",
]
for t in tests:
    print([round(p, 3) for p in score(t)], "|", t[:60])