#!/usr/bin/env python3
"""Controllo qualità di pagine HTML. Solo libreria standard.

Uso:
    python3 .claude/skills/sito-web/scripts/controlla_sito.py index.html [altri.html ...]
    python3 .claude/skills/sito-web/scripts/controlla_sito.py index.html --json

Segnala:
  ERRORI   tag non chiusi o chiusi male, id duplicati, link interni (#ancora) rotti
  AVVISI   lang/viewport/title mancanti, immagini senza alt, titoli che saltano
           livelli, link tel: con spazi, target=_blank senza rel=noopener,
           risorse http:// non sicure
  CONSIGLI meta description e anteprima social (Open Graph) mancanti
Esce con codice 1 se ci sono errori.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

VUOTI = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
# Elementi la cui chiusura è facoltativa in HTML5: non segnalarli come "non chiusi".
CHIUSURA_FACOLTATIVA = {
    "html", "head", "body", "p", "li", "dt", "dd", "tr", "td", "th", "thead",
    "tbody", "tfoot", "option", "optgroup", "rp", "rt", "colgroup", "caption",
}


class Analizzatore(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.pila: list[tuple[str, int]] = []
        self.errori: list[str] = []
        self.avvisi: list[str] = []
        self.consigli: list[str] = []
        self.ids: dict[str, int] = {}
        self.link: list[tuple[str, int]] = []
        self.risorse: list[tuple[str, int]] = []
        self.titoli: list[tuple[int, int]] = []
        self.meta: dict[str, str] = {}
        self.lang: str | None = None
        self.ha_title = False

    # --- tag di apertura -------------------------------------------------
    def _attributi(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        riga = self.getpos()[0]
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang") or None
        if a.get("id"):
            ident = a["id"]
            if ident in self.ids:
                self.errori.append(
                    f"riga {riga}: id duplicato '{ident}' (già usato alla riga {self.ids[ident]})"
                )
            else:
                self.ids[ident] = riga
        if tag == "a" and "href" in a:
            self.link.append((a["href"], riga))
            if a.get("target") == "_blank" and "noopener" not in a.get("rel", ""):
                self.avvisi.append(f"riga {riga}: link con target=_blank senza rel=\"noopener\"")
        if tag == "img" and "alt" not in a:
            self.avvisi.append(f"riga {riga}: immagine senza testo alternativo (alt)")
        if tag == "meta":
            chiave = (a.get("name") or a.get("property") or "").lower()
            if chiave:
                self.meta[chiave] = a.get("content", "")
        for attr in ("src", "href"):
            val = a.get(attr, "")
            if val.startswith("http://"):
                self.risorse.append((val, riga))
        if re.fullmatch(r"h[1-6]", tag):
            self.titoli.append((int(tag[1]), riga))
        if tag == "title":
            self.ha_title = True

    def handle_starttag(self, tag, attrs):
        self._attributi(tag, attrs)
        if tag in VUOTI:
            return
        # chiusure implicite più comuni
        if self.pila and tag in ("li", "dt", "dd", "p", "tr", "td", "th", "option"):
            if self.pila[-1][0] == tag or (tag in ("td", "th") and self.pila[-1][0] in ("td", "th")):
                self.pila.pop()
        self.pila.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        self._attributi(tag, attrs)

    # --- tag di chiusura -------------------------------------------------
    def handle_endtag(self, tag):
        riga = self.getpos()[0]
        if tag in VUOTI:
            return
        if not any(t == tag for t, _ in self.pila):
            if tag in CHIUSURA_FACOLTATIVA:
                self.avvisi.append(f"riga {riga}: </{tag}> senza apertura corrispondente")
            else:
                self.errori.append(f"riga {riga}: </{tag}> chiude un elemento mai aperto")
            return
        while self.pila:
            aperto, riga_ap = self.pila.pop()
            if aperto == tag:
                break
            if aperto not in CHIUSURA_FACOLTATIVA:
                self.errori.append(
                    f"riga {riga_ap}: <{aperto}> non chiuso (trovato </{tag}> alla riga {riga})"
                )

    # --- verifica finale --------------------------------------------------
    def concludi(self) -> None:
        for aperto, riga in self.pila:
            if aperto not in CHIUSURA_FACOLTATIVA:
                self.errori.append(f"riga {riga}: <{aperto}> non viene mai chiuso")
        for href, riga in self.link:
            if href.startswith("#") and len(href) > 1 and href[1:] not in self.ids:
                self.errori.append(f"riga {riga}: link interno '{href}' punta a un id inesistente")
            if href.startswith("tel:"):
                numero = href[4:]
                if not re.fullmatch(r"\+?[0-9]+", numero):
                    self.avvisi.append(
                        f"riga {riga}: numero '{href}' con caratteri non validi (usa solo cifre, es. tel:+393...)"
                    )
            if href.startswith("mailto:") and "@" not in href:
                self.avvisi.append(f"riga {riga}: indirizzo email non valido in '{href}'")
        for url, riga in self.risorse:
            self.avvisi.append(f"riga {riga}: risorsa non sicura (http://): {url}")
        if not self.lang:
            self.avvisi.append("manca l'attributo lang su <html> (es. lang=\"it\")")
        if "viewport" not in self.meta:
            self.avvisi.append("manca <meta name=\"viewport\">: la pagina non si adatta al telefono")
        if not self.ha_title:
            self.avvisi.append("manca il <title> della pagina")
        h1 = [r for liv, r in self.titoli if liv == 1]
        if len(h1) > 1:
            self.avvisi.append(f"più di un <h1> (righe {', '.join(map(str, h1))})")
        precedente = 0
        for liv, riga in self.titoli:
            if precedente and liv > precedente + 1:
                self.avvisi.append(f"riga {riga}: titolo h{liv} dopo h{precedente} (livello saltato)")
            precedente = liv
        if "description" not in self.meta:
            self.consigli.append("aggiungi <meta name=\"description\"> (testo mostrato da Google)")
        if "og:title" not in self.meta or "og:image" not in self.meta:
            self.consigli.append(
                "aggiungi i meta Open Graph (og:title, og:description, og:image) per l'anteprima su WhatsApp e social"
            )


def analizza(percorso: Path) -> dict:
    testo = percorso.read_text(encoding="utf-8", errors="replace")
    a = Analizzatore()
    a.feed(testo)
    a.close()
    a.concludi()
    return {"file": str(percorso), "errori": a.errori, "avvisi": a.avvisi, "consigli": a.consigli}


def stampa(rapporto: dict) -> None:
    print(f"\n== {rapporto['file']}")
    if not (rapporto["errori"] or rapporto["avvisi"] or rapporto["consigli"]):
        print("  ✅ Nessun problema trovato.")
        return
    for titolo, chiave, simbolo in (("ERRORI", "errori", "❌"), ("AVVISI", "avvisi", "⚠️ "), ("CONSIGLI", "consigli", "💡")):
        if rapporto[chiave]:
            print(f"  {titolo} ({len(rapporto[chiave])})")
            for voce in rapporto[chiave]:
                print(f"   {simbolo} {voce}")


def main() -> int:
    p = argparse.ArgumentParser(description="Controllo qualità HTML")
    p.add_argument("file", nargs="+", type=Path)
    p.add_argument("--json", action="store_true", help="risultato in JSON")
    args = p.parse_args()
    rapporti = [analizza(f) for f in args.file]
    if args.json:
        print(json.dumps(rapporti, ensure_ascii=False, indent=2))
    else:
        for r in rapporti:
            stampa(r)
    return 1 if any(r["errori"] for r in rapporti) else 0


if __name__ == "__main__":
    sys.exit(main())
