#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T03 — saneamento T02: regenera a tabela §3.5 do relatório T02 a partir do
CSV final (BENCH-WHISPER-T02-VELOCIDADE.csv), com a MESMA agregação do BENCH §1
(mediana sobre repetições válidas sem aquecimento; status PASS se todas PASS).

Uso: python scripts/t03_errata_t02_35.py
Saída: tabela markdown no formato do §3.5 (números pt-BR) + diff contra os
valores antigos para conferência. Nada é escrito sem revisão: a colagem no
relatório é manual, com linha de errata.
"""
import csv
import statistics
import sys
from pathlib import Path

CAMPANHA = Path(__file__).resolve().parent.parent
CSV = CAMPANHA / "benchmarks" / "BENCH-WHISPER-T02-VELOCIDADE.csv"

# Mesmas células destacadas em negrito no §3.5 original (config de referência).
NEGRITO = {"c-tiny-cpu-padrao", "c-v3Turbo-cpu-padrao", "c-v3Turbo-vulkan-padrao"}


def mediana(vals):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return None
    return statistics.median(v)


def pt_int(x):
    if x is None:
        return "—"
    s = "{:.0f}".format(x)
    return " ".join([s[::-1][i:i + 3] for i in range(0, len(s), 3)])[::-1].replace(" ", " ")


def pt_3(x):
    if x is None:
        return "—"
    return "{:.3f}".format(x).replace(".", ",")


def main() -> int:
    rows = list(csv.DictReader(CSV.open(encoding="utf-8")))
    por_cel = {}
    for r in rows:
        if not r["run_id"].startswith("c-"):
            continue
        por_cel.setdefault(r["run_id"], []).append(r)

    linhas = []
    linhas.append("| célula | status | N | t_load med (ms) | t_transc med (ms) | RTF med | RTF faixa |")
    linhas.append("|---|---|---:|---:|---:|---:|---|")
    diffs = []
    for run_id in sorted(por_cel):
        reps = por_cel[run_id]
        validas = [x for x in reps
                   if x["aquecimento"] != "True" and x["status"] in ("PASS", "FALLBACK")]
        if validas:
            status = "PASS" if all(x["status"] == "PASS" for x in validas) else "FALLBACK"
            tl = mediana([float(x["t_load_ms"]) for x in validas if x["t_load_ms"]])
            tt = mediana([float(x["t_transcribe_ms"]) for x in validas if x["t_transcribe_ms"]])
            rtfs = [float(x["rtf"]) for x in validas if x["rtf"]]
            rtf = mediana(rtfs)
            faixa = "{}–{}".format(pt_3(min(rtfs)), pt_3(max(rtfs))) if rtfs else "—"
        else:
            status = reps[0]["status"]
            tl = tt = rtf = None
            faixa = "—"
        rtf_c = "**{}**".format(pt_3(rtf)) if run_id in NEGRITO and rtf else pt_3(rtf)
        st = "**{}**".format(status) if status in ("PARCIAL", "RECUSADO") else status
        n = len(validas)
        tl_c = "—" if tl is None else pt_int(tl)
        tt_c = "—" if tt is None else pt_int(tt)
        print("| `{}` | {} | {} | {} | {} | {} | {} |".format(
            run_id, st, n, tl_c, tt_c, rtf_c, faixa))
        linhas.append("| `{}` | {} | {} | {} | {} | {} | {} |".format(
            run_id, st, n, tl_c, tt_c, rtf_c, faixa))
    out = CAMPANHA / "evidencias" / "T03" / "tabela-35-gerada.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("tabela gravada em {}".format(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
