#!/usr/bin/env python3
"""Gestione completa di un torneo di Burraco a coppie (Mitchell + Danese).

Solo libreria standard. Tutti i dati stanno in una cartella (default: dati-torneo/,
esclusa da git perché contiene nomi e telefoni). Le stampe vanno in output/torneo/.

Comandi principali (aggiungi --help a ognuno per i dettagli):
    nuovo        crea il torneo (config.json, coppie.csv, movimenti.csv)
    iscrivi      aggiunge una coppia
    coppie       elenca le coppie e segnala doppioni
    sorteggio    sorteggia i tavoli di una serata (Mitchell + Danese)
    danese       genera il turno Danese "a classifica" dopo i turni Mitchell
    classifica   classifica di serata o generale
    stampa       tabellone, segnapunti, classifiche in HTML pronto da stampare (A4)
    stato        riepilogo: iscritti, serate, risultati mancanti
    rendiconto   rendiconto della raccolta fondi da movimenti.csv
    demo         crea un torneo d'esempio completo per provare tutto
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import random
import sys
from pathlib import Path

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
RIPOSO = 0  # id fittizio della "coppia" di riposo
CAMPI_COPPIE = ["id", "giocatore1", "giocatore2", "telefono", "note"]
CAMPI_RISULTATI = ["turno", "tipo", "tavolo", "id_A", "coppia_A", "id_B", "coppia_B",
                   "punti_A", "punti_B", "esito"]
CAMPI_MOVIMENTI = ["data", "voce", "categoria", "entrata", "uscita", "note"]

CONFIG_BASE = {
    "nome": "Torneo di Burraco",
    "luogo": "",
    "contatto": "",
    "beneficiario": "",
    "serate": [],
    "turni_mitchell": 3,
    "turni_danese": 1,
    "smazzate_per_turno": 3,
    "minuti_per_turno": 40,
    "danese": "casuale",
    "punteggio": {
        "modalita": "vp",
        "tabella_confermata": False,
        "nota": ("ESEMPIO di scala punti-vittoria (VP) per turno: sostituirla con quella "
                 "ufficiale del torneo e poi mettere tabella_confermata a true. Ogni riga: "
                 "[differenza massima, VP a chi vince, VP a chi perde]; null = oltre."),
        "tabella_vp": [[100, 7.5, 7.5], [250, 9, 6], [450, 10, 5], [700, 11, 4],
                        [1000, 12, 3], [1350, 13, 2], [1750, 14, 1], [None, 15, 0]],
        "forfait": [15, 0],
        "riposo": 7.5,
    },
}


# ---------------------------------------------------------------- utilità

def errore(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr)
    sys.exit(1)


def data_estesa(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}"


def leggi_csv(percorso: Path) -> list[dict]:
    if not percorso.exists():
        return []
    testo = percorso.read_text(encoding="utf-8-sig")
    prima = testo.splitlines()[0] if testo.strip() else ""
    sep = ";" if prima.count(";") >= prima.count(",") else ","
    righe = list(csv.DictReader(testo.splitlines(), delimiter=sep))
    return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in righe]


def scrivi_csv(percorso: Path, campi: list[str], righe: list[dict]) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with percorso.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campi, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(righe)


def numero(valore: str) -> float | None:
    s = (valore or "").replace("€", "").replace(" ", "").strip()
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def fmt(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else f"{n:.1f}".replace(".", ",")


def euro(n: float) -> str:
    s = f"{n:,.2f}"
    return "€ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- dati

class Torneo:
    def __init__(self, cartella: Path):
        self.dir = cartella
        self.file_config = cartella / "config.json"
        if not self.file_config.exists():
            errore(f"Nessun torneo in '{cartella}'. Crealo con: torneo.py nuovo --nome \"...\" --date AAAA-MM-GG,...")
        self.config = json.loads(self.file_config.read_text(encoding="utf-8"))
        self.coppie = {int(r["id"]): r for r in leggi_csv(cartella / "coppie.csv") if r.get("id")}

    def nome_coppia(self, cid: int) -> str:
        if cid == RIPOSO:
            return "RIPOSO"
        c = self.coppie.get(cid)
        if not c:
            return f"#{cid} (sconosciuta)"
        return f"{c['giocatore1']} & {c['giocatore2']}"

    def dir_serata(self, n: int) -> Path:
        return self.dir / f"serata-{n}"

    def serata_info(self, n: int) -> dict:
        for s in self.config.get("serate", []):
            if int(s["n"]) == n:
                return s
        return {"n": n, "data": "", "ora": ""}

    def turni(self, n: int) -> dict:
        f = self.dir_serata(n) / "turni.json"
        if not f.exists():
            errore(f"Serata {n}: nessun sorteggio. Esegui prima: torneo.py sorteggio --serata {n}")
        return json.loads(f.read_text(encoding="utf-8"))

    def risultati(self, n: int) -> list[dict]:
        return leggi_csv(self.dir_serata(n) / "risultati.csv")


# ---------------------------------------------------------------- punteggio

def vp_da_differenza(cfg: dict, diff: float) -> tuple[float, float]:
    """Restituisce (VP vincitore, VP perdente) per una differenza assoluta."""
    for massimo, vinc, perd in cfg["tabella_vp"]:
        if massimo is None or diff <= massimo:
            return float(vinc), float(perd)
    ultimo = cfg["tabella_vp"][-1]
    return float(ultimo[1]), float(ultimo[2])


def calcola_incontro(cfg: dict, r: dict) -> tuple[dict, list[str]]:
    """Calcola punteggi di una riga risultati. Ritorna ({id: (VP, fatti, subiti)}, avvisi)."""
    avvisi = []
    a, b = int(r["id_A"]), int(r["id_B"])
    esito = (r.get("esito") or "").lower()
    modalita = cfg.get("modalita", "vp")
    dove = f"turno {r['turno']} tavolo {r['tavolo']}"
    if b == RIPOSO or a == RIPOSO or esito == "riposo":
        reale = a if b == RIPOSO else b
        valore = float(cfg.get("riposo", 0)) if modalita == "vp" else 0.0
        return {reale: (valore, 0.0, 0.0)}, avvisi
    if esito in ("forfait-a", "forfait-b"):
        assente, presente = (a, b) if esito == "forfait-a" else (b, a)
        fv, fp = cfg.get("forfait", [0, 0])
        if modalita == "vp":
            return {presente: (float(fv), 0.0, 0.0), assente: (float(fp), 0.0, 0.0)}, avvisi
        return {presente: (0.0, 0.0, 0.0), assente: (0.0, 0.0, 0.0)}, avvisi
    pa, pb = numero(r.get("punti_A", "")), numero(r.get("punti_B", ""))
    if pa is None or pb is None:
        return {}, [f"mancano i punti: {dove}"]
    for p in (pa, pb):
        if p % 5:
            avvisi.append(f"{dove}: {fmt(p)} non è multiplo di 5, controllare")
    if modalita == "punti":
        return {a: (pa, pa, pb), b: (pb, pb, pa)}, avvisi
    vinc, perd = vp_da_differenza(cfg, abs(pa - pb))
    if pa >= pb:
        return {a: (vinc, pa, pb), b: (perd, pb, pa)}, avvisi
    return {a: (perd, pa, pb), b: (vinc, pb, pa)}, avvisi


def classifica_serata(t: Torneo, n: int, solo_turni: set[int] | None = None) -> tuple[list[dict], list[str]]:
    cfg = t.config["punteggio"]
    dati = t.turni(n)
    presenti = [c for c in dati["presenti"]]
    tab = {c: {"id": c, "vp": 0.0, "fatti": 0.0, "subiti": 0.0, "incontri": 0} for c in presenti}
    avvisi: list[str] = []
    for r in t.risultati(n):
        if solo_turni and int(r["turno"]) not in solo_turni:
            continue
        punti, avv = calcola_incontro(cfg, r)
        avvisi += avv
        for cid, (vp, fatti, subiti) in punti.items():
            if cid not in tab:
                continue
            tab[cid]["vp"] += vp
            tab[cid]["fatti"] += fatti
            tab[cid]["subiti"] += subiti
            tab[cid]["incontri"] += 1
    righe = sorted(tab.values(), key=lambda x: (-x["vp"], -(x["fatti"] - x["subiti"]), -x["fatti"], x["id"]))
    assegna_posizioni(righe)
    return righe, avvisi


def assegna_posizioni(righe: list[dict]) -> None:
    prec, pos = None, 0
    for i, r in enumerate(righe, 1):
        chiave = (r["vp"], r["fatti"] - r["subiti"])
        if chiave != prec:
            pos = i
            prec = chiave
        r["pos"] = pos


def classifica_generale(t: Torneo) -> tuple[list[dict], list[int], list[str]]:
    serate_fatte = sorted(int(p.name.split("-")[1]) for p in t.dir.glob("serata-*") if (p / "turni.json").exists())
    tot = {cid: {"id": cid, "vp": 0.0, "fatti": 0.0, "subiti": 0.0, "per_serata": {}} for cid in t.coppie}
    avvisi = []
    for n in serate_fatte:
        righe, avv = classifica_serata(t, n)
        avvisi += [f"serata {n}: {a}" for a in avv]
        for r in righe:
            g = tot.setdefault(r["id"], {"id": r["id"], "vp": 0.0, "fatti": 0.0, "subiti": 0.0, "per_serata": {}})
            g["vp"] += r["vp"]
            g["fatti"] += r["fatti"]
            g["subiti"] += r["subiti"]
            g["per_serata"][n] = r["vp"]
    righe = sorted(tot.values(), key=lambda x: (-x["vp"], -(x["fatti"] - x["subiti"]), -x["fatti"], x["id"]))
    assegna_posizioni(righe)
    return righe, serate_fatte, avvisi


# ---------------------------------------------------------------- sorteggi

def mitchell(presenti: list[int], turni: int, rng: random.Random) -> tuple[list[dict], list[str]]:
    ordine = presenti[:]
    rng.shuffle(ordine)
    if len(ordine) % 2:
        ordine.append(RIPOSO)
    n_tav = len(ordine) // 2
    fisse, mobili = ordine[:n_tav], ordine[n_tav:]
    avvisi = []
    if n_tav < turni:
        avvisi.append(f"Solo {n_tav} tavoli per {turni} turni Mitchell: alcune coppie si incontreranno più volte.")
    risultato = []
    for k in range(turni):
        tavoli = [{"tavolo": t + 1, "A": fisse[t], "B": mobili[(t - k) % n_tav]} for t in range(n_tav)]
        risultato.append({"n": k + 1, "tipo": "Mitchell", "tavoli": tavoli})
    return risultato, avvisi


def danese_casuale(presenti: list[int], gia_riposato: set[int], rng: random.Random) -> list[dict]:
    ordine = presenti[:]
    rng.shuffle(ordine)
    if len(ordine) % 2:
        candidati = [c for c in ordine if c not in gia_riposato] or ordine
        chi = candidati[-1]
        ordine.remove(chi)
        ordine += [chi, RIPOSO]
    return [{"tavolo": i // 2 + 1, "A": ordine[i], "B": ordine[i + 1]} for i in range(0, len(ordine), 2)]


def danese_classifica(ordinati: list[int], gia_riposato: set[int]) -> list[dict]:
    ordine = ordinati[:]
    if len(ordine) % 2:
        candidati = [c for c in reversed(ordine) if c not in gia_riposato] or [ordine[-1]]
        chi = candidati[0]
        ordine.remove(chi)
        ordine += [chi, RIPOSO]
    return [{"tavolo": i // 2 + 1, "A": ordine[i], "B": ordine[i + 1]} for i in range(0, len(ordine), 2)]


def righe_risultati(t: Torneo, turno: dict) -> list[dict]:
    righe = []
    for tav in turno["tavoli"]:
        a, b = tav["A"], tav["B"]
        if a == RIPOSO:
            a, b = b, a
        righe.append({
            "turno": turno["n"], "tipo": turno["tipo"], "tavolo": tav["tavolo"],
            "id_A": a, "coppia_A": t.nome_coppia(a), "id_B": b, "coppia_B": t.nome_coppia(b),
            "punti_A": "", "punti_B": "", "esito": "riposo" if b == RIPOSO else "",
        })
    return righe


def chi_ha_riposato(turni: list[dict]) -> set[int]:
    s = set()
    for tr in turni:
        for tav in tr["tavoli"]:
            if tav["A"] == RIPOSO:
                s.add(tav["B"])
            if tav["B"] == RIPOSO:
                s.add(tav["A"])
    return s


# ---------------------------------------------------------------- HTML

CSS = """
@page { size: A4; margin: 12mm; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Poppins", Arial, sans-serif; color: #222; margin: 0 auto; max-width: 190mm; padding: 8mm 0; }
h1 { color: #f28b20; font-size: 20pt; margin: 0 0 2pt; }
h2 { color: #f28b20; font-size: 14pt; margin: 14pt 0 4pt; }
.sotto { color: #666; margin: 0 0 10pt; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 12pt; }
th, td { border: 1px solid #aaa; padding: 5pt 7pt; text-align: left; vertical-align: top; }
th { background: #f28b20; color: #fff; font-weight: 600; }
tr:nth-child(even) td { background: #fff4e7; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.grande td { font-size: 13pt; }
.blocco { break-inside: avoid; }
.scheda { border: 2px solid #f28b20; border-radius: 6pt; padding: 8pt 10pt; margin-bottom: 9pt; break-inside: avoid; }
.scheda table { table-layout: fixed; }
.scheda table th:first-child { width: 22%; }
.scheda table td { height: 22pt; }
.firme { display: flex; justify-content: space-between; margin-top: 6pt; font-size: 9pt; color: #555; }
.avviso { background: #fff3cd; border: 1px solid #e0b100; padding: 6pt 8pt; border-radius: 4pt; margin: 6pt 0; }
.nota { font-size: 9pt; color: #666; }
.podio td { font-weight: 600; }
footer { margin-top: 14pt; font-size: 8pt; color: #888; text-align: center; }
"""


def pagina(titolo: str, sotto: str, corpo: str) -> str:
    return (f"<!DOCTYPE html>\n<html lang=\"it\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{html.escape(titolo)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n"
            f"<h1>{html.escape(titolo)}</h1>\n<p class=\"sotto\">{html.escape(sotto)}</p>\n{corpo}\n"
            f"<footer>Generato il {dt.date.today().strftime('%d/%m/%Y')}</footer>\n</body>\n</html>\n")


def sottotitolo_serata(t: Torneo, n: int) -> str:
    s = t.serata_info(n)
    pezzi = [t.config.get("nome", ""), f"Serata {n}"]
    if s.get("data"):
        pezzi.append(data_estesa(s["data"]) + (f", ore {s['ora']}" if s.get("ora") else ""))
    if t.config.get("luogo"):
        pezzi.append(t.config["luogo"])
    return " · ".join(p for p in pezzi if p)


def html_tabellone(t: Torneo, n: int) -> str:
    dati = t.turni(n)
    corpo = []
    for tr in dati["turni"]:
        etichette = ("Coppia fissa", "Coppia mobile") if tr["tipo"] == "Mitchell" else ("Coppia", "Coppia")
        righe = "".join(
            f"<tr><td class=\"num\"><b>{tav['tavolo']}</b></td><td>{html.escape(t.nome_coppia(tav['A']))}</td>"
            f"<td>{html.escape(t.nome_coppia(tav['B']))}</td></tr>" for tav in tr["tavoli"])
        corpo.append(f"<div class=\"blocco\"><h2>Turno {tr['n']} · {tr['tipo']}</h2>"
                     f"<table class=\"grande\"><tr><th>Tavolo</th><th>{etichette[0]}</th><th>{etichette[1]}</th></tr>"
                     f"{righe}</table></div>")
    regola = ("<p class=\"nota\">Turni Mitchell: la coppia fissa resta al tavolo; la coppia mobile passa al tavolo "
              "con il numero successivo (dall'ultimo tavolo si torna al tavolo 1). Turno Danese: tavoli da sorteggio.</p>")
    return pagina("Tabellone tavoli", sottotitolo_serata(t, n), regola + "".join(corpo))


def html_segnapunti(t: Torneo, n: int) -> str:
    dati = t.turni(n)
    smazzate = int(t.config.get("smazzate_per_turno", 3))
    schede = []
    for tr in dati["turni"]:
        for tav in tr["tavoli"]:
            if RIPOSO in (tav["A"], tav["B"]):
                continue
            righe = "".join(f"<tr><td>Smazzata {i}</td><td></td><td></td></tr>" for i in range(1, smazzate + 1))
            schede.append(
                f"<div class=\"scheda\"><b>Serata {n} · Turno {tr['n']} ({tr['tipo']}) · Tavolo {tav['tavolo']}</b>"
                f"<table><tr><th></th><th>A: {html.escape(t.nome_coppia(tav['A']))}</th>"
                f"<th>B: {html.escape(t.nome_coppia(tav['B']))}</th></tr>{righe}"
                f"<tr><td><b>TOTALE</b></td><td></td><td></td></tr></table>"
                f"<div class=\"firme\"><span>Firma coppia A ____________________</span>"
                f"<span>Firma coppia B ____________________</span></div></div>")
    return pagina("Segnapunti", sottotitolo_serata(t, n) + " · consegnare all'organizzazione a fine turno", "".join(schede))


def tabella_classifica(t: Torneo, righe: list[dict], modalita: str, colonne_serate: list[int] | None = None) -> str:
    etichetta = "VP" if modalita == "vp" else "Punti"
    intest = "<tr><th>Pos.</th><th>Coppia</th>"
    if colonne_serate:
        intest += "".join(f"<th class=\"num\">S{s}</th>" for s in colonne_serate)
    intest += f"<th class=\"num\">{etichetta}</th><th class=\"num\">Diff.</th></tr>"
    corpo = []
    for r in righe:
        cls = " class=\"podio\"" if r["pos"] <= 3 else ""
        celle = f"<td class=\"num\">{r['pos']}</td><td>{html.escape(t.nome_coppia(r['id']))}</td>"
        if colonne_serate:
            celle += "".join(
                f"<td class=\"num\">{fmt(r['per_serata'][s]) if s in r['per_serata'] else 'assente'}</td>"
                for s in colonne_serate)
        celle += f"<td class=\"num\"><b>{fmt(r['vp'])}</b></td><td class=\"num\">{fmt(r['fatti'] - r['subiti'])}</td>"
        corpo.append(f"<tr{cls}>{celle}</tr>")
    return f"<table>{intest}{''.join(corpo)}</table>"


def avviso_html(t: Torneo, avvisi: list[str]) -> str:
    pezzi = []
    if t.config["punteggio"].get("modalita") == "vp" and not t.config["punteggio"].get("tabella_confermata"):
        pezzi.append("<div class=\"avviso\"><b>Classifica PROVVISORIA</b>: la scala punti-vittoria non è ancora "
                     "stata confermata dall'organizzazione.</div>")
    if avvisi:
        pezzi.append("<div class=\"avviso\"><b>Da controllare:</b><br>" + "<br>".join(html.escape(a) for a in avvisi) + "</div>")
    return "".join(pezzi)


# ---------------------------------------------------------------- comandi

def cmd_nuovo(args) -> None:
    d: Path = args.dir
    if (d / "config.json").exists() and not args.sovrascrivi:
        errore(f"Esiste già un torneo in '{d}'. Usa --sovrascrivi per ricrearlo.")
    d.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(json.dumps(CONFIG_BASE))
    cfg["nome"] = args.nome
    cfg["luogo"] = args.luogo or ""
    cfg["contatto"] = args.contatto or ""
    cfg["beneficiario"] = args.beneficiario or ""
    date = [x.strip() for x in (args.date or "").split(",") if x.strip()]
    for i, x in enumerate(date, 1):
        try:
            dt.date.fromisoformat(x)
        except ValueError:
            errore(f"Data non valida: '{x}' (formato AAAA-MM-GG)")
        cfg["serate"].append({"n": i, "data": x, "ora": args.ora})
    (d / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    if not (d / "coppie.csv").exists():
        scrivi_csv(d / "coppie.csv", CAMPI_COPPIE, [])
    if not (d / "movimenti.csv").exists():
        scrivi_csv(d / "movimenti.csv", CAMPI_MOVIMENTI, [])
    print(f"✅ Torneo creato in {d}/")
    for s in cfg["serate"]:
        print(f"   Serata {s['n']}: {data_estesa(s['data'])}, ore {s['ora']}")
    print("⚠️  Ricorda: conferma la scala punti-vittoria in config.json (punteggio.tabella_vp).")


def cmd_iscrivi(args) -> None:
    t = Torneo(args.dir)
    nuovo_id = max(t.coppie, default=0) + 1
    g1, g2 = args.giocatore1.strip(), args.giocatore2.strip()
    for c in t.coppie.values():
        if {c["giocatore1"].lower(), c["giocatore2"].lower()} & {g1.lower(), g2.lower()}:
            print(f"⚠️  Attenzione: un giocatore compare già nella coppia #{c['id']} ({c['giocatore1']} & {c['giocatore2']})")
    righe = list(t.coppie.values()) + [{"id": nuovo_id, "giocatore1": g1, "giocatore2": g2,
                                        "telefono": args.telefono or "", "note": args.note or ""}]
    scrivi_csv(args.dir / "coppie.csv", CAMPI_COPPIE, righe)
    print(f"✅ Iscritta la coppia #{nuovo_id}: {g1} & {g2}  (totale coppie: {len(righe)})")


def cmd_coppie(args) -> None:
    t = Torneo(args.dir)
    if not t.coppie:
        print("Nessuna coppia iscritta.")
        return
    visti: dict[str, int] = {}
    print(f"Coppie iscritte: {len(t.coppie)}\n")
    for cid in sorted(t.coppie):
        c = t.coppie[cid]
        print(f"  #{cid:>3}  {c['giocatore1']} & {c['giocatore2']}" + (f"  ({c['note']})" if c.get("note") else ""))
        for g in (c["giocatore1"], c["giocatore2"]):
            k = g.strip().lower()
            if k in visti and visti[k] != cid:
                print(f"        ⚠️  {g} compare anche nella coppia #{visti[k]}")
            visti[k] = cid
    if len(t.coppie) % 2:
        print("\nℹ️  Numero dispari di coppie: a ogni turno una coppia riposa.")


def cmd_sorteggio(args) -> None:
    t = Torneo(args.dir)
    n = args.serata
    ds = t.dir_serata(n)
    if (ds / "turni.json").exists() and not args.sovrascrivi:
        errore(f"Serata {n} già sorteggiata. Usa --sovrascrivi per rifare il sorteggio (i risultati inseriti andrebbero persi).")
    assenti = {int(x) for x in (args.assenti or "").split(",") if x.strip()}
    sconosciuti = assenti - set(t.coppie)
    if sconosciuti:
        errore(f"Coppie assenti non iscritte: {sorted(sconosciuti)}")
    presenti = sorted(set(t.coppie) - assenti)
    if len(presenti) < 2:
        errore("Servono almeno 2 coppie presenti.")
    seme = args.seme if args.seme is not None else random.SystemRandom().randrange(10**6, 10**7)
    rng = random.Random(seme)
    turni, avvisi = mitchell(presenti, int(t.config.get("turni_mitchell", 3)), rng)
    modo = t.config.get("danese", "casuale")
    if modo == "casuale":
        for k in range(int(t.config.get("turni_danese", 1))):
            tav = danese_casuale(presenti, chi_ha_riposato(turni), rng)
            turni.append({"n": len(turni) + 1, "tipo": "Danese", "tavoli": tav})
    dati = {"serata": n, "seme": seme, "presenti": presenti, "assenti": sorted(assenti),
            "creato": dt.datetime.now().isoformat(timespec="seconds"), "turni": turni}
    ds.mkdir(parents=True, exist_ok=True)
    (ds / "turni.json").write_text(json.dumps(dati, ensure_ascii=False, indent=2), encoding="utf-8")
    righe = [r for tr in turni for r in righe_risultati(t, tr)]
    scrivi_csv(ds / "risultati.csv", CAMPI_RISULTATI, righe)
    print(f"✅ Serata {n}: sorteggio fatto (seme {seme}, riproducibile con --seme {seme}).")
    print(f"   Presenti {len(presenti)} coppie, {len(turni[0]['tavoli'])} tavoli, {len(turni)} turni.")
    if modo == "classifica":
        print("   Turno Danese a classifica: dopo i turni Mitchell esegui 'torneo.py danese --serata", n, "'.")
    for a in avvisi:
        print(f"⚠️  {a}")
    stampa_turni_testo(t, dati)
    print(f"\nRisultati da compilare in: {ds / 'risultati.csv'} (punti_A, punti_B = totale delle smazzate;"
          " esito: vuoto, forfait-A, forfait-B)")


def stampa_turni_testo(t: Torneo, dati: dict) -> None:
    for tr in dati["turni"]:
        print(f"\nTurno {tr['n']} · {tr['tipo']}")
        for tav in tr["tavoli"]:
            print(f"  Tavolo {tav['tavolo']:>2}: {t.nome_coppia(tav['A'])}  vs  {t.nome_coppia(tav['B'])}")


def cmd_danese(args) -> None:
    t = Torneo(args.dir)
    n = args.serata
    dati = t.turni(n)
    if any(tr["tipo"] == "Danese" for tr in dati["turni"]):
        errore(f"La serata {n} ha già un turno Danese.")
    mitchell_turni = {tr["n"] for tr in dati["turni"] if tr["tipo"] == "Mitchell"}
    righe, avvisi = classifica_serata(t, n, mitchell_turni)
    mancanti = [a for a in avvisi if a.startswith("mancano")]
    if mancanti and not args.forza:
        errore("Prima inserisci tutti i risultati Mitchell:\n  " + "\n  ".join(mancanti) + "\n(oppure --forza)")
    tav = danese_classifica([r["id"] for r in righe], chi_ha_riposato(dati["turni"]))
    nuovo = {"n": len(dati["turni"]) + 1, "tipo": "Danese", "tavoli": tav}
    dati["turni"].append(nuovo)
    (t.dir_serata(n) / "turni.json").write_text(json.dumps(dati, ensure_ascii=False, indent=2), encoding="utf-8")
    ris = t.risultati(n) + righe_risultati(t, nuovo)
    scrivi_csv(t.dir_serata(n) / "risultati.csv", CAMPI_RISULTATI, ris)
    print(f"✅ Turno Danese (a classifica) creato per la serata {n}.")
    stampa_turni_testo(t, {"turni": [nuovo]})


def stampa_classifica_testo(t: Torneo, righe: list[dict], modalita: str, serate: list[int] | None = None) -> None:
    etichetta = "VP" if modalita == "vp" else "Punti"
    for r in righe:
        extra = ""
        if serate:
            extra = "  [" + " ".join(fmt(r["per_serata"][s]) if s in r["per_serata"] else "–" for s in serate) + "]"
        print(f"  {r['pos']:>3}. {t.nome_coppia(r['id']):<45} {etichetta} {fmt(r['vp']):>6}  diff {fmt(r['fatti'] - r['subiti']):>6}{extra}")


def cmd_classifica(args) -> None:
    t = Torneo(args.dir)
    modalita = t.config["punteggio"].get("modalita", "vp")
    if not t.config["punteggio"].get("tabella_confermata") and modalita == "vp":
        print("⚠️  PROVVISORIA: scala punti-vittoria non ancora confermata (config.json).")
    if args.generale:
        righe, serate, avvisi = classifica_generale(t)
        print(f"Classifica generale dopo {len(serate)} serate {serate}:\n")
        stampa_classifica_testo(t, righe, modalita, serate)
    else:
        if args.serata is None:
            errore("Indica --serata N oppure --generale")
        righe, avvisi = classifica_serata(t, args.serata)
        print(f"Classifica serata {args.serata}:\n")
        stampa_classifica_testo(t, righe, modalita)
    for a in avvisi:
        print(f"⚠️  {a}")


def cmd_stampa(args) -> None:
    t = Torneo(args.dir)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    modalita = t.config["punteggio"].get("modalita", "vp")
    creati = []
    if args.serata is not None:
        n = args.serata
        cartella = out / f"serata-{n}"
        cartella.mkdir(parents=True, exist_ok=True)
        (cartella / "tabellone.html").write_text(html_tabellone(t, n), encoding="utf-8")
        (cartella / "segnapunti.html").write_text(html_segnapunti(t, n), encoding="utf-8")
        creati += [cartella / "tabellone.html", cartella / "segnapunti.html"]
        righe, avvisi = classifica_serata(t, n)
        if any(r["incontri"] for r in righe):
            corpo = avviso_html(t, avvisi) + tabella_classifica(t, righe, modalita)
            (cartella / "classifica-serata.html").write_text(
                pagina(f"Classifica serata {n}", sottotitolo_serata(t, n), corpo), encoding="utf-8")
            creati.append(cartella / "classifica-serata.html")
    righe, serate, avvisi = classifica_generale(t)
    if serate and any(r["per_serata"] for r in righe):
        corpo = avviso_html(t, avvisi) + tabella_classifica(t, righe, modalita, serate)
        corpo += "<p class=\"nota\">'assente' = coppia non presente alla serata (0 punti). A parità: differenza punti.</p>"
        (out / "classifica-generale.html").write_text(
            pagina("Classifica generale", f"{t.config.get('nome', '')} · dopo {len(serate)} serate", corpo), encoding="utf-8")
        creati.append(out / "classifica-generale.html")
    print("✅ File pronti da stampare (apri nel browser → Stampa → A4):")
    for f in creati:
        print(f"   {f}")


def cmd_stato(args) -> None:
    t = Torneo(args.dir)
    oggi = dt.date.today()
    print(f"🃏 {t.config.get('nome')}")
    print(f"   Coppie iscritte: {len(t.coppie)}")
    for s in t.config.get("serate", []):
        n = int(s["n"])
        ds = t.dir_serata(n)
        stato = "da sorteggiare"
        if (ds / "turni.json").exists():
            _, avvisi = classifica_serata(t, n)
            mancanti = sum(1 for a in avvisi if a.startswith("mancano"))
            stato = "completa ✅" if not mancanti else f"sorteggiata, mancano {mancanti} risultati"
        quando = data_estesa(s["data"]) if s.get("data") else "data da definire"
        futura = s.get("data") and dt.date.fromisoformat(s["data"]) >= oggi
        print(f"   Serata {n}: {quando} — {stato}" + ("  ← prossima" if futura and stato == "da sorteggiare" else ""))
    if t.config["punteggio"].get("modalita") == "vp" and not t.config["punteggio"].get("tabella_confermata"):
        print("   ⚠️  Scala punti-vittoria da confermare in config.json")


def cmd_rendiconto(args) -> None:
    t = Torneo(args.dir)
    mov = leggi_csv(args.dir / "movimenti.csv")
    if not mov:
        errore(f"Nessun movimento in {args.dir / 'movimenti.csv'} (colonne: {', '.join(CAMPI_MOVIMENTI)})")
    entrate: dict[str, float] = {}
    uscite: dict[str, float] = {}
    for m in mov:
        cat = m.get("categoria") or "Altro"
        if numero(m.get("entrata", "")):
            entrate[cat] = entrate.get(cat, 0) + numero(m["entrata"])
        if numero(m.get("uscita", "")):
            uscite[cat] = uscite.get(cat, 0) + numero(m["uscita"])
    te, tu = sum(entrate.values()), sum(uscite.values())
    netto = te - tu
    print(f"Entrate {euro(te)} · Uscite {euro(tu)} · Da devolvere {euro(netto)}")

    def tab(d: dict[str, float], titolo: str, totale: float) -> str:
        r = "".join(f"<tr><td>{html.escape(k)}</td><td class=\"num\">{euro(v)}</td></tr>" for k, v in sorted(d.items()))
        return (f"<h2>{titolo}</h2><table><tr><th>Voce</th><th class=\"num\">Importo</th></tr>{r}"
                f"<tr><td><b>Totale</b></td><td class=\"num\"><b>{euro(totale)}</b></td></tr></table>")

    dettaglio = "".join(
        f"<tr><td>{html.escape(m.get('data', ''))}</td><td>{html.escape(m.get('voce', ''))}</td>"
        f"<td>{html.escape(m.get('categoria', ''))}</td><td class=\"num\">{euro(numero(m['entrata'])) if numero(m.get('entrata', '')) else ''}</td>"
        f"<td class=\"num\">{euro(numero(m['uscita'])) if numero(m.get('uscita', '')) else ''}</td></tr>" for m in mov)
    benef = t.config.get("beneficiario") or "(indicare il beneficiario)"
    corpo = (tab(entrate, "Entrate", te) + tab(uscite, "Uscite", tu) +
             f"<h2>Risultato</h2><table><tr><td><b>Somma netta devoluta a: {html.escape(benef)}</b></td>"
             f"<td class=\"num\"><b>{euro(netto)}</b></td></tr></table>"
             f"<h2>Dettaglio movimenti</h2><table><tr><th>Data</th><th>Voce</th><th>Categoria</th>"
             f"<th class=\"num\">Entrata</th><th class=\"num\">Uscita</th></tr>{dettaglio}</table>"
             "<p class=\"nota\">Raccolta fondi occasionale (art. 143 c. 3 lett. a TUIR; art. 79 c. 4 D.Lgs. 117/2017). "
             "Per gli enti non commerciali il rendiconto separato va redatto entro quattro mesi dalla chiusura "
             "dell'esercizio (art. 20 c. 2 DPR 600/1973). Allegare ricevute e giustificativi. "
             "Documento da far verificare al commercialista prima della pubblicazione.</p>"
             "<div class=\"firme\"><span>Luogo e data ____________________</span><span>Il responsabile ____________________</span></div>")
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    f = out / "rendiconto.html"
    f.write_text(pagina("Rendiconto raccolta fondi", t.config.get("nome", ""), corpo), encoding="utf-8")
    print(f"✅ Rendiconto: {f}")


def cmd_demo(args) -> None:
    d: Path = args.dir
    nomi = ["Rossi", "Bianchi", "Verdi", "Russo", "Ferrari", "Esposito", "Romano", "Colombo", "Ricci",
            "Marino", "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Mancini", "Costa", "Giordano",
            "Rizzo", "Lombardi", "Moretti", "Barbieri", "Fontana", "Santoro", "Mariani", "Rinaldi"]
    iniziali = "AMLGFPSRCDEBTVNO"
    a = argparse.Namespace(dir=d, nome="Torneo DEMO (dati inventati)", luogo="Sede di prova", contatto="",
                           beneficiario="Associazione di esempio", date="2026-08-02,2026-08-07,2026-08-09",
                           ora="21:00", sovrascrivi=True)
    cmd_nuovo(a)
    rng = random.Random(7)
    righe = []
    for i in range(13):
        righe.append({"id": i + 1, "giocatore1": f"{iniziali[i]}. {nomi[2 * i]}",
                      "giocatore2": f"{iniziali[-i - 1]}. {nomi[2 * i + 1]}", "telefono": "", "note": ""})
    scrivi_csv(d / "coppie.csv", CAMPI_COPPIE, righe)
    for n, assenti in ((1, ""), (2, "5")):
        cmd_sorteggio(argparse.Namespace(dir=d, serata=n, assenti=assenti, seme=1000 + n, sovrascrivi=True))
        t = Torneo(d)
        ris = t.risultati(n)
        for r in ris:
            if r["esito"] == "riposo":
                continue
            r["punti_A"] = str(rng.randrange(-40, 300) * 5)
            r["punti_B"] = str(rng.randrange(-40, 300) * 5)
        scrivi_csv(t.dir_serata(n) / "risultati.csv", CAMPI_RISULTATI, ris)
    scrivi_csv(d / "movimenti.csv", CAMPI_MOVIMENTI, [
        {"data": "2026-08-02", "voce": "Quote iscrizione (13 coppie × 30 €)", "categoria": "Quote iscrizione", "entrata": "390", "uscita": "", "note": ""},
        {"data": "2026-08-09", "voce": "Incasso stand gastronomico", "categoria": "Stand gastronomici", "entrata": "1.240,50", "uscita": "", "note": ""},
        {"data": "2026-08-01", "voce": "Mazzi di carte", "categoria": "Materiale di gioco", "entrata": "", "uscita": "86,40", "note": ""},
        {"data": "2026-08-09", "voce": "Coppe premiazione", "categoria": "Premi", "entrata": "", "uscita": "120", "note": ""},
    ])
    print("\n" + "=" * 60 + "\nDEMO pronta. Prova:\n"
          f"  torneo.py --dir {d} stato\n  torneo.py --dir {d} classifica --generale\n"
          f"  torneo.py --dir {d} stampa --serata 1\n  torneo.py --dir {d} rendiconto")


# ---------------------------------------------------------------- CLI

def main() -> None:
    p = argparse.ArgumentParser(description="Gestione torneo di Burraco (Mitchell + Danese)",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--dir", type=Path, default=Path("dati-torneo"), help="cartella dati (default: dati-torneo)")
    p.add_argument("--output", type=Path, default=Path("output/torneo"), help="cartella stampe (default: output/torneo)")
    sub = p.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("nuovo", help="crea un torneo")
    s.add_argument("--nome", required=True)
    s.add_argument("--date", help="date delle serate AAAA-MM-GG separate da virgola")
    s.add_argument("--ora", default="21:00")
    s.add_argument("--luogo")
    s.add_argument("--contatto")
    s.add_argument("--beneficiario")
    s.add_argument("--sovrascrivi", action="store_true")
    s.set_defaults(f=cmd_nuovo)

    s = sub.add_parser("iscrivi", help="iscrive una coppia")
    s.add_argument("giocatore1")
    s.add_argument("giocatore2")
    s.add_argument("--telefono")
    s.add_argument("--note")
    s.set_defaults(f=cmd_iscrivi)

    sub.add_parser("coppie", help="elenco coppie").set_defaults(f=cmd_coppie)
    sub.add_parser("stato", help="riepilogo del torneo").set_defaults(f=cmd_stato)

    s = sub.add_parser("sorteggio", help="sorteggio tavoli di una serata")
    s.add_argument("--serata", type=int, required=True)
    s.add_argument("--assenti", help="id delle coppie assenti, separati da virgola")
    s.add_argument("--seme", type=int, help="seme del sorteggio (per riprodurlo identico)")
    s.add_argument("--sovrascrivi", action="store_true")
    s.set_defaults(f=cmd_sorteggio)

    s = sub.add_parser("danese", help="turno Danese a classifica")
    s.add_argument("--serata", type=int, required=True)
    s.add_argument("--forza", action="store_true", help="procede anche con risultati mancanti")
    s.set_defaults(f=cmd_danese)

    s = sub.add_parser("classifica", help="classifica di serata o generale")
    s.add_argument("--serata", type=int)
    s.add_argument("--generale", action="store_true")
    s.set_defaults(f=cmd_classifica)

    s = sub.add_parser("stampa", help="genera le stampe HTML")
    s.add_argument("--serata", type=int)
    s.set_defaults(f=cmd_stampa)

    sub.add_parser("rendiconto", help="rendiconto raccolta fondi").set_defaults(f=cmd_rendiconto)
    sub.add_parser("demo", help="crea un torneo di esempio").set_defaults(f=cmd_demo)

    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
