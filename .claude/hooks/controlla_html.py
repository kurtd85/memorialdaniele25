#!/usr/bin/env python3
"""Hook PostToolUse: dopo ogni modifica a un file .html ne controlla la struttura.

- Errori (tag non chiusi, id duplicati, ancore rotte): li segnala a Claude
  (exit 2) così vengono corretti subito.
- Avvisi: li passa a Claude come contesto, senza bloccare.
- File non HTML o input inatteso: esce in silenzio.
"""
import json
import os
import sys
from pathlib import Path

RADICE = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(RADICE / ".claude" / "skills" / "sito-web" / "scripts"))


def main() -> int:
    try:
        dati = json.load(sys.stdin)
        percorso = Path((dati.get("tool_input") or {}).get("file_path") or "")
    except Exception:
        return 0
    if percorso.suffix.lower() not in (".html", ".htm") or not percorso.is_file():
        return 0
    try:
        from controlla_sito import analizza
        r = analizza(percorso)
    except Exception:
        return 0
    nome = percorso.name
    if r["errori"]:
        righe = "\n".join(f"- {e}" for e in r["errori"])
        print(f"Controllo HTML di {nome}: {len(r['errori'])} errori da correggere:\n{righe}", file=sys.stderr)
        return 2
    if r["avvisi"]:
        righe = "\n".join(f"- {a}" for a in r["avvisi"][:10])
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": f"Controllo HTML di {nome}: nessun errore, {len(r['avvisi'])} avvisi:\n{righe}",
            }
        }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
