"""PoC: mails uit een mailbox lezen (Microsoft Graph) en classificeren als spam of geen spam.

Gebruik (PowerShell):
  $env:GRAPH_TOKEN = "<token uit Graph Explorer, tabblad 'Access token'>"
  python mail_poc.py                      # toont enkel het label per mail (verplaatst niets)
  python mail_poc.py --top 30
  python mail_poc.py --verplaats          # verplaatst spam naar de map 'Spam (PoC)' (nooit verwijderen)

Het model draait lokaal; er gaat niets naar een externe AI-dienst. Mailtekst wordt niet opgeslagen.
Uitkomsten:
  SPAM            spamscore hoog, geen bijlage, onbekende afzender  -> (optioneel) verplaatst
  TE CONTROLEREN  spam volgens het model, maar bijlage of bekende afzender -> blijft in de inbox, HR kijkt
  GEEN SPAM       blijft in de inbox
Het token geldt ongeveer een uur. Voor --verplaats heb je de toestemming Mail.ReadWrite nodig.
"""
import argparse
import os
import sys

import requests

from mail_spam_model import classify_veilig

GRAPH = "https://graph.microsoft.com/v1.0"
SPAM_MAP = "Spam (PoC)"
LABEL = {"spam": "SPAM", "te_controleren": "TE CONTROLEREN", "niet_spam": "GEEN SPAM"}


def graph(token, method, pad, **kw):
    headers = {"Authorization": f"Bearer {token}", "Prefer": 'outlook.body-content-type="text"'}
    r = requests.request(method, GRAPH + pad, headers=headers, timeout=30, **kw)
    if r.status_code == 401:
        sys.exit("Token ongeldig of verlopen (401). Haal een nieuw token op in Graph Explorer.")
    if r.status_code == 403:
        sys.exit("Geen toestemming (403). Geef in Graph Explorer toestemming voor Mail.Read / Mail.ReadWrite.")
    r.raise_for_status()
    return r.json() if r.content else {}


def haal_inbox(token, top):
    params = {"$top": top, "$orderby": "receivedDateTime desc",
              "$select": "id,subject,from,receivedDateTime,hasAttachments,body"}
    return graph(token, "GET", "/me/mailFolders/inbox/messages", params=params).get("value", [])


def naar_mail(msg):
    """Graph-bericht -> hetzelfde formaat als de synthetische mails (enkel het 'mail'-deel)."""
    adres = (msg.get("from") or {}).get("emailAddress", {})
    return {"from": f"{adres.get('name', '')} <{adres.get('address', '')}>",
            "subject": msg.get("subject") or "",
            "body": (msg.get("body") or {}).get("content", "") or "",
            "attachments": ["bijlage"] if msg.get("hasAttachments") else []}


def spam_map_id(token):
    mappen = graph(token, "GET", "/me/mailFolders", params={"$top": 100, "$select": "id,displayName"})["value"]
    for m in mappen:
        if m["displayName"] == SPAM_MAP:
            return m["id"]
    return graph(token, "POST", "/me/mailFolders", json={"displayName": SPAM_MAP})["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=20, help="aantal recentste mails in de inbox")
    ap.add_argument("--verplaats", action="store_true", help="verplaats spam naar 'Spam (PoC)'")
    ap.add_argument("--token", default=os.environ.get("GRAPH_TOKEN"))
    a = ap.parse_args()
    if not a.token:
        sys.exit("Geen token. Zet $env:GRAPH_TOKEN of geef --token mee.")

    berichten = haal_inbox(a.token, a.top)
    print(f"{len(berichten)} mails opgehaald. Model laden en classificeren...\n")
    tel = {"spam": 0, "te_controleren": 0, "niet_spam": 0}
    doel = spam_map_id(a.token) if a.verplaats else None
    verplaatst = 0

    print(f"{'label':16} {'ontvangen':17} {'afzender':32} onderwerp")
    for msg in berichten:
        mail = naar_mail(msg)
        uitkomst = classify_veilig(mail)
        tel[uitkomst] += 1
        van = (msg.get("from") or {}).get("emailAddress", {}).get("address", "")[:31]
        print(f"{LABEL[uitkomst]:16} {msg.get('receivedDateTime', '')[:16]:17} {van:32} {mail['subject'][:50]}")
        if a.verplaats and uitkomst == "spam":
            graph(a.token, "POST", f"/me/messages/{msg['id']}/move", json={"destinationId": doel})
            verplaatst += 1

    print(f"\nSPAM: {tel['spam']}   TE CONTROLEREN: {tel['te_controleren']}   GEEN SPAM: {tel['niet_spam']}")
    if a.verplaats:
        print(f"{verplaatst} mails verplaatst naar '{SPAM_MAP}'. Er is niets verwijderd.")
    else:
        print("Niets verplaatst (voeg --verplaats toe om spam naar de map te zetten).")


if __name__ == "__main__":
    main()