# LOG – Mailclassificatie, stap 1: spam / geen spam met een bestaand model

Datum: 2026-12-08 · Project: Crops, blok "AI Classificatie" · Data: synthetisch (mail_generator.py)

> Nog in te vullen of te controleren door jou staat tussen [haakjes].

## Vraag

Kan een bestaand, voorgetraind spammodel (geen eigen model trainen) mails als spam of geen spam labelen,
zonder dat echte sollicitaties in de spammap belanden? Eis uit de spec: nul sollicitaties automatisch
verwijderd of in spam (Q02), en minstens 95% juiste labels voor de volledige classificatie.

## Verwachting vooraf

[Controleer of dit klopt met wat jij verwachtte.]
- Een bestaand spammodel vindt de gewone spam goed.
- Het grootste risico is dat het ook echte sollicitaties als spam ziet.

## Methode

- Sets: `mails_100`, `mails_hard_200`. `mails_dev_30` is nog niet gebruikt.
- Classifiers zien enkel het `mail`-deel. `truth` wordt enkel in `evaluate_mail.py` gelezen.
- Armen:
  1. Regelbaseline `mail_regex.py` (afzender/trefwoorden/cv-bijlage), vierklassen. Commit 6f2343f, tag `mail-regex-v1` [controleer dat de tag gezet is]. De regels zijn na het zien van de hard-set niet aangepast.
  2. `premmm/xlm-roberta-spam-int8` (ONNX, lokaal). Spam bij score >= 0,9. Labels: 0 = ham, 1 = spam (bevestigd via id2label).
  3. `kauffinger/xlm-roberta-base-finetuned-enron`. Spam bij score >= 0,9. Labelnamen niet vermeld op de kaart; spam = index 1 aangenomen, achteraf bevestigd door de resultaten.
  4. Arm 3 + vooraf vastgelegde veiligheidsregel (`classify_veilig`): score < 0,9 → niet_spam; spam met bijlage of bekende afzender → te_controleren; anders spam. Bekende afzenders: linkedin.com, jobsbycrops.be, crops.be en de vier interimkantoren van de generator (aangenomen lijst, niet afgesteld op resultaten).
- Alles draait lokaal; er zijn geen mails naar externe diensten gestuurd.

## Resultaten

### Regelbaseline (vierklassen), mails_100
Accuracy 75,0% (eis 95%). Sollicitaties in spam: 0. Recall sollicitatie 100% (58/58).

| waar \ voorspeld | sollicitatie | spam | overig | te_controleren |
|---|---|---|---|---|
| sollicitatie | 58 | 0 | 0 | 0 |
| spam | 1 | 4 | 5 | 4 |
| overig | 2 | 0 | 4 | 8 |
| te_controleren | 0 | 0 | 5 | 9 |

Per klasse: sollicitatie precision 95,1% / recall 100%; spam 100% / 28,6%; overig 28,6% / 28,6%; te_controleren 42,9% / 64,3%.
Zwak op spam en overig (factuurmails met bijlage → te_controleren, spam als "factuur vervallen" → overig).

### Regelbaseline (vierklassen), mails_hard_200
Accuracy 31,0% (eis 95%). Sollicitaties in spam: **19**. Recall sollicitatie 31,9% (37/116). Mails bij te_controleren: 77.

| waar \ voorspeld | sollicitatie | spam | overig | te_controleren |
|---|---|---|---|---|
| sollicitatie | 37 | 19 | 21 | 39 |
| spam | 1 | 6 | 2 | 19 |
| overig | 16 | 0 | 6 | 6 |
| te_controleren | 0 | 0 | 15 | 13 |

Per klasse: sollicitatie precision 68,5% / recall 31,9%; spam 24,0% / 21,4%; overig 13,6% / 21,4%; te_controleren 16,9% / 46,4%.
Elke structuur scoort 21–46% juist (direct 40%, forwarded 27%, office 29%, chatbot 32%).

### Spammodellen (spam / niet spam)

| Arm | Set | Soll. als spam | Spam gemist | Spam-precision | Overig als spam |
|---|---|---|---|---|---|
| premmm (INT8) | mails_100 | 36 / 58 | 0 / 14 | 23,3% | 10 / 14 |
| premmm (INT8) | hard_200 | 56 / 116 | 0 / 28 | 31,1% | 6 / 28 |
| Enron-XLM-R | mails_100 | 4 / 58 | 0 / 14 | 58,3% | 1 / 14 |
| Enron-XLM-R | hard_200 | 13 / 116 | 2 / 28 | 54,2% | 0 / 28 |

