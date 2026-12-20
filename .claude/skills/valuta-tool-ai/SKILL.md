---
name: valuta-tool-ai
description: Valutazione imparziale di strumenti, app, modelli, servizi e repository GitHub di intelligenza artificiale prima di adottarli - "vale la pena?", "è sicuro?", "conviene pagarlo?", "lo installo?", confronto tra alternative, rischi per privacy e sicurezza, costi reali, difficoltà di installazione. Produce un verdetto chiaro (Sì / No / Aspetta / Solo se...). Usala per qualsiasi domanda su un tool AI o un progetto open source da provare.
argument-hint: "[nome del tool, link o repository]"
---

# Valutazione di strumenti AI

## Raccolta fatti (verificati, con data)

- **Cosa fa davvero** (non cosa promette il marketing): demo, documentazione, limiti dichiarati.
- **Maturità**: per un repository GitHub usa `gh api repos/<owner>/<repo>` (stelle, ultimo
  commit, release, issue aperte, licenza, numero di contributori). Progetto fermo da mesi
  o con un solo autore = rischio.
- **Sicurezza**: cosa chiede di installare e con quali permessi; script da eseguire con
  privilegi di amministratore; estensioni del browser; accesso a email, file, microfono.
  Codice di sconosciuti → **non eseguirlo sul computer dell'utente** senza averlo letto;
  se va provato, prima in un ambiente isolato (questo container cloud va bene).
- **Privacy**: dove vanno i dati (locale o cloud, quale paese), se vengono usati per
  l'addestramento, se c'è un'opzione di cancellazione, conformità GDPR.
- **Costi reali**: abbonamento, crediti a consumo, costo per risultato utile
  (non per tentativo), costi nascosti (API esterne, GPU, hardware).
- **Requisiti**: sistema operativo, GPU/RAM, competenze tecniche necessarie.
- **Licenza**: uso commerciale consentito? Proprietà dei risultati?
- **Alternative**: 2–3, incluse quelle che l'utente ha già (Claude, connettori attivi,
  Higgsfield) — spesso il nuovo strumento non aggiunge nulla.

## Formato del verdetto

```
Verdetto: SÌ / NO / ASPETTA / SOLO SE … — in una riga, con il motivo principale.

Per te serve a:      …
Punti forti:         …
Rischi / limiti:     …
Costo stimato:       …
Difficoltà:          bassa / media / alta (cosa serve)
Alternative:         …
Se decidi di provarlo: i 3 passi sicuri per farlo.
```

Sii netto: se è immaturo o rischioso, dillo chiaramente. Se è ottimo, anche.
Indica sempre la data della verifica: in questo settore tutto cambia in poche settimane.
