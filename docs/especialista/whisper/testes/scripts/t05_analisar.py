#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T05 — ANALISADOR da bateria robustez/ciclo de vida (Whisper.cpp).

Lê evidencias/T05/celulas/*/ (celula.json + *.json + __amostras.jsonl +
*.jsonl + logcat.txt + serie_termica_host.json) e escreve:
 * benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md + .csv (matriz por cena)
 * benchmarks/BENCH-WHISPER-T05-SESSOES.csv (20 sessões: PSS/FD/threads)
 * benchmarks/BENCH-WHISPER-T05-TERMICA.csv (série temporal das corridas)

Regras: nenhuma tabela digitada à mão; check de soma/consistência no fim
(exit!=0 se inconsistente). Dado não medido = NAO_MEDIDO (nunca estimado).
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from pathlib import Path

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
EVID = CAMPANHA / "evidencias" / "T05"
CELULAS_DIR = EVID / "celulas"
BENCH = CAMPANHA / "benchmarks"
SCHEMA = "sig-whisper-t05-robustez/v1"


def fmt(v, casas=3):
    if v is None:
        return "NAO_MEDIDO"
    try:
        if isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))):
            return "NAO_MEDIDO"
        if isinstance(v, bool):
            return str(v)
        return ("{:.%df}" % casas).format(float(v))
    except Exception:
        return str(v)


def mediana(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def palavras_modelo(texto: str) -> int:
    # Contrato da fixture (MANIFESTO-FIXTURES.md): ref-F-SILENCIO.txt é vazia;
    # qualquer palavra DO MODELO é alucinação. Desconta o eco do nome do
    # arquivo (UI) e a decoração `---`/`===` da tela.
    if not texto:
        return 0
    n = 0
    for tok in str(texto).split():
        t = tok.strip().lower()
        if not t:
            continue
        if t.endswith((".wav", ".pcm")):
            continue
        if set(t) <= set("-=|_[]()"):
            continue
        n += 1
    return n


def ler_jsonl(p: Path) -> list[dict]:
    out = []
    if not p.is_file():
        return out
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except Exception:
                continue
    return out


def coletar_reps():
    reps = []
    for d in sorted(CELULAS_DIR.iterdir()):
        if not d.is_dir() or d.name == "00-prevoo":
            continue
        if d.name.endswith("-pcm-desvio"):
            continue  # evidência de desvio (B1 passagem pcm), não resultado
        info = {}
        if (d / "celula.json").is_file():
            try:
                info = json.loads((d / "celula.json").read_text(encoding="utf-8"))
            except Exception:
                info = {}
        for jp in sorted(d.glob("*.json")):
            if jp.name in ("celula.json",) or jp.name.endswith("__parcial.json"):
                continue
            if "__passo" in jp.name:
                continue
            try:
                crep = json.loads(jp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(crep, dict):
                continue  # serie_termica_host.json e outros agregados (lista)
            if crep.get("schema") != SCHEMA:
                continue
            crep["_run_id"] = info.get("run_id", d.name)
            crep["_celula_dir"] = d.name
            crep["_celula_estado"] = info.get("estado", "?")
            crep["_restauracao_modelo"] = info.get("restauracao_modelo")
            crep["_restauracao_escrita"] = info.get("restauracao_escrita")
            reps.append(crep)
    return reps


def linha_principal(r: dict) -> dict:
    cena = r.get("cena", "?")
    base = {
        "run_id": r.get("_run_id"), "rep": r.get("rep"), "cena": cena,
        "run_status": r.get("run_status"), "backend_pedido": r.get("backend_pedido"),
        "effective_backend_kind": r.get("effective_backend_kind"),
        "erro": (r.get("erro") or "")[:160],
    }
    if cena == "SESSOES20":
        ss = r.get("sessoes", [])
        pss = [s.get("pss_kib") for s in ss if isinstance(s.get("pss_kib"), (int, float)) and s["pss_kib"] > 0]
        fds = [s.get("fds") for s in ss if isinstance(s.get("fds"), (int, float)) and s["fds"] >= 0]
        th = [s.get("threads") for s in ss if isinstance(s.get("threads"), (int, float)) and s["threads"] >= 0]
        base.update({
            "sessoes_ok": r.get("sessoes_ok"), "sessoes_falha": r.get("sessoes_falha"),
            "pss_s1_kib": pss[0] if pss else None,
            "pss_s10_kib": pss[9] if len(pss) > 9 else None,
            "pss_s20_kib": pss[-1] if pss else None,
            "pss_delta_s20_s1_kib": (pss[-1] - pss[0]) if len(pss) >= 2 else None,
            "fds_max": max(fds) if fds else None,
            "fds_delta": (fds[-1] - fds[0]) if len(fds) >= 2 else None,
            "threads_max": max(th) if th else None,
        })
    elif cena == "TRANSICAO":
        ps = r.get("passos", [])
        base.update({
            "passos_falha": r.get("passos_falha"),
            "passos_n": len(ps),
            "fallbacks": sum(1 for p in ps if p.get("fallback")),
        })
    elif cena == "NEGATIVO":
        base.update({
            "cenario": r.get("cenario"), "rota": r.get("rota"),
            "status_ui": (r.get("status_ui") or "")[:120],
            "fallback": r.get("fallback"), "tombstone": r.get("tombstone"),
        })
    elif cena == "ESPACO":
        base.update({
            "modo": r.get("modo"), "rota": r.get("rota"),
            "comportamento": r.get("comportamento"),
            "escrita_ok": (r.get("sonda_escrita") or {}).get("escrita_ok"),
            "status_ui": (r.get("status_ui") or "")[:120],
        })
    elif cena == "OOM":
        fs = r.get("fases", [])
        base.update({"fases_n": len(fs), "falhas": r.get("falhas")})
    elif cena == "TERMICA":
        am = r.get("amostras_termicas", [])
        rtf = [a.get("rtf") for a in am if isinstance(a.get("rtf"), (int, float)) and a["rtf"] > 0]
        base.update({
            "iteracoes": r.get("iteracoes"),
            "duracao_real_s": r.get("duracao_real_s"),
            "amostras_n": len(am),
            "rtf_ini": rtf[0] if rtf else None,
            "rtf_fim": rtf[-1] if rtf else None,
        })
    elif cena == "SILENCIO":
        rp = r.get("reps", [])
        base.update({
            "alucinacoes": r.get("alucinacoes"),
            "n_palavras": [x.get("n_palavras") for x in rp],
        })
    return base


COLS = ["run_id", "rep", "cena", "run_status", "backend_pedido",
        "effective_backend_kind", "sessoes_ok", "sessoes_falha",
        "pss_s1_kib", "pss_s10_kib", "pss_s20_kib", "pss_delta_s20_s1_kib",
        "fds_max", "fds_delta", "threads_max", "passos_n", "passos_falha",
        "fallbacks", "cenario", "rota", "modo", "comportamento", "escrita_ok",
        "fallback", "tombstone", "status_ui", "fases_n", "falhas",
        "iteracoes", "duracao_real_s", "amostras_n", "rtf_ini", "rtf_fim",
        "alucinacoes", "n_palavras", "erro"]


def main() -> int:
    reps = coletar_reps()
    print("reps T05={}".format(len(reps)))
    BENCH.mkdir(parents=True, exist_ok=True)

    # ---- CSV principal (1 linha por rep) ----
    with open(BENCH / "BENCH-WHISPER-T05-ROBUSTEZ.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(reps, key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
            lp = linha_principal(r)
            lp["n_palavras"] = json.dumps(lp.get("n_palavras"), ensure_ascii=False) if lp.get("n_palavras") else ""
            w.writerow(lp)

    # ---- CSV das 20 sessões (curva PSS/FD/threads/órfãos) ----
    with open(BENCH / "BENCH-WHISPER-T05-SESSOES.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "rep", "sessao", "rota", "run_status", "t_load_ms",
                    "t_transcribe_ms", "stop_finalize_ms", "effective_backend_kind",
                    "pss_kib", "threads", "fds", "temp_fim_c", "texto_chars"])
        for r in sorted(reps, key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
            if r.get("cena") != "SESSOES20":
                continue
            for s in r.get("sessoes", []):
                w.writerow([r.get("_run_id"), r.get("rep"), s.get("sessao"), s.get("rota"),
                            s.get("run_status"), s.get("t_load_ms"), s.get("t_transcribe_ms"),
                            s.get("stop_finalize_ms"), s.get("effective_backend_kind"),
                            s.get("pss_kib"), s.get("threads"), s.get("fds"),
                            s.get("temp_fim_c"), s.get("texto_chars")])

    # ---- CSV da série térmica ----
    with open(BENCH / "BENCH-WHISPER-T05-TERMICA.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "rep", "t_elapsed_s", "iter", "temp_bateria_c",
                    "thermal_status", "rtf", "t_load_ms", "t_transcribe_ms",
                    "pss_mb", "effective_backend_kind", "status"])
        for r in sorted(reps, key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
            if r.get("cena") != "TERMICA":
                continue
            for a in r.get("amostras_termicas", []):
                w.writerow([r.get("_run_id"), r.get("rep"), a.get("t_elapsed_s"), a.get("iter"),
                            a.get("temp_bateria_c"), a.get("thermal_status"), a.get("rtf"),
                            a.get("t_load_ms"), a.get("t_transcribe_ms"), a.get("pss_mb"),
                            a.get("effective_backend_kind"), (a.get("status") or "")[:80]])

    # ---- MD (agregado por célula; detalhe no CSV) ----
    L = ["# BENCH WHISPER T05 — robustez, ciclo de vida, estresse e silêncio (Whisper.cpp)",
         "",
         "> Gerado por `scripts/t05_analisar.py` a partir dos JSONs/JSONL/logcat "
         "(1 linha por célula = pior caso das reps; detalhe no `.csv`). "
         "Dado não medido = NAO_MEDIDO.",
         ""]
    L += ["## 1. Todas as reps (dado bruto)",
          "",
          "| run_id | rep | cena | status | detalhe |",
          "|---|---|---|---|---|"]
    for r in sorted(reps, key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        lp = linha_principal(r)
        c = lp["cena"]
        if c == "SESSOES20":
            det = "ok={} Δpss={} fdsΔ={}".format(lp.get("sessoes_ok"), fmt(lp.get("pss_delta_s20_s1_kib"), 0), lp.get("fds_delta"))
        elif c == "TRANSICAO":
            det = "falhas={} fallbacks={}".format(lp.get("passos_falha"), lp.get("fallbacks"))
        elif c == "NEGATIVO":
            det = "{} fb={} tomb={}".format(lp.get("cenario"), lp.get("fallback"), lp.get("tombstone"))
        elif c == "ESPACO":
            det = "{} esc_ok={}".format(lp.get("comportamento"), lp.get("escrita_ok"))
        elif c == "OOM":
            det = "falhas={}/{}".format(lp.get("falhas"), lp.get("fases_n"))
        elif c == "TERMICA":
            det = "rtf {}→{} em {}s".format(fmt(lp.get("rtf_ini")), fmt(lp.get("rtf_fim")), fmt(lp.get("duracao_real_s"), 0))
        elif c == "SILENCIO":
            reps_sil = r.get("reps", []) or []
            nv = sum(1 for x in reps_sil if palavras_modelo(x.get("texto_bruto")) > 0)
            det = "nao_vazio={}/{} (contrato; regex runner aluc={}) palavras={}".format(
                nv, len(reps_sil), lp.get("alucinacoes"), lp.get("n_palavras"))
        else:
            det = lp.get("erro", "")
        L.append("| {} | {} | {} | {} | {} |".format(
            lp["run_id"], lp["rep"], c, lp["run_status"], det))
    L += ["",
          "## 2. Curva das 20 sessões (SESSOES20)",
          "",
          "> PSS/FDs/threads por sessão em `BENCH-WHISPER-T05-SESSOES.csv`. "
          "Critério do Bloco 1: crescimento monotônico de PSS (> +50 MB líquidos "
          "após estabilização), FDs, threads ou órfãos abre ficha `DEF-WCPP-*`.",
          ""]
    for r in sorted([x for x in reps if x.get("cena") == "SESSOES20"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        ss = r.get("sessoes", [])
        pss = [s.get("pss_kib") for s in ss if isinstance(s.get("pss_kib"), (int, float)) and s["pss_kib"] > 0]
        # Leitura correta por rota (arquivo e vermelho têm patamares distintos;
        # o Δ s20-s1 global mistura os dois). Critério: monotônico por rota.
        for rota in ("ARQUIVO", "VERMELHO"):
            pr = [s.get("pss_kib") for s in ss if s.get("rota") == rota
                  and isinstance(s.get("pss_kib"), (int, float)) and s["pss_kib"] > 0]
            fr = [s.get("fds") for s in ss if s.get("rota") == rota
                  and isinstance(s.get("fds"), (int, float)) and s["fds"] >= 0]
            L.append("- `{}` r{} {}: n={} Δpss={} KiB ({}→{}) fdsΔ={} threads_max={}".format(
                r.get("_run_id"), r.get("rep"), rota, len(pr),
                fmt((pr[-1] - pr[0]) if len(pr) >= 2 else None, 0),
                fmt(pr[0] if pr else None, 0), fmt(pr[-1] if pr else None, 0),
                fmt((fr[-1] - fr[0]) if len(fr) >= 2 else None, 0),
                max([s.get("threads") for s in ss if s.get("rota") == rota
                     and isinstance(s.get("threads"), (int, float))] or [None])))
        L.append("- `{}` r{}: GLOBAL n={} Δpss_s20_s1={} KiB fdsΔ={} threads_max={} (mistura rotas; ler por rota acima)".format(
            r.get("_run_id"), r.get("rep"), len(ss),
            fmt((pss[-1] - pss[0]) if len(pss) >= 2 else None, 0),
            fmt(linha_principal(r).get("fds_delta"), 0),
            linha_principal(r).get("threads_max")))
    L += ["",
          "## 3. Transições (TRANSICAO)",
          "",
          "| run_id | passo | modelo | bk_ped | bk_ef | bk_ok | status | marcador? | queda_pss_pós_release |",
          "|---|---|---|---:|---:|---|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "TRANSICAO"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        for p in r.get("passos", []):
            L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                r.get("_run_id"), p.get("passo"), p.get("modelo"), p.get("backend_pedido"),
                p.get("effective_backend_kind"), p.get("backend_ok"), p.get("run_status"),
                p.get("marcador_presente", ""), p.get("pss_queda_kib", "")))
    L += ["",
          "## 4. Modelos sabotados (NEGATIVO)",
          "",
          "| run_id | cenário | rota | bk | status_ui | fallback? | tombstone | restaura_confere |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "NEGATIVO"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r.get("_run_id"), r.get("cenario"), r.get("rota"), r.get("backend_pedido"),
            (r.get("status_ui") or "")[:60], r.get("fallback"), r.get("tombstone"),
            (r.get("_restauracao_modelo") or {}).get("confere", "")))
    L += ["",
          "## 5. Erro de escrita (ESPACO)",
          "",
          "| run_id | modo | rota | comportamento | escrita_ok | status_ui |",
          "|---|---|---|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "ESPACO"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        L.append("| {} | {} | {} | {} | {} | {} |".format(
            r.get("_run_id"), r.get("modo"), r.get("rota"), r.get("comportamento"),
            (r.get("sonda_escrita") or {}).get("escrita_ok"), (r.get("status_ui") or "")[:60]))
    L += ["",
          "## 6. OOM v3Turbo (OOM)",
          "",
          "| run_id | fase | status | bk_ef | pss_antes | pss_pico | pss_pós_release |",
          "|---|---|---|---|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "OOM"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        for fj in r.get("fases", []):
            L.append("| {} | {} | {} | {} | {} | {} | {} |".format(
                r.get("_run_id"), fj.get("fase"), fj.get("run_status"),
                fj.get("effective_backend_kind"),
                (fj.get("mem_antes_load") or {}).get("pss_kib", ""),
                (fj.get("mem_pico") or {}).get("pss_kib", ""),
                (fj.get("mem_pos_release") or {}).get("pss_kib", "")))
    L += ["",
          "## 7. Corrida térmica (TERMICA — série em `BENCH-WHISPER-T05-TERMICA.csv`)",
          "",
          "| run_id | iters | dur_real_s | rtf_ini | rtf_fim | degradação? |",
          "|---|---|---:|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "TERMICA"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        lp = linha_principal(r)
        deg = ""
        if lp.get("rtf_ini") and lp.get("rtf_fim"):
            deg = "SIM" if lp["rtf_fim"] > lp["rtf_ini"] * 1.2 else "não"
        L.append("| {} | {} | {} | {} | {} | {} |".format(
            r.get("_run_id"), lp.get("iteracoes"), fmt(lp.get("duracao_real_s"), 0),
            fmt(lp.get("rtf_ini")), fmt(lp.get("rtf_fim")), deg))
    L += ["",
          "## 8. Silêncio (SILENCIO — contrato: ref vazia; qualquer palavra do modelo = ALUCINACAO)",
          "",
          "| run_id | rep_int | modelo | bk | palavras | chars | regex_runner | contrato | status |",
          "|---|---|---|---|---:|---:|---|---|---|"]
    for r in sorted([x for x in reps if x.get("cena") == "SILENCIO"],
                    key=lambda x: (str(x.get("_run_id")), x.get("rep") or 0)):
        for x in r.get("reps", []):
            pm = palavras_modelo(x.get("texto_bruto"))
            contrato = "ALUCINACAO" if pm > 0 else "SILENCIO_LIMPO"
            L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                r.get("_run_id"), x.get("rep_interna"), r.get("modelo"),
                r.get("backend_pedido"), x.get("n_palavras"), x.get("n_chars"),
                x.get("alucinacao"), contrato, (x.get("status") or "")[:60]))
    (BENCH / "BENCH-WHISPER-T05-ROBUSTEZ.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- checks ----
    n_json = sum(1 for d in sorted(CELULAS_DIR.iterdir()) if d.is_dir() and d.name != "00-prevoo"
                 and not d.name.endswith("-pcm-desvio")
                 for _ in d.glob("*.json")
                 if not _.name.endswith("__parcial.json") and _.name != "celula.json"
                 and "__passo" not in _.name and _.name != "serie_termica_host.json")
    assert n_json == len(reps), "JSONs no disco ({}) != reps analisados ({})".format(n_json, len(reps))
    print("checks OK: {} reps".format(len(reps)))
    (EVID / "tabelas-resumo.md").write_text(
        "# T05 — tabelas-resumo geradas (não digitar à mão)\n\nreps={}\n".format(len(reps)),
        encoding="utf-8")
    print("BENCHs + tabelas-resumo escritos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