### Enron-XLM-R + veiligheidsregel

| | mails_100 | hard_200 |
|---|---|---|
| Sollicitaties in de spammap | **0 / 58** | **1 / 116** |
| Spam in de spammap | 8 | 20 |
| Spam bij te_controleren | 6 | 6 |
| Spam gemist | 0 | 2 |
| Spam-precision (spammap) | 100% | 95,2% |

Uitkomst per echte klasse (spam / te_controleren / niet_spam):

| waar | mails_100 | hard_200 |
|---|---|---|
| sollicitatie | 0 / 4 / 54 | 1 / 12 / 103 |
| spam | 8 / 6 / 0 | 20 / 6 / 2 |
| overig | 0 / 1 / 13 | 0 / 0 / 28 |
| te_controleren | 0 / 5 / 9 | 0 / 9 / 19 |

Mails bij te_controleren in totaal: 16 van 100 (basis), 27 van 200 (hard); daarvan zijn er 14 en 28 echt onduidelijk volgens de ground truth.

## Interpretatie

- De regelbaseline valt op de hard-set door de mand: accuracy van 75% naar 31%, recall op sollicitatie van 100% naar 32%, en 19 sollicitaties in spam. Op de basisset leek hij sterk omdat de sjablonen de verwachte trefwoorden bevatten; zonder die woorden (en met valstrikwoorden in spam en overige mail) werken trefwoordregels niet. Dit is de ondergrens waartegen de andere armen worden vergeleken.

- Het eerste model (premmm) is onbruikbaar: 62% (basis) en 48% (hard) van de sollicitaties wordt spam. Het vindt alle spam maar noemt de meeste formele zakelijke mails spam (LinkedIn-meldingen, interimvoorstellen, jobsite-inzendingen, ook directe sollicitaties). De 100% op de modelkaart komt van een synthetische set en zegt niets over deze mails.
- Het Enron-model is veel beter (7% en 11% sollicitaties als spam) maar haalt de eis van nul niet als enige beslisser. Foute gevallen: korte, formele of sjabloonachtige mails (doorgestuurde LinkedIn-meldingen, spontane sollicitaties, interimvoorstellen, jobsite-inzendingen).
- De veiligheidsregel haalt het grootste deel van die fouten weg (4 → 0 en 13 → 1). De regel is vooraf vastgelegd en niet aangepast na het zien van de resultaten.
- Lege mails ("geen onderwerp") worden als spam gezien. Door de regel (bijlage) gaan ze naar te_controleren, wat hier klopt.

## Beperkingen

- Data is synthetisch en door dezelfde auteur geschreven als de classifiers. De cijfers zijn optimistisch en zeggen niets over echte mails van Crops.
- Het model is gekozen nadat het eerste model op dezelfde sets was gemeten. Dit is dus een keuze op de testset; de echte test is een nieuwe meting op mails van Crops.
- Met 116 sollicitaties kan "nul" nooit bewezen worden. Ook bij 0 fouten ligt de bovengrens rond 3% (3/n). Voor de eindmeting is een grotere steekproef echte sollicitaties nodig.
- De lijst met bekende afzenders is een aanname (interimkantoren uit de generator). De echte lijst komt van Crops.
- Drempel 0,9 is niet afgesteld; `mails_dev_30` is niet gebruikt.
- De modelkaart van het Enron-model noemt de labels niet; spam = index 1 is afgeleid uit de resultaten.
- Er is geen echt headerfilter (Microsoft SCL) gemeten: synthetische mails hebben geen echte headers.

## Beslissing

- premmm/xlm-roberta-spam-int8 wordt niet gebruikt.
- Enron-XLM-R + veiligheidsregel is de voorlopige spam-arm: voldoet op de basisset (0 sollicitaties in spam), op de hard-set niet volledig (1 van 116). Het model beslist nooit alleen; er wordt niets verwijderd, enkel verplaatst.
- Voor echte mails: tweede onafhankelijk signaal toevoegen: spam alleen als het model én Microsoft (SCL >= 5) het eens zijn. Meten op een HR-gelabelde steekproef.
- Open acties: (1) aan Crops een export van ongeveer 100 geanonimiseerde mails met HR-labels vragen (20 door twee personen nagekeken), plus de lijst met bekende afzenders; (2) junkemail-aanname controleren op de testmailbox; (3) volgende stap: het onderscheid sollicitatie / overig / te_controleren met het lokale taalmodel (Ollama), prompt afstellen op `mails_dev_30`.