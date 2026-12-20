#!/usr/bin/env python3
"""Cassetta degli attrezzi video/audio per produzioni con AI (basata su ffmpeg).

Solo libreria standard + ffmpeg/ffprobe. Ogni comando stampa il comando ffmpeg
usato (per trasparenza) e salva in output/media/ salvo --out.

Comandi:
  info FILE...                 scheda tecnica leggibile + problemi (VFR, interlacciato, ...)
  provino FILE                 foglio provini (contact sheet) con tempi, per vedere un video in un'immagine
  fotogramma FILE --t 5.2      un fotogramma PNG (es. start/end image per Higgsfield)
  fotogrammi FILE --fps 2      sequenza di fotogrammi
  taglia FILE --da 5 --a 12    taglio (veloce; --preciso per taglio al fotogramma)
  conforma FILE --formato hd   consegna: hd | 4k | verticale | quadrato | 2k-dci, fps, h264/prores
  proxy FILE                   copia leggera 540p per revisione e condivisione
  audio FILE                   estrae l'audio WAV 48 kHz (input per lip-sync)
  loudness FILE                misura EBU R128 (TV: -23 LUFS; web/social: -14 LUFS)
  normalizza FILE --target -23 normalizzazione in due passaggi
  confronta A B                prima/dopo affiancati con etichette
  gif FILE                     GIF leggera di anteprima
  unisci A B [C...]            unisce clip (ricodifica sicura, formati diversi ok)
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

FORMATI = {
    "hd": (1920, 1080),
    "4k": (3840, 2160),
    "2k-dci": (2048, 1080),
    "verticale": (1080, 1920),
    "quadrato": (1080, 1080),
    "720p": (1280, 720),
}


def esci(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr)
    sys.exit(1)


def controlla_ffmpeg() -> None:
    for prog in ("ffmpeg", "ffprobe"):
        if not shutil.which(prog):
            esci(f"{prog} non trovato. Installa ffmpeg (Windows: winget install ffmpeg · Mac: brew install ffmpeg).")


def esegui(cmd: list[str], silenzioso: bool = False) -> subprocess.CompletedProcess:
    if not silenzioso:
        print("$ " + " ".join(shlex.quote(c) for c in cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 and not silenzioso:
        coda = "\n".join(r.stderr.strip().splitlines()[-8:])
        esci(f"ffmpeg ha restituito un errore:\n{coda}")
    return r


def sonda(file: Path) -> dict:
    if not file.exists():
        esci(f"File non trovato: {file}")
    r = esegui(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(file)], True)
    if r.returncode != 0:
        esci(f"Impossibile leggere {file}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def durata(file: Path) -> float:
    return float(sonda(file)["format"].get("duration") or 0)


def destinazione(args, file: Path, suffisso: str, estensione: str | None = None) -> Path:
    cartella = Path(args.out)
    cartella.mkdir(parents=True, exist_ok=True)
    return cartella / f"{file.stem}{suffisso}{estensione or file.suffix}"


def tempo(sec: float) -> str:
    m, s = divmod(sec, 60)
    h, m = divmod(int(m), 60)
    return f"{h:02d}:{m:02d}:{s:06.3f}" if h else f"{m:02d}:{s:06.3f}"


def fps_testo(valore: str) -> float:
    try:
        return float(Fraction(valore)) if valore and valore != "0/0" else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


# ------------------------------------------------------------------ comandi

def cmd_info(args) -> None:
    for f in args.file:
        d = sonda(Path(f))
        fm = d["format"]
        print(f"\n🎞️  {f}")
        dur = float(fm.get("duration") or 0)
        mb = int(fm.get("size") or 0) / 1_048_576
        br = int(fm.get("bit_rate") or 0) / 1000
        print(f"   Contenitore {fm.get('format_long_name', '?')} · durata {tempo(dur)} · {mb:.1f} MB · {br:,.0f} kb/s")
        problemi = []
        for s in d["streams"]:
            if s["codec_type"] == "video" and s.get("disposition", {}).get("attached_pic"):
                continue
            if s["codec_type"] == "video":
                r, avg = fps_testo(s.get("r_frame_rate")), fps_testo(s.get("avg_frame_rate"))
                pix = s.get("pix_fmt", "?")
                bit = "10 bit" if "10" in pix else "12 bit" if "12" in pix else "8 bit"
                colore = "/".join(x for x in (s.get("color_space"), s.get("color_primaries"), s.get("color_transfer")) if x) or "non dichiarato"
                rot = ""
                for sd in s.get("side_data_list", []) or []:
                    if "rotation" in sd:
                        rot = f" · ruotato {sd['rotation']}°"
                print(f"   Video  {s.get('codec_name')} {s.get('profile', '')} · {s.get('width')}×{s.get('height')} · "
                      f"{avg:.3f} fps · {pix} ({bit}) · colore {colore}{rot}")
                if r and avg and abs(r - avg) > 0.01:
                    problemi.append(f"frame rate variabile ({r:.3f} vs {avg:.3f}): conformalo a fps fissi prima di montare")
                if s.get("field_order") not in (None, "progressive", "unknown"):
                    problemi.append(f"video interlacciato ({s.get('field_order')}): deinterlaccia (conforma lo fa)")
                if (s.get("width") or 0) % 2 or (s.get("height") or 0) % 2:
                    problemi.append("dimensioni dispari: alcuni codec/servizi le rifiutano")
                if colore == "non dichiarato":
                    problemi.append("spazio colore non dichiarato: in consegna usa Rec.709 (conforma lo imposta)")
            elif s["codec_type"] == "audio":
                print(f"   Audio  {s.get('codec_name')} · {s.get('sample_rate')} Hz · {s.get('channels')} canali "
                      f"({s.get('channel_layout', '?')})")
                if s.get("sample_rate") and int(s["sample_rate"]) != 48000:
                    problemi.append(f"audio a {s['sample_rate']} Hz: lo standard video è 48000 Hz")
        if not any(s["codec_type"] == "audio" for s in d["streams"]):
            print("   Audio  nessuna traccia")
        for p in problemi:
            print(f"   ⚠️  {p}")


def cmd_provino(args) -> None:
    f = Path(args.file)
    dur = durata(f)
    n = args.colonne * args.righe
    passo = max(dur / n, 0.04)
    out = destinazione(args, f, "_provino", ".jpg")
    base = (f"fps=1/{passo:.4f},scale={args.larghezza}:-2,"
            "drawtext=font=Sans:text='%{pts\\:hms}':x=6:y=h-th-6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4,"
            f"tile={args.colonne}x{args.righe}:padding=4:margin=4:color=white")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", base, "-frames:v", "1", "-q:v", "3", str(out)]
    r = esegui(cmd, silenzioso=True)
    if r.returncode != 0:  # senza font disponibile: provino senza tempi
        base = re.sub(r"drawtext=[^,]+,", "", base)
        cmd[cmd.index("-vf") + 1] = base
        esegui(cmd)
    print(f"✅ Provino ({n} fotogrammi, uno ogni {passo:.1f} s): {out}")


def cmd_fotogramma(args) -> None:
    f = Path(args.file)
    out = destinazione(args, f, f"_t{str(args.t).replace(':', '-')}", ".png")
    esegui(["ffmpeg", "-y", "-v", "error", "-ss", str(args.t), "-i", str(f), "-frames:v", "1", str(out)])
    print(f"✅ Fotogramma: {out}")


def cmd_fotogrammi(args) -> None:
    f = Path(args.file)
    cartella = Path(args.out) / f"{f.stem}_fotogrammi"
    cartella.mkdir(parents=True, exist_ok=True)
    est = "png" if args.png else "jpg"
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", f"fps={args.fps}", "-q:v", "2", str(cartella / f"f_%05d.{est}")])
    print(f"✅ {len(list(cartella.glob('f_*')))} fotogrammi in {cartella}")


def cmd_taglia(args) -> None:
    f = Path(args.file)
    out = destinazione(args, f, f"_taglio_{str(args.da).replace(':', '-')}")
    # durata esplicita: evita ambiguità di -to con -ss prima o dopo -i
    lunghezza = ["-t", f"{secondi(args.a) - secondi(args.da):.3f}"] if args.a else []
    if args.a and secondi(args.a) <= secondi(args.da):
        esci("--a deve essere dopo --da")
    if args.preciso:
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(args.da), "-i", str(f), *lunghezza,
               "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", str(out)]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(args.da), "-i", str(f), *lunghezza,
               "-c", "copy", "-avoid_negative_ts", "make_zero", str(out)]
    esegui(cmd)
    print(f"✅ Taglio: {out}" + ("" if args.preciso else "  (veloce: inizia sul fotogramma chiave più vicino; --preciso per l'esatto)"))


def secondi(t: str | float) -> float:
    if isinstance(t, (int, float)):
        return float(t)
    parti = [float(p) for p in str(t).split(":")]
    s = 0.0
    for p in parti:
        s = s * 60 + p
    return s


def cmd_conforma(args) -> None:
    f = Path(args.file)
    w, h = FORMATI[args.formato]
    if args.adatta == "ritaglia":
        geo = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
    else:
        geo = f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black"
    vf = f"bwdif=deint=interlaced,{geo},setsar=1,fps={args.fps}"
    if args.codec == "prores":
        out = destinazione(args, f, f"_{args.formato}_{args.fps}p_prores", ".mov")
        vcod = ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-vendor", "apl0"]
        acod = ["-c:a", "pcm_s24le", "-ar", "48000"]
    else:
        out = destinazione(args, f, f"_{args.formato}_{args.fps}p", ".mp4")
        vcod = ["-c:v", "libx264", "-crf", str(args.crf), "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        acod = ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    colore = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", vf, *vcod, *colore, *acod, str(out)])
    print(f"✅ Conformato {w}×{h} @ {args.fps} fps ({args.codec}, Rec.709): {out}")
    if args.formato == "4k":
        print("ℹ️  Ingrandire da una sorgente più piccola non aggiunge dettaglio: per un vero 4K usa un upscaler AI e poi conforma.")


def cmd_proxy(args) -> None:
    f = Path(args.file)
    out = destinazione(args, f, "_proxy", ".mp4")
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", "scale=-2:540:flags=bicubic", "-c:v", "libx264",
            "-crf", "28", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(out)])
    mb = out.stat().st_size / 1_048_576
    print(f"✅ Proxy 540p ({mb:.1f} MB): {out}")


def cmd_audio(args) -> None:
    f = Path(args.file)
    if args.mp3:
        out = destinazione(args, f, "_audio", ".mp3")
        cod = ["-c:a", "libmp3lame", "-q:a", "2"]
    else:
        out = destinazione(args, f, "_audio", ".wav")
        cod = ["-c:a", "pcm_s16le", "-ar", "48000"]
    canali = ["-ac", "1"] if args.mono else []
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vn", *canali, *cod, str(out)])
    print(f"✅ Audio: {out}")


def misura_loudness(f: Path, target: float) -> dict:
    r = esegui(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af",
                f"loudnorm=I={target}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], silenzioso=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        esci("Impossibile misurare il loudness (il file ha una traccia audio?)")
    return json.loads(m.group(0))


def cmd_loudness(args) -> None:
    f = Path(args.file)
    d = misura_loudness(f, args.target)
    i, tp, lra = float(d["input_i"]), float(d["input_tp"]), float(d["input_lra"])
    print(f"🔊 {f.name}: loudness integrato {i:.1f} LUFS · true peak {tp:.1f} dBTP · range {lra:.1f} LU")
    print(f"   Riferimenti: TV/broadcast EBU R128 = -23 LUFS (picco ≤ -1 dBTP) · web/social ≈ -14 LUFS")
    scarto = i - args.target
    if abs(scarto) <= 1 and tp <= -1:
        print(f"   ✅ In specifica per il target {args.target} LUFS")
    else:
        print(f"   ⚠️  Fuori target {args.target} LUFS di {scarto:+.1f} LU" + (" e picco troppo alto" if tp > -1 else "") +
              f" → media.py normalizza {f} --target {args.target}")


def cmd_normalizza(args) -> None:
    f = Path(args.file)
    d = misura_loudness(f, args.target)
    out = destinazione(args, f, f"_{abs(int(args.target))}LUFS")
    filtro = (f"loudnorm=I={args.target}:TP=-1:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
              f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    acod = ["-c:a", "pcm_s24le"] if out.suffix.lower() in (".wav", ".mov") else ["-c:a", "aac", "-b:a", "320k"]
    vcopy = [] if out.suffix.lower() == ".wav" else ["-c:v", "copy"]
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-af", filtro, "-ar", "48000", *vcopy, *acod, str(out)])
    print(f"✅ Normalizzato a {args.target} LUFS: {out}")


def cmd_confronta(args) -> None:
    a, b = Path(args.a), Path(args.b)
    sa = next(s for s in sonda(a)["streams"] if s["codec_type"] == "video")
    h = int(sa["height"]) - int(sa["height"]) % 2
    out = destinazione(args, a, f"_vs_{b.stem}", ".mp4")
    etichetta = ("drawtext=font=Sans:text='{t}':x=20:y=20:fontsize=h/18:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8")
    impila = "vstack" if args.sopra else "hstack"
    filtro = (f"[0:v]scale=-2:{h},setsar=1,{etichetta.format(t=args.etichetta_a)}[a];"
              f"[1:v]scale=-2:{h},setsar=1,{etichetta.format(t=args.etichetta_b)}[b];"
              f"[a][b]{impila}=inputs=2:shortest=1,scale='trunc(iw/2)*2':'trunc(ih/2)*2'[v]")
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(a), "-i", str(b), "-filter_complex", filtro, "-map", "[v]",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
    print(f"✅ Confronto: {out}")


def cmd_gif(args) -> None:
    f = Path(args.file)
    out = destinazione(args, f, "", ".gif")
    filtro = (f"fps={args.fps},scale={args.larghezza}:-1:flags=lanczos,split[s0][s1];"
              "[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4")
    esegui(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-filter_complex", filtro, str(out)])
    print(f"✅ GIF ({out.stat().st_size / 1_048_576:.1f} MB): {out}")


def cmd_unisci(args) -> None:
    files = [Path(x) for x in args.file]
    v0 = next(s for s in sonda(files[0])["streams"] if s["codec_type"] == "video")
    w, h = int(v0["width"]), int(v0["height"])
    fps = round(fps_testo(v0.get("avg_frame_rate")) or 25, 3)
    ingressi, parti = [], []
    for i, f in enumerate(files):
        ingressi += ["-i", str(f)]
        ha_audio = any(s["codec_type"] == "audio" for s in sonda(f)["streams"])
        parti.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{i}];")
        if ha_audio:
            parti.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}];")
        else:
            parti.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={durata(f)}[a{i}];")
    concat = "".join(f"[v{i}][a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=1:a=1[v][a]"
    out = destinazione(args, files[0], "_unito", ".mp4")
    esegui(["ffmpeg", "-y", "-v", "error", *ingressi, "-filter_complex", "".join(parti) + concat, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out)])
    print(f"✅ Uniti {len(files)} clip ({w}×{h} @ {fps} fps): {out}")


# ------------------------------------------------------------------ CLI

def main() -> None:
    controlla_ffmpeg()
    p = argparse.ArgumentParser(description="Attrezzi video/audio per produzioni AI",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--out", default="output/media", help="cartella di uscita (default output/media)")
    sub = p.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("info"); s.add_argument("file", nargs="+"); s.set_defaults(f=cmd_info)
    s = sub.add_parser("provino"); s.add_argument("file")
    s.add_argument("--colonne", type=int, default=4); s.add_argument("--righe", type=int, default=4)
    s.add_argument("--larghezza", type=int, default=360); s.set_defaults(f=cmd_provino)
    s = sub.add_parser("fotogramma"); s.add_argument("file"); s.add_argument("--t", default="0")
    s.set_defaults(f=cmd_fotogramma)
    s = sub.add_parser("fotogrammi"); s.add_argument("file"); s.add_argument("--fps", default="1")
    s.add_argument("--png", action="store_true"); s.set_defaults(f=cmd_fotogrammi)
    s = sub.add_parser("taglia"); s.add_argument("file"); s.add_argument("--da", default="0")
    s.add_argument("--a"); s.add_argument("--preciso", action="store_true"); s.set_defaults(f=cmd_taglia)
    s = sub.add_parser("conforma"); s.add_argument("file")
    s.add_argument("--formato", choices=FORMATI, default="hd"); s.add_argument("--fps", default="25")
    s.add_argument("--codec", choices=["h264", "prores"], default="h264"); s.add_argument("--crf", type=int, default=16)
    s.add_argument("--adatta", choices=["bande", "ritaglia"], default="bande"); s.set_defaults(f=cmd_conforma)
    s = sub.add_parser("proxy"); s.add_argument("file"); s.set_defaults(f=cmd_proxy)
    s = sub.add_parser("audio"); s.add_argument("file"); s.add_argument("--mono", action="store_true")
    s.add_argument("--mp3", action="store_true"); s.set_defaults(f=cmd_audio)
    s = sub.add_parser("loudness"); s.add_argument("file"); s.add_argument("--target", type=float, default=-23)
    s.set_defaults(f=cmd_loudness)
    s = sub.add_parser("normalizza"); s.add_argument("file"); s.add_argument("--target", type=float, default=-23)
    s.set_defaults(f=cmd_normalizza)
    s = sub.add_parser("confronta"); s.add_argument("a"); s.add_argument("b")
    s.add_argument("--etichetta-a", default="PRIMA"); s.add_argument("--etichetta-b", default="DOPO")
    s.add_argument("--sopra", action="store_true", help="uno sopra l'altro invece che affiancati")
    s.set_defaults(f=cmd_confronta)
    s = sub.add_parser("gif"); s.add_argument("file"); s.add_argument("--fps", type=int, default=12)
    s.add_argument("--larghezza", type=int, default=480); s.set_defaults(f=cmd_gif)
    s = sub.add_parser("unisci"); s.add_argument("file", nargs="+"); s.set_defaults(f=cmd_unisci)

    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
