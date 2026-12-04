# Promptlog: lokaal taalmodel (qwen2.5:7b-instruct, temperatuur 0, seed 7)

Alle versies gemeten op `data/dev_50` (50 cv's, `--hard`, seed 11, 343 gevoelige waarden).
Over-redactie in deze tabel: tekenniveau, **zonder** namen (zoals `evaluate.py` toen draaide).

| versie | wat veranderd | recall | recall zonder naam | special | indirect | over-redactie | job verloren | maanden juist |
|---|---|---|---|---|---|---|---|---|
| v1 | eerste prompt | 81,3% | 89,4% | 61,4% | 35,7% | 28,4% | 0,0 pt | 50/50 |
| v2 | naam erbij; geen veldlabels; enkel de zin zelf | 87,5% | 88,7% | 54,5% | 28,6% | 18,5% | 1,1 pt | 48/50 |
| v3 | indirecte onderwerpen concreter; periodes en functies expliciet beschermd | 89,2% | 94,5% | 84,1% | 67,9% | 21,4% | 10,6 pt | 45/50 |
| v3.1 | voorbeeldwaarde uit prompt verwijderd | 86,3% | 92,2% | 84,1% | 57,1% | 14,0% | 6,4 pt | 41/50 |

## Opmerkingen per versie
- **v1** bevatte de hint "stichting tegen kanker", bijna een valstrik uit de testset (`HARD_TRAPS`).
  De resultaten op die valstrik zijn dus niet eerlijk.
- **v2 en v3** bevatten het voorbeeld "27-08-90", de geboortedatum van `cv_001` in dev_50. Het model
  kopieerde dit fragment in andere cv's (6 meldingen "niet in cv" in v3). Verwijderd in v3.1.
- v1 → v2: de winst zit volledig in de naam (34% → 80%); zonder naam is v2 niet beter.
- v2 → v3: special en indirect gaan sterk omhoog, maar job-verlies groeit van 1,1 naar 10,6 pt en
  5 cv's krijgen een foute maandberekening.
- v3 → v3.1: één zin minder, recall -2,9 pt. Het model is gevoelig voor kleine promptwijzigingen.
- Eindbeslissing: v3.1 bevroren (git-tag `llm-prompt-v3_1`). Verder tunen op 50 cv's met n < 15 per
  categorie levert vooral overfitting op.

## Gevolgen voor de eindmeting
- Eindmeting op `data/hard_200` (zie `vergelijking_hard200.md`) deelt de generator met dev_50 en is
  dus geen onafhankelijke test.
- Daarna aangepast, na het zien van de eerste hard_200-resultaten: (1) namen tellen mee in precision en
  over-redactie, (2) `llm_spans` zoekt hoofdletterongevoelig.