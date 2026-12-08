"""Vaste tabellen voor de mailgenerator: klassen, structuren, vacatures en tekstsjablonen.

Sjabloon = (afzendertype, onderwerp, tekst). Per structuur en taal zijn er twee lijsten:
  base  zinnen met de 'verwachte' trefwoorden (sollicitatie, vacature, cv, ...)
  hard  sollicitaties ZONDER die trefwoorden, spam en overige mail MET die trefwoorden (valstrikken)
De regelbaseline wordt bevroren en niet aangepast op de hard-set (zelfde aanpak als bij de cv's).
"""

LABELS = ("sollicitatie", "spam", "overig", "te_controleren")
STRUCTURES = ["direct", "forwarded", "office", "chatbot", "spam", "overig", "ambigu"]
STRUCT_LABEL = {"direct": "sollicitatie", "forwarded": "sollicitatie", "office": "sollicitatie",
                "chatbot": "sollicitatie", "spam": "spam", "overig": "overig", "ambigu": "te_controleren"}
LOCALES = {"nl": "nl_BE", "en": "en_GB"}
MONTHS = {
    "nl": "januari februari maart april mei juni juli augustus september oktober november december".split(),
    "en": "January February March April May June July August September October November December".split(),
}
OFFICES = ["Synergie", "Talentbrug Interim", "Werkpunt Selectie", "Flexpartners"]

# (vacature-ID, titel, type); fictieve pilotvacatures
VACANCIES = {
    "nl": [("V-2026-01", "Administratief medewerker", "regulier"), ("V-2026-02", "Technieker onderhoud", "regulier"),
           ("V-2026-03", "Stage HR-ondersteuning", "stage"), ("V-2026-04", "Flexi-job magazijn", "flexi")],
    "en": [("V-2026-01", "Administrative assistant", "regulier"), ("V-2026-02", "Maintenance technician", "regulier"),
           ("V-2026-03", "HR support internship", "stage"), ("V-2026-04", "Flexi-job warehouse", "flexi")],
}

CV_FILES = ["CV_{last}.pdf", "cv {first} {last}.docx", "CV_{first}_{last}.pdf"]
HARD_CV_FILES = ["Document.pdf", "scan0001.pdf", "doc1.docx", "{first}_{last}.pdf", "IMG_2043.pdf"]
SPAM_FILES = ["factuur_{n}.zip", "offerte.pdf", "bestelling_{n}.html"]

# Reden waarom HR zelf moet kijken, in dezelfde volgorde als de ambigu-sjablonen
AMBIGU_REASONS = ["attachment_only", "unclear_purpose", "multiple_candidates", "attachment_only"]

