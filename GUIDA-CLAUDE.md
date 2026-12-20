# Il tuo Claude su misura — guida rapida

Questo repository contiene una configurazione che rende Claude Code uno specialista
del tuo lavoro. Si attiva da sola in ogni sessione aperta su questo repository.

## In 30 secondi

- **Parla normalmente.** Claude capisce da solo quale competenza usare.
- Vuoi essere esplicito? Scrivi `/` e il nome: `/torneo-burraco`, `/video-ai`,
  `/comunicazione`, `/sito-web`, `/guida-acquisto`, `/valuta-tool-ai`.
- Risponde sempre in **italiano**, in modo sintetico e leggibile dal telefono.
- Prima di **inviare** qualcosa, **spendere crediti** o **pubblicare online**, ti chiede conferma.

## Le competenze (skill)

| | Competenza | Prova a dire |
|---|---|---|
| 🃏 | **Torneo di Burraco** | "Crea il torneo 2026 con le serate del 2, 7, 9, 12 e 15 agosto" · "Iscrivi Mario Rossi e Luca Bianchi" · "Sorteggia la serata 1, assenti la 4 e la 9" · "Tavolo 3: 1250 a 890" · "Classifica generale" · "Prepara il rendiconto" |
| 🎬 | **Video e immagini AI** | "Scena di folla 8 secondi per la TV: stima i crediti" · "Fammi il provino di questo video" · "Conformalo in 4K 25 fps ProRes" · "Il loudness va bene per la TV?" · "Cosa serve legalmente per un face swap?" |
| ✉️ | **Comunicazione** | "Messaggio WhatsApp per aprire le iscrizioni" · "Bozza email di ringraziamento allo sponsor" · "Comunicato stampa per il giornale locale" · "Brief per la locandina" |
| 🌐 | **Sito** | "Aggiorna il sito alle date 2026" · "Fammi vedere come appare sul telefono" · "Aggiungi la classifica al sito" |
| 🛒 | **Guide all'acquisto** | "Che microfono compro per le interviste sotto i 200 €?" · "Questa offerta è davvero buona?" |
| 🤖 | **Valutazione strumenti AI** | "Questo repository GitHub vale la pena?" · "Conviene l'abbonamento a …?" |

## Gli specialisti (agenti)

Claude li chiama quando servono, oppure puoi chiederli tu: "fai rileggere al revisore".

- **revisore-italiano** — corregge refusi, accenti, date sbagliate, tono.
- **verificatore** — controlla prezzi, norme, specifiche con fonti e data.
- **arbitro-burraco** — risolve le contestazioni citando il regolamento.
- **qa-visivo** — guarda pagine e stampe come le vedrai tu e trova i difetti.

## Le tue protezioni (automatiche)

- Email e messaggi Slack: prima sempre una **bozza**; l'invio richiede il tuo sì.
- Higgsfield: **stima dei crediti** prima di ogni generazione; la generazione richiede il tuo sì.
  Il token di accesso di Higgsfield non può essere letto da Claude.
- Ogni modifica a un file HTML viene **controllata automaticamente** (tag rotti, link interni).
- Nomi e telefoni dei partecipanti restano in `dati-torneo/`, **mai** su GitHub.

## Due cose importanti da sapere

1. **Il repository è pubblico.** Per questo la configurazione non contiene dati personali.
   Se vuoi salvare su GitHub anche i dati del torneo, rendi il repository privato
   (GitHub → Settings → General → Change visibility). Nota: GitHub Pages gratuito per
   pubblicare il sito richiede il repository pubblico.
2. **Le sessioni cloud sono temporanee.** A fine lavoro Claude ti consegna stampe e file
   aggiornati: conservali (o rendi privato il repository per tenerli lì).

## Dove sta tutto

```
CLAUDE.md                  il "cervello": regole, stile, priorità
.claude/settings.json      lingua, permessi, protezioni, controllo automatico HTML
.claude/skills/            le competenze (istruzioni + script testati)
.claude/agents/            gli specialisti
.claude/hooks/             i controlli automatici
dati-torneo/               dati del torneo (creata al primo utilizzo, esclusa da git)
output/                    stampe, anteprime, video lavorati (esclusa da git)
```

## Per migliorarlo

Chiedi semplicemente: "aggiungi una competenza per …", "d'ora in poi fai sempre …",
"togli la conferma per …". Claude aggiornerà questa configurazione.
