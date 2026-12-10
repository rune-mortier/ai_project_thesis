"""Webinterface voor de spamfilter-PoC (Streamlit, lokaal). Optioneel: de terminalversie mail_poc.py blijft werken.

Starten (in de .venv):
  pip install streamlit
  streamlit run mail_app.py

Alles draait lokaal: het model, de classificatie en de pagina (localhost). Er gaat niets naar een externe dienst.
Tab 1 leest je mailbox via Microsoft Graph (token uit Graph Explorer), tab 2 laat je zelf een testmail intypen.
"""
import pandas as pd
import streamlit as st

from mail_poc import LABEL, SPAM_MAP, graph, haal_inbox, naar_mail, spam_map_id
from mail_spam_model import classify_veilig

KLEUR = {"SPAM": "#f8c9c9", "TE CONTROLEREN": "#fde3b3", "GEEN SPAM": "#cdeccd"}

st.set_page_config(page_title="Mailfilter PoC", page_icon="📧", layout="wide")
st.title("📧 Mailfilter PoC: spam of geen spam")
st.caption("Het model draait lokaal op deze computer. Er wordt niets verwijderd; spam kan hooguit verplaatst worden.")


def kleur_rij(rij):
    return [f"background-color: {KLEUR.get(rij['Label'], 'white')}; color: black"] * len(rij)


def toon_telling(tel):
    c1, c2, c3 = st.columns(3)
    c1.metric("🔴 Spam", tel["spam"])
    c2.metric("🟠 Te controleren", tel["te_controleren"])
    c3.metric("🟢 Geen spam", tel["niet_spam"])


tab_mail, tab_test = st.tabs(["Mailbox (Graph)", "Testmail typen"])

# --- Tab 1: mailbox ---------------------------------------------------------------------------------------------
with tab_mail:
    token = st.text_input("Access token uit Graph Explorer (tabblad 'Access token')", type="password")
    top = st.slider("Aantal recentste mails", 5, 50, 20)
    if st.button("Haal mails op en classificeer", type="primary"):
        schoon = "".join(token.split()).strip("\"'")
        if len(schoon) < 100:
            st.error("Het token lijkt leeg of onvolledig. Kopieer de volledige tekst.")
        else:
            try:
                with st.spinner("Mails ophalen en classificeren (de eerste keer laadt het model even)..."):
                    rijen = []
                    for msg in haal_inbox(schoon, top):
                        mail = naar_mail(msg)
                        uitkomst = classify_veilig(mail)
                        rijen.append({"id": msg["id"], "uitkomst": uitkomst, "Label": LABEL[uitkomst],
                                      "Ontvangen": msg.get("receivedDateTime", "")[:16].replace("T", " "),
                                      "Afzender": (msg.get("from") or {}).get("emailAddress", {}).get("address", ""),
                                      "Onderwerp": mail["subject"],
                                      "Bijlage": "ja" if mail["attachments"] else ""})
                st.session_state["rijen"] = rijen
                st.session_state["token"] = schoon
                st.session_state.pop("verplaatst", None)
            except SystemExit as e:           # 401 / 403 uit mail_poc.graph()
                st.error(str(e))
            except Exception as e:
                st.error(f"Er ging iets mis: {e}")

    rijen = st.session_state.get("rijen")
    if rijen:
        tel = {"spam": 0, "te_controleren": 0, "niet_spam": 0}
        for r in rijen:
            tel[r["uitkomst"]] += 1
        toon_telling(tel)
        df = pd.DataFrame(rijen)[["Label", "Ontvangen", "Afzender", "Onderwerp", "Bijlage"]]
        st.dataframe(df.style.apply(kleur_rij, axis=1), use_container_width=True, hide_index=True)

        st.divider()
        st.write(f"**Spam verplaatsen** naar de map '{SPAM_MAP}' (nooit verwijderen). Vraagt de toestemming Mail.ReadWrite.")
        akkoord = st.checkbox("Ik wil de mails met label SPAM verplaatsen")
        if st.button("Verplaats spam", disabled=not akkoord):
            try:
                doel = spam_map_id(st.session_state["token"])
                n = 0
                for r in rijen:
                    if r["uitkomst"] == "spam":
                        graph(st.session_state["token"], "POST", f"/me/messages/{r['id']}/move",
                              json={"destinationId": doel})
                        n += 1
                st.success(f"{n} mails verplaatst naar '{SPAM_MAP}'. Er is niets verwijderd.")
            except SystemExit as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Er ging iets mis: {e}")

# --- Tab 2: zelf een mail typen ----------------------------------------------------------------------------------
with tab_test:
    st.write("Typ een mail en zie meteen wat de filter doet. Handig voor een demo zonder mailbox.")
    afz = st.text_input("Afzender", "Jan Peeters <jan.peeters@gmail.com>")
    ond = st.text_input("Onderwerp", "Sollicitatie technieker onderhoud")
    tekst = st.text_area("Tekst", "Beste, hierbij mijn sollicitatie voor de functie technieker. Mijn cv zit in bijlage.", height=150)
    bijlage = st.checkbox("Heeft een bijlage", value=True)
    if st.button("Classificeer deze mail"):
        mail = {"from": afz, "subject": ond, "body": tekst, "attachments": ["bijlage"] if bijlage else []}
        with st.spinner("Classificeren..."):
            uitkomst = classify_veilig(mail)
        label = LABEL[uitkomst]
        uitleg = {"spam": "Het model ziet spam, er is geen bijlage en de afzender is onbekend.",
                  "te_controleren": "Het model ziet spam, maar er is een bijlage of een bekende afzender. HR kijkt zelf.",
                  "niet_spam": "Het model ziet geen spam. De mail blijft in de inbox."}[uitkomst]
        st.markdown(f"<div style='padding:14px;border-radius:8px;background:{KLEUR[label]};color:black'>"
                    f"<b>{label}</b><br>{uitleg}</div>", unsafe_allow_html=True)