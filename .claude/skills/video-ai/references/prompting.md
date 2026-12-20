# Prompt e tecnica per video e immagini AI

## Struttura del prompt

**Immagine**: soggetto → azione/posa → ambiente → inquadratura e composizione → ottica →
luce → atmosfera/colore → stile o riferimento → dettagli tecnici.

**Video**: tutto quanto sopra + **movimento di camera** + **cosa cambia nel tempo**
(inizio → fine) + ritmo. Una sola azione principale per clip: i modelli faticano con le sequenze.

Esempio (inglese per il modello):

```
Wide establishing shot, a crowd of about two hundred people in light summer clothes
gathered in the main square of a central Italian hill town for an evening festival,
string lights between stone buildings, warm golden hour light, long soft shadows.
Slow dolly-in from the edge of the square toward a small stage over 8 seconds.
People chat, some turn toward the stage, children run between groups.
Warm natural palette, 35mm lens, shallow depth of field on the foreground,
natural film grain, realistic, documentary look.
```

## Vocabolario utile (inglese → significato)

| Camera | Significato |
|---|---|
| static / locked-off | camera ferma (ideale per compositing) |
| dolly in / out | avvicinamento / allontanamento fisico |
| pan / tilt | rotazione orizzontale / verticale |
| tracking shot | segue il soggetto |
| crane / jib up | sale dall'alto |
| handheld | a mano, leggermente mossa (realismo) |
| rack focus | spostamento del fuoco tra due piani |

Inquadrature: extreme wide, wide, medium, medium close-up, close-up, extreme close-up,
over-the-shoulder, low angle, high angle, bird's-eye.
Luce: golden hour, overcast, hard noon sun, practical lights, low-key, rim light, candlelight.

## Scene di folla

- Più la folla è lontana, meno si vedono i difetti dei volti: privilegia campi larghi,
  profondità di campo ridotta, controluce, pioggia, nebbia.
- Volti a dimensione reale vicino alla camera = rischio artefatti: lì usa comparse vere
  o un personaggio "hero" curato a parte.
- Lavora **a strati**: sfondo (plate), piano intermedio, primo piano; camera ferma o
  movimento semplice per poter comporre.
- Controlla nel provino i **volti clonati** e i vestiti ripetuti; varia età, abiti, posture.
- Mantieni coerenti luce, meteo, ora del giorno e ottica con il girato reale.

## Face swap e lip-sync: qualità del materiale

- **Sorgente volto**: più angolazioni, luce uniforme, alta risoluzione, espressione neutra
  più qualche espressione, niente occhiali/capelli sugli occhi.
- **Clip di destinazione**: volto ben illuminato, abbastanza grande nell'inquadratura,
  poche occlusioni (mani, oggetti), rotazioni della testa moderate.
- **Audio per lip-sync**: voce pulita, senza musica né rumore, WAV 48 kHz
  (`media.py audio clip.mp4 --mono`); taglia esattamente la battuta.
- **Verifica**: `media.py fotogrammi --fps 5` sulle parti critiche, `confronta` prima/dopo,
  attenzione a denti, bordi del viso, sincronia delle consonanti (p, b, m).
- Abbina grana, nitidezza e colore al girato: un volto "troppo pulito" si nota.

## Coerenza dei personaggi

- Usa sempre le stesse immagini di riferimento (o l'identità addestrata del servizio).
- Descrivi il personaggio con una formula fissa riutilizzata parola per parola
  ("a woman in her 60s, short grey hair, dark wool coat, pearl earrings").
- Per continuità tra clip: ultimo fotogramma della clip A = primo della clip B
  (`media.py fotogramma clipA.mp4 --t <fine>`).

## Shot list (modello)

| # | Scena | Inquadratura | Camera | Durata | Riferimenti | Modello | Stato |
|---|---|---|---|---|---|---|---|
| 1 | Esterno chiesa | campo lungo | dolly in lento | 8 s | plate_01.png | (da `hf model list`) | prova |

## Prompt card (una per inquadratura)

```
Inquadratura n.:      Scopo narrativo:
Prompt (EN):
Riferimenti: start image / end image / stile / personaggio
Modello e parametri:  risoluzione · durata · aspect ratio · seed
Crediti stimati:      Crediti spesi:
Esito e correzioni:
```

## Errori tipici e rimedi

| Problema | Rimedio |
|---|---|
| Mani o dita deformi | inquadratura più larga, mani occupate (tasche, oggetti), meno movimento |
| Testo illeggibile | aggiungilo in montaggio, non generarlo |
| Movimento "gommoso" | durata più corta, un solo movimento di camera, start image solida |
| Luce incoerente tra clip | stessa frase di luce in tutti i prompt + stessa start image |
| Volti che cambiano | riferimenti fissi, inquadrature più brevi, niente giri completi della testa |
