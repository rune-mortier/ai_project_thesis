# Experimentlog: redactie van gevoelige gegevens in cv's

## Exp 01-03: baselines op synthetische set (100 cv's, seed 42)

**Vraag**: hoeveel gevoelige gegevens laten regex, NER (spaCy) en hybrid staan?
**Methode**: `evaluate.py --method regex|ner|hybrid`, ground truth uit `cv_generator.py`.
**Data**: `data/synthetic_100` (NL/EN, 3 lay-outs), niet in git; reproduceerbaar met seed 42.

**Resultaten**: zie `vergelijking.md`
- regex en hybrid: 100% recall (645 waarden), 99,6% precision, 0 ervaringsverlies
- NER alleen: 27% recall, 70% precision, `special` 0%

**Iteratie**: eerste run regex gaf 93,4% recall (`archief/exp01_regex_100_v1.json`).
- Meetfout 1: foto's telden als lek in `special` (fix in evaluate.py)
- Meetfout 2: taal "Nederlands" werd als nationaliteitslek geteld (talensectie gemaskeerd)
- Regexfout: Belgisch vast nummer met slash ("02/ 250 58 54"), patroon toegevoegd

**Interpretatie**: 100% is een bovengrens. Regexlijsten en generator gebruiken dezelfde woorden (circulair).

**Beperkingen**
- Over-redactie meet enkel tekens buiten alle ground-truth-spans, geen verkeerde labels
- 2 `national_number`-detecties zijn eigenlijk telefoonnummers (label fout, niets gelekt)
- Foto's niet meegeteld in tekstcijfers

**Beslissing**: regex bevriezen (tag `regex-v1`) en meten op een moeilijkere set.

## Exp 04-06: moeilijke set (200 cv's, seed 7, `--hard`)

**Vraag**: houden regex, NER en hybrid stand op cv's met woorden, labels, formaten en
formuleringen die niet in de regexlijsten staan?
**Verwachting vooraf**: regex zakt sterk, want de lijsten waren afgestemd op de eerste generator.
**Methode**: dezelfde `evaluate.py` en dezelfde regex (tag `regex-v1`, niet aangepast op deze set).
**Data**: `data/hard_200`, gegenereerd met `cv_generator.py --n 200 --seed 7 --hard`.
Elke gevoelige waarde heeft een `variant` (unseen_word, other_phrase, other_label, other_format).
Ongeveer 40% van de cv's bevat een valstrik: een niet-gevoelige regel met een trefwoord
(bijv. "Stichting tegen Kanker").

**Resultaten** (`experiments/exp04-06_*.json`, `vergelijking.md`)

| methode | recall | special | discrim. | identifier | direct | indirect | precision | over-redactie |
|---|---|---|---|---|---|---|---|---|
| regex | 41,4% | 14,7% | 16,6% | 61,3% | 44,7% | 1,0% | 76,3% | 40,2% |
| ner | 20,6% | 0,0% | 6,2% | 33,3% | 22,3% | 0,0% | 62,3% | 26,5% |
| hybrid | 51,3% | 14,7% | 22,7% | 75,4% | 55,4% | 1,0% | 72,8% | 38,6% |

Ervaring in maanden 200/200 juist en 0 verloren skills, voor alle methodes.

**Vergelijking met de makkelijke set**: regex en hybrid zakken van 100% naar 41,4% en 51,3% recall.

**Interpretatie**
- Regex vindt enkel wat een vast patroon of trefwoord heeft (e-mail, naam, rijksregisternummer,
  "n kinderen"). Nationaliteit, burgerlijke staat, religie en vakbond: 0% (woorden buiten de lijsten).
  Adres: 0% (postcode vóór gemeente). Gezondheid, strafregister en indirecte zinnen: bijna niets.
- NER vindt adressen (67% strikt) en een deel van de geboortedata, die regex mist. Daardoor wint
  hybrid ongeveer 10 procentpunten op regex. Op `special` doet NER niets (geen entiteitstype).