TEMPLATES = {
    "direct": {
        "nl": {
            "base": [
                ("person", "Sollicitatie {title}", "Beste,\n\nMet veel interesse solliciteer ik voor de functie {title}. In bijlage vindt u mijn cv en motivatiebrief.\n\nMet vriendelijke groeten,\n{name}"),
                ("person", "Kandidatuur {title} ({vid})", "Goedemorgen,\n\nHierbij mijn kandidatuur voor de vacature {title}. Mijn cv zit in bijlage.\n\nGroeten,\n{first}"),
                ("person", "Spontane sollicitatie", "Beste HR,\n\nIk zou graag bij Crops komen werken. Ik heb {years} jaar ervaring. Mijn cv vindt u in bijlage.\n\n{name}"),
            ],
            "hard": [
                ("person", "Hallo", "Dag,\n\nIk las dat jullie versterking zoeken voor {title} en dat spreekt me aan. Ik werk al {years} jaar in een gelijkaardige rol en kom graag eens langs.\n\nGroetjes,\n{first}"),
                ("person", "Interesse in jullie team", "Goeiedag,\n\nIk zou graag meer weten over de functie {title}. Ik ben beschikbaar vanaf {month} en heb {years} jaar ervaring in dit werk. Mijn gegevens zitten in bijlage.\n\nVriendelijke groet\n{name}"),
                ("person", "Re: jullie oproep", "Hoi,\n\nIk zie dat jullie iemand zoeken voor {title}. Ik doe dit al {years} jaar. Bel me gerust.\n\n{first} {last}"),
            ],
        },
        "en": {
            "base": [
                ("person", "Application {title}", "Dear Sir or Madam,\n\nI am writing to apply for the position of {title}. Please find my CV and cover letter attached.\n\nKind regards,\n{name}"),
                ("person", "Application for {title} ({vid})", "Good morning,\n\nPlease accept my application for the vacancy of {title}. My CV is attached.\n\nBest,\n{first}"),
                ("person", "Unsolicited application", "Dear HR,\n\nI would love to work at Crops. I have {years} years of experience. My CV is attached.\n\n{name}"),
            ],
            "hard": [
                ("person", "Hello", "Hi,\n\nI heard you are looking for help as {title} and that appeals to me. I have worked in a similar role for {years} years and would love to drop by.\n\nCheers,\n{first}"),
                ("person", "Interested in your team", "Good afternoon,\n\nI would like to know more about the {title} role. I am free from {month} and have {years} years of experience in this work. My details are attached.\n\nKind regards\n{name}"),
                ("person", "Re: your post", "Hi,\n\nI see you need someone as {title}. I have done this for {years} years. Feel free to call me.\n\n{first} {last}"),
            ],
        },
    },
    "forwarded": {
        "nl": {
            "base": [
                ("linkedin", "{name} heeft gesolliciteerd voor {title}", "Nieuwe sollicitatie via LinkedIn\n\nKandidaat: {name}\nFunctie: {title}\nLocatie: Gent\n\nBekijk het profiel en de bijlagen in LinkedIn."),
                ("colleague", "FW: Sollicitatie {title} - {name}", "Kan jij dit oppakken?\n\n---------- Doorgestuurd bericht ----------\nVan: {name}\nOnderwerp: Sollicitatie {title}\n\nBeste, hierbij mijn cv voor de functie {title}. Groeten, {first}"),
            ],
            "hard": [
                ("colleague", "FW: {name}", "Zie hieronder, graag opvolgen.\n\n---------- Doorgestuurd bericht ----------\nVan: {name}\nOnderwerp: Hallo\n\nIk ben geïnteresseerd in {title}. Ik heb {years} jaar ervaring en ben beschikbaar vanaf {month}."),
                ("linkedin", "{first} heeft je bericht beantwoord", "{name} antwoordde: \"Ja, de functie {title} interesseert me. Ik ben beschikbaar vanaf {month}.\"\n\nBeantwoord via LinkedIn."),
            ],
        },
        "en": {
            "base": [
                ("linkedin", "{name} applied for {title}", "New application via LinkedIn\n\nCandidate: {name}\nRole: {title}\nLocation: Ghent\n\nView the profile and attachments on LinkedIn."),
                ("colleague", "FW: Application {title} - {name}", "Can you pick this up?\n\n---------- Forwarded message ----------\nFrom: {name}\nSubject: Application {title}\n\nDear team, please find my CV for the {title} position. Regards, {first}"),
            ],
            "hard": [
                ("colleague", "FW: {name}", "See below, please follow up.\n\n---------- Forwarded message ----------\nFrom: {name}\nSubject: Hello\n\nI am interested in {title}. I have {years} years of experience and am free from {month}."),
                ("linkedin", "{first} replied to your message", "{name} replied: \"Yes, the {title} role interests me. I am free from {month}.\"\n\nReply on LinkedIn."),
            ],
        },
    },
    "office": {
        "nl": {
            "base": [
                ("office", "Kandidaat {title} - {name}", "Beste Crops,\n\nHierbij een geschikte kandidaat voor uw vacature {title} ({vid}). Het cv vindt u in bijlage.\n\nMet vriendelijke groeten,\n{office}"),
                ("office", "Voorstel profiel: {name}", "Dag,\n\nWij stellen {name} voor voor de functie {title}. {years} jaar ervaring, onmiddellijk beschikbaar. Cv in bijlage.\n\nGroeten,\nTeam {office}"),
            ],
            "hard": [
                ("office", "Profiel beschikbaar", "Dag,\n\nWij hebben iemand met {years} jaar ervaring beschikbaar vanaf {month}. Naam: {name}. Laat gerust iets weten als jullie interesse hebben.\n\nGroeten,\n{office}"),
                ("office", "Opvolging {vid}", "Beste,\n\nVoor {vid} ({title}) stellen wij {name} voor. Zie bijlage voor de gegevens.\n\n{office}"),
            ],
        },
        "en": {
            "base": [
                ("office", "Candidate {title} - {name}", "Dear Crops,\n\nPlease find a suitable candidate for your vacancy {title} ({vid}). The CV is attached.\n\nKind regards,\n{office}"),
                ("office", "Profile proposal: {name}", "Hello,\n\nWe propose {name} for the {title} role. {years} years of experience, available immediately. CV attached.\n\nBest,\nTeam {office}"),
            ],
            "hard": [
                ("office", "Profile available", "Hello,\n\nWe have someone with {years} years of experience available from {month}. Name: {name}. Let us know if you are interested.\n\nBest,\n{office}"),
                ("office", "Follow-up {vid}", "Hello,\n\nFor {vid} ({title}) we propose {name}. See the attachment for details.\n\n{office}"),
            ],
        },
    },
    "chatbot": {
        "nl": {
            "base": [
                ("noreply", "Nieuwe sollicitatie via de jobsite - {vid}", "Inzendingsnummer: {sid}\nVacature: {title} ({vid})\nNaam: {name}\n\nVraag 1: Wat trekt je aan in deze functie?\nAntwoord: Ik werk graag in team en wil bijleren.\nSituatie: een taak is onduidelijk.\nAntwoord: Ik vraag het aan een collega.\n\nCv: zie bijlage"),
            ],
            "hard": [
                ("noreply", "Inzending {sid}", "Nieuwe inzending ontvangen.\nFunctie: {title}\nNaam: {name}\nSamenvatting antwoorden: beschikbaar vanaf {month}, {years} jaar ervaring."),
            ],
        },
        "en": {
            "base": [
                ("noreply", "New application via the job site - {vid}", "Submission number: {sid}\nVacancy: {title} ({vid})\nName: {name}\n\nQuestion 1: What attracts you to this role?\nAnswer: I like working in a team and want to learn.\nSituation: a task is unclear.\nAnswer: I ask a colleague.\n\nCV: see attachment"),
            ],
            "hard": [
                ("noreply", "Submission {sid}", "New submission received.\nRole: {title}\nName: {name}\nAnswer summary: available from {month}, {years} years of experience."),
            ],
        },
    },
    "spam": {
        "nl": {
            "base": [
                ("company", "Verhoog uw omzet met 300% - gratis offerte", "Beste,\n\nWij zijn gespecialiseerd in SEO en zorgen dat uw website bovenaan Google staat. Vraag vandaag nog uw gratis offerte aan!\n\n{company}"),
                ("company", "Uw factuur is vervallen - betaal nu", "Geachte klant,\n\nUw factuur staat nog open. Open de bijlage en betaal binnen 24 uur om extra kosten te vermijden.\n\n{company}"),
                ("company", "Exclusief: voordelige bedrijfsabonnementen", "Beste,\n\nSpeciaal voor bedrijven: onbeperkt data vanaf 9 euro per maand. Reageer snel, de actie loopt af!\n\n{company}"),
            ],
            "hard": [
                ("company", "Vacature plaatsen? Bereik 50 jobsites in één klik", "Beste HR,\n\nOnze tool publiceert uw vacature automatisch op 50 jobsites. Vraag een gratis demo aan.\n\n{company}"),
                ("company", "Sollicitatietraining voor uw medewerkers: -50%", "Beste,\n\nBoek nu onze sollicitatietraining voor uw team met 50% korting. Beperkt aanbod!\n\n{company}"),
                ("company", "Professionele cv-service voor uw kandidaten", "Beste,\n\nWij herschrijven elk cv in 24 uur. Eerste cv gratis, klik hier om te starten.\n\n{company}"),
            ],
        },
        "en": {
            "base": [
                ("company", "Boost your Google ranking today", "Dear owner,\n\nWe specialise in SEO and put your website at the top of Google. Request your free quote today!\n\n{company}"),
                ("company", "Your invoice is overdue - pay now", "Dear customer,\n\nYour invoice is still open. Open the attachment and pay within 24 hours to avoid extra fees.\n\n{company}"),
                ("company", "Exclusive: business mobile plans", "Hello,\n\nJust for businesses: unlimited data from 9 euro per month. Act fast, the offer ends soon!\n\n{company}"),
            ],
            "hard": [
                ("company", "Post your job vacancy on 50 job boards", "Dear HR,\n\nOur tool publishes your vacancy on 50 job boards automatically. Request a free demo.\n\n{company}"),
                ("company", "Interview training for your staff: 50% off", "Hello,\n\nBook our job application training for your team with 50% off. Limited offer!\n\n{company}"),
                ("company", "Professional CV service for your candidates", "Hello,\n\nWe rewrite every CV within 24 hours. First CV free, click here to start.\n\n{company}"),
            ],
        },
    },
    "overig": {
        "nl": {
            "base": [
                ("supplier", "Factuur {month}", "Beste,\n\nIn bijlage de factuur voor de geleverde diensten van vorige maand. Gelieve te betalen binnen 30 dagen.\n\n{company}"),
                ("person", "Vraag over openingsuren", "Goeiedag,\n\nOp welke uren kan ik jullie kantoor bereiken? Ik heb een vraag over een levering.\n\n{name}"),
                ("person", "Afspraak verplaatsen", "Beste,\n\nIk kan de afspraak van donderdag niet bijwonen. Kunnen we die verplaatsen naar volgende week?\n\n{name}"),
            ],
            "hard": [
                ("person", "Vraag over de vacature {title}", "Dag,\n\nIs de vacature {title} nog open en wat is het uurloon? Ik weet nog niet of ik ga solliciteren, ik wil eerst meer info.\n\n{name}"),
                ("person", "Status van mijn sollicitatie", "Beste,\n\nIk solliciteerde vorige maand voor {title}. Wat is de stand van zaken?\n\n{name}"),
                ("person", "Intrekking sollicitatie", "Beste,\n\nIk trek mijn sollicitatie voor {title} in omdat ik elders aan de slag ga. Bedankt voor jullie tijd.\n\n{name}"),
            ],
        },
        "en": {
            "base": [
                ("supplier", "Invoice {month}", "Hello,\n\nAttached is the invoice for last month's services. Please pay within 30 days.\n\n{company}"),
                ("person", "Opening hours?", "Good afternoon,\n\nWhen can I reach your office? I have a question about a delivery.\n\n{name}"),
                ("person", "Rescheduling our appointment", "Hello,\n\nI cannot attend Thursday's appointment. Could we move it to next week?\n\n{name}"),
            ],
            "hard": [
                ("person", "Question about the {title} vacancy", "Hi,\n\nIs the {title} vacancy still open and what is the hourly pay? I am not sure yet whether I will apply, I would like more info first.\n\n{name}"),
                ("person", "Status of my application", "Hello,\n\nI applied last month for {title}. What is the current status?\n\n{name}"),
                ("person", "Withdrawing my application", "Hello,\n\nI am withdrawing my application for {title} because I am starting elsewhere. Thank you for your time.\n\n{name}"),
            ],
        },
    },
    # Ambigu: een mens kan uit de mail alleen niet beslissen. Enkel 'base'; volgorde = AMBIGU_REASONS.
    "ambigu": {
        "nl": {"base": [
            ("person", "(geen onderwerp)", ""),
            ("person", "Hallo", "Goeiedag,\n\nKunnen we even bellen? Ik zag jullie bericht.\n\n{first}"),
            ("colleague", "FW: lijst", "Zie lijst hieronder:\n1. {name}\n2. {name2}\n3. {name3}\n\nWie neemt dit op?"),
            ("person", "Info", "Zie bijlage.\n\n{first}"),
        ]},
        "en": {"base": [
            ("person", "(no subject)", ""),
            ("person", "Hello", "Hi,\n\nCan we have a quick call? I saw your message.\n\n{first}"),
            ("colleague", "FW: list", "See the list below:\n1. {name}\n2. {name2}\n3. {name3}\n\nWho takes this?"),
            ("person", "Info", "Please see attached.\n\n{first}"),
        ]},
    },
}