---
name: sito-web
description: Modifica, controllo qualità e pubblicazione del sito del torneo (index.html) o di qualsiasi pagina web dell'utente - aggiornare date, regolamento, premi, aggiungere sezioni o classifiche, verificare struttura e link, anteprima desktop e telefono, PDF stampabile, anteprima per WhatsApp e social, pubblicazione su GitHub Pages. Usala ogni volta che si tocca un file HTML o si parla del sito.
argument-hint: "[modifica da fare, es. 'aggiorna le date al 2026']"
---

# Sito web

## Strumenti (testati)

```bash
# controllo struttura, link, accessibilità, meta (esce con 1 se ci sono errori)
python3 .claude/skills/sito-web/scripts/controlla_sito.py index.html

# anteprima desktop + telefono (PNG) e, se serve, PDF A4
node .claude/skills/sito-web/scripts/anteprima.mjs index.html [--pdf] [--scala 2]
```

Le anteprime finiscono in `output/anteprime/`. Usa `--scala 1` per controllarle tu,
`--scala 2` per quelle da mostrare all'utente. Dopo ogni modifica a un `.html` un hook
controlla automaticamente la struttura e segnala gli errori da correggere.

## Procedura per ogni modifica

1. Leggi la sezione da cambiare e capisci il contesto (date, regole, contatti collegati).
2. Modifica in modo **coerente in tutta la pagina**: se cambia una data, cambia anche
   intestazioni, footer, `<title>`, eventuali meta. Controlla giorno della settimana ↔ data
   (`python3 -c "import datetime; print(datetime.date(2026,8,2).strftime('%A'))"`).
3. `controlla_sito.py` → zero errori.
4. `anteprima.mjs` → guarda **entrambe** le immagini: niente testo che sborda, menu
   leggibile sul telefono, contrasto sufficiente.
5. Testi nuovi o modificati → agente `revisore-italiano`.
6. Commit con messaggio chiaro in italiano.

## Stile del sito del torneo

- File unico autonomo (CSS interno), mobile-first, font Poppins.
- Colori: `--primary #f28b20`, `--primary-light #f9b262`, sfondi `#fffaf3`/`#fff4e7`.
- Struttura: menu fisso in alto con ancore → sezioni `<section id="...">` con `<h2>`.
- Numeri di telefono: testo con spazi non divisibili, link `tel:` solo cifre.
- Per anteprime ricche su WhatsApp/social: meta `og:title`, `og:description`, `og:image`
  (immagine 1200×630, URL assoluto) — utile quando il sito è online.

## Pubblicazione

Il sito si può pubblicare gratis con **GitHub Pages** (il repository è già pubblico).
È un'azione visibile a tutti: **chiedi conferma** prima. Poi l'utente la attiva da
GitHub → Settings → Pages → Source: branch `main`, cartella `/ (root)`; l'indirizzo sarà
`https://<utente>.github.io/memorialdaniele25/`. In alternativa può pubblicarlo come
artifact di Claude (privato finché non lo condivide).

## Idee di miglioramento da proporre (non applicarle senza richiesta)

- Sezione "Classifiche" aggiornata ogni sera dai file generati da `torneo-burraco`.
- Pulsante WhatsApp per iscriversi (`https://wa.me/39<numero>?text=...`).
- Aggiungi all'agenda (file `.ics` con le serate), mappa della sede, galleria foto
  (solo con consenso delle persone ritratte).