- `special` is het gevaarlijkst en het slechtst gedekt (14,7%). Dit motiveert een derde methode
  (lokaal taalmodel) die zinnen zonder vast patroon kan herkennen.

**Bevindingen**
- Het regex-adrespatroon leest "October 28, 1999 in ..." als "huisnummer, postcode" en wist de hele
  zin ervoor mee (11 detecties, 0 juist).
- NER-adres: 208 detecties, 122 juist. Oorzaak van de valse detecties nog niet onderzocht.

**Beperkingen**
- De set is door mij ontworpen, niet uit echte cv's gehaald. De variaties zijn plausibel maar niet bewezen.
- Woorden bewust buiten de lijsten gekozen, dus regex is hier per constructie kwetsbaar. De 41,4% zegt
  iets over gevoeligheid voor onbekende woorden, niet over regex in het algemeen.
- De strikte recall is bij adressen te mild (NER haalt vaak enkel de gemeente weg), de gedeeltelijke
  maat is ruis bij cijferwaarden. Een positionele tekencoverage-maat volgt.
- Informatieverlies is 0 omdat de valstrikken geen skills of functies bevatten. Nog niet meetbaar.
- Over-redactie meet enkel tekens buiten alle ground-truth-spans, geen verkeerde labels.

**Beslissing / volgende stap**
1. Tekencoverage-maat en recall per variant toevoegen aan evaluate.py.
2. Valstrikken met utility toevoegen (functietitel of werkgever met trefwoord), zodat verlies meetbaar wordt.
3. Derde methode (lokaal taalmodel) voorbereiden zodra de hardware duidelijk is.

> Opmerking 04/12: de over-redactiecijfers in deze sectie (40,2 / 26,5 / 38,6%) zijn berekend met de oude maat
> (enkel tekens buiten alle ground-truth-spans, namen niet meegeteld). De runs zijn herdraaid met de
> tekenniveau-maat; zie Exp 07-08 en `vergelijking_hard200.md` voor de huidige cijfers.

## Exp 07-08: lokaal taalmodel op de moeilijke set (200 cv's, seed 7)

**Vraag**: vindt een lokaal taalmodel de gevoelige gegevens die regex en NER missen, en wat kost dat
aan bruikbare informatie?
**Verwachting vooraf** (uit Exp 04-06): het model vangt zinnen zonder vast patroon (special, indirect).
**Methode**: Ollama, qwen2.5:7b-instruct, temperatuur 0, seed 7. `llm` = enkel het model, `hybrid_llm` =
regex ∪ model. Prompt v3.1 (zie `llm_prompt_log.md`), bevroren op dev_50 (tag `llm-prompt-v3_1`).
**Data**: `data/hard_200` (zelfde set als Exp 04-06). Alle vijf methodes opnieuw gedraaid met dezelfde
code (tag `hard200-final`).

**Resultaten** (`experiments/vergelijking_hard200.md`)

| methode | recall | special | indirect | precision | over-redactie | maanden juist | functies verloren |
|---|---|---|---|---|---|---|---|
| regex | 41,4% | 14,7% | 1,0% | 83,8% | 37,4% | 200/200 | 0,0 pt |
| ner | 20,6% | 0,0% | 0,0% | 64,3% | 17,8% | 200/200 | 0,0 pt |
| hybrid | 51,3% | 14,7% | 1,0% | 73,5% | 36,4% | 200/200 | 0,0 pt |
| llm | 85,2% | 75,6% | 53,0% | 94,6% | 12,0% | 178/200 | 4,4 pt |
| hybrid_llm | 93,3% | 75,6% | 53,0% | 88,9% | 24,9% | 178/200 | 4,4 pt |

**Interpretatie**
- Het model haalt de categorieën waar regex en NER bijna nul haalden: special van 14,7% naar 75,6%,
  indirecte lekken van 1,0% naar 53,0%.
