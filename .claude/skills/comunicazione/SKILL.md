---
name: comunicazione
description: Testi pronti all'uso in italiano per persone reali - messaggi WhatsApp (singoli e di gruppo), post Facebook e Instagram, email (come bozze Gmail), messaggi Slack, comunicati stampa per giornali locali, testi e prompt per locandine, inviti, promemoria, ringraziamenti a sponsor e partecipanti, annunci di classifiche e premiazioni. Usala quando l'utente deve scrivere a qualcuno o pubblicare qualcosa, anche se non nomina la skill.
argument-hint: "[cosa comunicare, a chi, su quale canale]"
---

# Comunicazione

## Principi

- **Una bozza, mai un invio automatico.** Email → `create_draft` di Gmail; Slack → bozza
  (`slack_send_message_draft`). L'invio avviene solo dopo un "sì, invia" esplicito.
- **Canale giusto, lunghezza giusta**: WhatsApp 3–6 righe; post social 60–150 parole;
  email con oggetto chiaro e una richiesta precisa; comunicato stampa con la notizia
  nel primo paragrafo (chi, cosa, quando, dove, perché).
- **Dati sempre verificati**: date con giorno della settimana, orari, indirizzo, quota,
  contatto. Prendili da `index.html` o da `dati-torneo/config.json`, non dalla memoria.
- **Tono**: caldo e comunitario per il torneo (è un memorial benefico: rispetto, gratitudine,
  niente toni da marketing aggressivo); professionale e sintetico per il lavoro.
- **Emoji**: con misura su WhatsApp e social (1–3), mai nelle email formali.
- Revisione finale con l'agente `revisore-italiano` per i testi che vanno in pubblico.

## Privacy (GDPR)

- Gruppi WhatsApp: aggiungi solo chi ha dato il numero per quello scopo; ricorda che nei
  gruppi tutti vedono i numeri di tutti → per comunicazioni a molte persone valuta una
  lista broadcast o una community con numeri nascosti.
- Foto dei partecipanti sui social: solo con consenso; mai minori senza consenso dei genitori.
- Email a più destinatari esterni: indirizzi in **Ccn**.

## Formati pronti

Usa i modelli in `references/modelli.md`: annuncio iscrizioni, promemoria serata,
classifica di serata, ringraziamento sponsor, comunicato stampa, post di chiusura con
somma raccolta, brief per la locandina.

## Locandina

1. Raccogli i dati obbligatori (titolo, date, luogo, quota, contatto, finalità benefica).
2. Proponi 2–3 direzioni visive coerenti con il sito (arancione `#f28b20`, carte, calore).
3. Per lo sfondo generato con AI usa la skill `video-ai` (prompt in inglese, **niente testo
   nell'immagine**: i testi si aggiungono dopo, così restano leggibili e correggibili).
4. Impagina i testi in HTML/SVG e controlla con `anteprima.mjs --pdf` (formato A4/A3)
   oppure 1080×1350 per Instagram e 1080×1920 per le storie.
