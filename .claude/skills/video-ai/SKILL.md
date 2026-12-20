---
name: video-ai
description: Produzione di video e immagini con intelligenza artificiale generativa, in particolare con Higgsfield (connettore e CLI hf) - brief, shot list, scrittura dei prompt, scelta del modello, stima e controllo dei crediti, face swap, lip-sync, scene di folla, coerenza dei personaggi, revisione tecnica e consegna con ffmpeg (provini, conform HD/4K/verticale, ProRes, loudness EBU R128), aspetti legali (consenso, diritto all'immagine, AI Act). Usala per qualsiasi richiesta su generazione o lavorazione di video, immagini, voci o audio, anche se Higgsfield non viene nominato.
argument-hint: "[obiettivo, es. 'scena di folla 10 secondi 4K' o 'prepara il clip per il lip-sync']"
---

# Video e immagini con AI

Obiettivo: risultati da professionista spendendo il minimo indispensabile di crediti.

## Strumenti

| Strumento | Cosa fa | Note |
|---|---|---|
| Connettore **Higgsfield** in chat | `models_list`, `models_get`, `balance`, `show_generations` | sola lettura; per generare dalla chat serve il connettore completo: https://higgsfield.ai/mcp?tab=claude |
| CLI **`hf`** (alias `higgsfield`) | genera, stima costi, carica file, attende i job | installata dallo script di avvio dell'ambiente; serve `hf auth login` (accesso dal browser) e `hf workspace set <id>` |
| **`scripts/media.py`** | ffmpeg semplificato: info, provino, fotogrammi, taglio, conform, proxy, audio, loudness, confronto, GIF, unione | testato; `python3 .claude/skills/video-ai/scripts/media.py --help` |

I modelli cambiano ogni mese: **non dare mai per scontato** nomi, parametri o prezzi.
Leggili sempre dal vivo (`hf model list --video`, `hf model get <job_type>`, `models_get`).

## Guardia crediti (obbligatoria)

1. **Saldo**: `balance` (connettore) o `hf account status`.
2. **Parametri** del modello: `hf model get <job_type>` / `models_get`.
3. **Stima**: `hf generate cost <job_type> --prompt "..." [--image file]` senza creare nulla.
4. **Prova economica prima**: risoluzione minima, durata minima, una sola variante.
   Proponi anteprime gratuite quando esistono (fotogrammi chiave, immagine prima del video).
5. **Chiedi conferma** mostrando: modello, parametri, crediti stimati, saldo residuo.
   Le generazioni `hf generate create` richiedono sempre l'approvazione (impostazioni del progetto).
6. **Registra** ogni generazione in `output/media/registro-generazioni.md`:
   data, modello, parametri, prompt completo, crediti, id job, link al risultato, giudizio.
   Così ogni risultato è riproducibile e si impara cosa funziona.

## Flusso di lavoro

1. **Brief** (5 righe): cosa, per chi, dove va (TV, cinema, social), durata, formato, scadenza.
2. **Specifiche di consegna** (vedi tabella sotto) decise **prima** di generare.
3. **Shot list** e **prompt card** per ogni inquadratura → `references/prompting.md`.
4. **Riferimenti**: fotogramma di partenza/arrivo (`media.py fotogramma`), immagini di stile,
   personaggi coerenti (riferimenti o identità addestrata del servizio).
5. **Prove** → **revisione** con `media.py provino` (un video in un'immagine) e
   `media.py confronta prima.mp4 dopo.mp4` → correzione del prompt → generazione finale.
6. **Consegna**: `media.py conforma --formato hd|4k|verticale --fps 25 [--codec prores]`,
   poi `media.py loudness` (ed eventualmente `normalizza`). Controllo finale con `media.py info`.

## Specifiche di consegna di riferimento

| Destinazione | Formato | Fps | Audio |
|---|---|---|---|
| TV italiana / broadcast | 1920×1080 (o 3840×2160), Rec.709, spesso ProRes 422 HQ | 25 | EBU R128: -23 LUFS, picco ≤ -1 dBTP |
| Cinema / festival | 2K DCI 2048×1080 o 4K, ProRes/DCP | 24 o 25 | come da capitolato |
| Web / YouTube | 1920×1080 o 4K, H.264 | 25 (o come il girato) | ≈ -14 LUFS |
| Social verticale | 1080×1920, H.264 | 25/30 | ≈ -14 LUFS |

Il capitolato del committente vince sempre su questa tabella: chiedilo.
Ingrandire un video non crea dettaglio: per un vero 4K serve un upscaler AI, poi conform.

## Regole per Claude

- **Prompt in inglese** (i modelli rendono meglio), spiegazione all'utente in italiano.
- Prima di generare volti o voci di **persone reali**: verifica il consenso → `references/legale.md`.
  Mai contenuti che possano ingannare su fatti reali o danneggiare persone.
- I file video dell'utente non vanno su git (pesanti e personali): lavorali in `output/`.
- Dopo ogni consegna: riepilogo con file prodotti, specifiche verificate, crediti spesi.

## Riferimenti

- `references/prompting.md`: struttura dei prompt, movimenti di camera, folle, face swap,
  lip-sync, coerenza dei personaggi, shot list e prompt card.
- `references/legale.md`: consenso, diritto all'immagine, dati biometrici, AI Act,
  reato di diffusione illecita di contenuti alterati, licenze degli strumenti.