- `hybrid_llm` vindt vooral identifiers beter (99,6% tegenover 86,4%), voornamelijk door de naam: de
  regex-titelheuristiek haalt 100%, het model alleen niet. Dat kost over-redactie (24,9% tegenover 12,0%).
- Bruikbare info gaat verloren: 22 van de 200 cv's (11%) krijgen een foute ervaringsberekening en
  functies verliezen 4,4 pt. Op dev_50 zag ik als oorzaak dat het model werkperioden of functieregels
  onder een verkeerde categorie wist (geboortedatum, adres, rijksregisternummer, strafregister).
  Een instructie in de prompt ("haal periodes niet weg") voorkwam dat niet.
- Op dev_50 (v3.1) misten 19 van de 24 gemiste namen in Engelstalige cv's. De oorzaak is niet
  onderzocht; mogelijk neemt het model Engelse bedrijfsnamen voor de naam van de kandidaat.

**Beperkingen**
- Over-redactie en precision gebruiken nu de tekenniveau-maat en tellen namen mee; Exp 01-06 gebruikten de
  oude maat. Ik heb die correctie aangebracht nadat ik de eerste resultaten had gezien.
- De prompt is mede gevormd op dev_50, dat uit dezelfde generator komt als hard_200. hard_200 is dus
  geen onafhankelijke test. v2 en v3 bevatten een voorbeeld uit een testcv (verwijderd in v3.1).
- De `llm_spans`-zoekactie is na de eerste run hoofdletterongevoelig gemaakt (fragmenten in kleine
  letters werden eerder niet gevonden).
- Kleine categorieën: vakbond n=30, strafregister n=11.
- Eén model, één seed, enkel synthetische cv's.

**Beslissing / volgende stap**
1. Geanonimiseerde cv's bij Crops aanvragen en de vijf methodes daarop meten.
2. Een aparte, benoemde combinatie meten (regex voor identifiers, model voor vrije tekst) op een nieuwe
   seed, en die expliciet als post hoc rapporteren.
3. Aanbeveling voor het team: neutrale placeholder (`[VERWIJDERD]`) in plaats van de categorie, foto's apart
   uit de extractie halen, HR blijft de uitvoer controleren.

## Exp 09: regels op CVReader-uitvoer (hard_21, n=200, seed 21)
- Totale recall 50,7%; identifier 77,8%; discriminatory 15,9%; special 18,1%.
- Functies 100%, maanden juist 200/200, skills 99,6%.
- Strenge recall rijksregisternummer (48,0%) is een artefact: de cijfers van de geboortedatum
  staan elders nog in het cv. Het volledige nummer is in 25/25 gevallen gewist.
- Fout gevonden, bewust niet aangepast (testset): het adrespatroon ziet "May 9, 1986 Skills Teamwork"
  als adres. In 4 cv's ging een skill (deels) verloren; oorzaak nagekeken bij cv_050.
- `special` (18,1%) bevat ook het rijksregisternummer (25/25 gevonden). Zonder dat veld vinden de regels
  5/141 (3,5%) van gezondheid, religie, vakbond en strafverleden.

## Exp 10: regels + gemma4:e4b + guard (hard_21, n=200, seed 21, post hoc combinatie)
- Totale recall 96,9% (exp09: 50,7%); identifier 100%; discriminatory 90,6%.
- Gezondheid, religie, vakbond en strafverleden samen: 140/141 (exp09: 5/141).
- Functies 100%, maanden juist 200/200, skills 99,6%, 0 sanitizer-fouten, 1,6 s per cv.
- 41 lekken: 28 geboortedatum, 7 gezin, 3 burgerlijke staat, 2 nationaliteit, 1 vakbond.
- Oorzaak geboortedatum: in 26/28 gevallen staat de datum twee keer in het cv, in een andere notatie,
  en geeft het model er maar één terug.
