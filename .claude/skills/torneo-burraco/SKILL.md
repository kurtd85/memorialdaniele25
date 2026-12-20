---
name: torneo-burraco
description: Gestione completa del torneo di Burraco a coppie "Memorial Daniele Maccelli" - iscrizioni, sorteggio tavoli Mitchell e Danese, segnapunti e tabelloni da stampare, inserimento risultati, classifiche di serata e generale, rendiconto della raccolta fondi benefica. Usala per qualsiasi richiesta su coppie, tavoli, turni, punteggi, classifiche, premiazioni, regolamento o conti del torneo, anche se l'utente non nomina la skill.
argument-hint: "[cosa fare, es. 'sorteggio serata 2' o 'classifica generale']"
---

# Torneo di Burraco

Motore: `scripts/torneo.py` (solo libreria standard, testato). Lancialo dalla radice del repo:

```bash
python3 .claude/skills/torneo-burraco/scripts/torneo.py <comando> [opzioni]
```

Dati in `dati-torneo/` (**esclusa da git**: contiene nomi e telefoni e il repo è pubblico).
Stampe in `output/torneo/`.

## Formato del torneo (dal regolamento in `index.html`)

- Torneo a coppie, più serate; ogni serata **4 turni**: 3 **Mitchell** + 1 **Danese**,
  ogni turno 3 smazzate in 40 minuti.
- **Mitchell**: coppia fissa resta al tavolo, coppia mobile passa al tavolo successivo
  (dall'ultimo si torna al primo). Il motore garantisce che con almeno 3 tavoli
  nessuno incontri due volte la stessa coppia.
- **Danese**: per regolamento è un **sorteggio casuale** (si può riaffrontare chi si è già
  incontrato). In alternativa `"danese": "classifica"` in `config.json` (1ª contro 2ª, ecc.).
- Coppie dispari: una coppia **riposa** a turno (mai la stessa due volte nella serata).
- Coppia che non si presenta al tavolo: **15–0 a tavolino** (`esito` = `forfait-A`/`forfait-B`).
- Coppia assente a una serata: non partecipa al sorteggio e prende 0 in quella serata.
- Classifica generale = somma delle classifiche di serata. A parità: differenza punti.

## Flusso di lavoro

| Momento | Comando |
|---|---|
| Creazione | `nuovo --nome "3° Memorial Daniele Maccelli" --date 2026-08-02,2026-08-07 --luogo "..." --beneficiario "..."` |
| Iscrizioni | `iscrivi "Mario Rossi" "Luca Bianchi" --telefono 333...` · `coppie` |
| Prima della serata | `sorteggio --serata 1 [--assenti 4,9]` poi `stampa --serata 1` |
| Durante | inserisci i totali in `dati-torneo/serata-1/risultati.csv` (`punti_A`, `punti_B`) |
| Danese a classifica | `danese --serata 1` (solo se configurato; richiede i risultati Mitchell) |
| Fine serata | `classifica --serata 1` · `stampa --serata 1` |
| Fine torneo | `classifica --generale` · `stampa` · `rendiconto` |
| In ogni momento | `stato` |

Per provare senza toccare dati veri: `--dir /tmp/demo demo`.

## Regole per Claude

1. **Scala punti-vittoria (VP)**: in `config.json` c'è una scala d'**esempio**
   (`tabella_confermata: false`) e tutte le classifiche escono marcate "PROVVISORIA".
   Prima della prima classifica ufficiale chiedi all'utente la scala in uso, aggiornala
   e metti `tabella_confermata: true`. In alternativa `"modalita": "punti"` (somma dei punti).
2. **Risultati dettati in chat** ("tavolo 3: 1250 a 890"): scrivili nel CSV, poi rileggi
   all'utente la riga salvata. I punteggi di Burraco sono multipli di 5: il motore segnala
   quelli anomali, chiedi conferma.
3. **Sorteggi**: il seme viene stampato; annotalo nel riepilogo (rende il sorteggio
   verificabile e riproducibile). Non rifare un sorteggio già comunicato senza conferma
   (`--sovrascrivi` cancella i risultati inseriti).
4. **Date**: controlla sempre che giorno della settimana e data coincidano (il comando
   `nuovo` stampa il giorno per esteso) e che coincidano con il sito.
5. **Persistenza**: l'ambiente cloud è temporaneo e `dati-torneo/` non va su git.
   A fine sessione consegna all'utente i CSV aggiornati e le stampe (file o documento),
   o proponi di rendere privato il repository per poterli salvare lì.
6. **Dispute sul regolamento**: usa l'agente `arbitro-burraco`.
7. **Rendiconto**: `movimenti.csv` (`data;voce;categoria;entrata;uscita;note`).
   Il documento generato va sempre fatto verificare al commercialista: dillo.

## Prima del torneo: checklist da proporre

- [ ] Date e orari confermati e coerenti (sito, locandina, messaggi)
- [ ] Scala VP confermata · regola del riposo decisa (default 7,5 VP)
- [ ] Iscrizioni chiuse → gruppo WhatsApp (skill `comunicazione`)
- [ ] Stampe: tabellone (da appendere), segnapunti (1 per tavolo per turno), classifiche
- [ ] Mazzi (2 mazzi da 54 = 108 carte per tavolo), penne, cartelli numero tavolo
- [ ] Premi serata (buoni consumazione) e finale (coppe + sponsor)