- Guard: 0 ingrepen in 69 nagekeken cv's (39 met lek + 30 andere). De behouden periodes zijn dus
  niet aantoonbaar aan de guard te danken.
- Beperking: synthetische cv's uit dezelfde generator als de set waarop de prompt gevormd is, en één run.
- Niet rechtstreeks te vergelijken met exp08: ander model, andere set en andere tekstextractie.

## Exp 11 en 12: effect van de datumfix (hard_22, n=200, seed 22, gemma4:e4b)
Zelfde cv's, code van voor (exp11, commit 0ee740d) en na (exp12) de fix. De fix is ontworpen op hard_21.
- Totale recall 97,4% -> 99,2% (35 -> 10 lekken, in 9 van de 200 cv's).
- Geboortedatum 84,7% -> 98,9% (27 -> 2 lekken). Skills 99,8% -> 100%.
- Identifier 100%; gezondheid, religie, vakbond en strafverleden 127/127, in beide runs.
- Functies 100%, maanden juist 200/200, 0 sanitizer-fouten, ongeveer 1,5 s per cv.
- Resterende lekken: 3 gezin, 3 nationaliteit, 2 burgerlijke staat, 2 geboortedatum.
- Strenge recall religie (70,5%) is een artefact: in 13/13 nagekeken gevallen was de geloofsterm gewist.
- Beperking: hard_22 komt uit dezelfde generator als hard_21, met dezelfde zinspatronen. Het is een
  nieuwe steekproef, geen bewijs voor echte cv's. De recall telt een waarde als gewist zodra ze niet
  meer volledig in de tekst staat; de geboorteplaats kan nog zichtbaar zijn.

## Exp 13: impact van de sanitizer op CVExtractor (hard_22, n=200, gemma4:e4b)
Zelfde extractor op het originele en het opgeschoonde cv.
- Echte skills gevonden: 82,9% origineel, 83,2% opgeschoond (729 en 731 van 879).
  17 cv's minder, 167 evenveel, 16 meer. Geen meetbaar verlies.
- Functietitel juist: 121/200 origineel, 60/200 opgeschoond (74 verloren, 13 gewonnen).
- Oorzaak titel: de functie staat nog in de tekst, maar de extractor-prompt laat een lege titel toe als er
  geen kopregel is. Dat gebeurt vaker op opgeschoonde tekst.
- Geen enkel cv met [VERWIJDERD] als skill of titel.
- Beperking: de extractor is gericht op technische cv's, deze set op magazijn en administratie.

## Exp 14: extractor met aangepaste prompt (hard_22, n=200), niet gekozen
- Functietitel juist: 200/200 op origineel en opgeschoond (exp13: 121 en 60).
- Echte skills gevonden: 83,5% origineel, 82,4% opgeschoond.
- Niet gekozen: de pipeline vult een lege titel nu aan met `title_fallback.py`, zodat de prompt gelijk blijft.
  Die aanpak is niet op deze set gemeten.

## Exp 15: sanitizer na de naamfix (hard_23, n=200, seed 23, gemma4:e4b, Faker 40.44.0)
- Totale recall 98,5% (20 van 1305 gelekt, in 19 cv's); identifier 100%.
- Functies en skills 100%, maanden juist 200/200, 0 sanitizer-fouten, 1,6 s per cv.
- Lekken: 9 gezin, 6 nationaliteit, 3 geboortedatum, 1 burgerlijke staat, 1 vakbond.
- Verschil met exp12 (99,2%) komt niet door de naamfix: de regels van voor en na de fix geven op alle
  400 cv's van hard_22 en hard_23 dezelfde detecties.
- Exp12 en exp15 samen (n=400): recall 98,9% (30 van 2635 gelekt), 28 cv's (7%) met minstens een lek.
- Beperking: de naam staat in deze cv's altijd op een eigen regel. De naamfix zelf is dus alleen getest
  met unit tests en in de demo, niet met deze set.