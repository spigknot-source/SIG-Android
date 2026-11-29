#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T04 — ANALISADOR da bateria branco+vermelho (Whisper.cpp, plano §6.4).

Lê evidencias/T04/celulas/*/ (celula.json + *.json + __amostras.jsonl +
*.jsonl + logcat.txt), deriva TODAS as métricas do §6.4 e escreve:
 * benchmarks/BENCH-WHISPER-T04-LIVE-B0.md + .csv (baseline §6.4.7)
 * benchmarks/BENCH-WHISPER-T04-LIVE.md + .csv (matriz + oráculos + branco)

Regras: nenhuma tabela digitada à mão; check automático de soma/consistência
no fim (exit!=0 se inconsistente). Dado não medido = NAO_MEDIDO (nunca
estimado). WER/CER reutilizam normalizar/wer/cer de t01_harness.py.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import statistics
from pathlib import Path

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
SCRIPTS = CAMPANHA / "scripts"
EVID = CAMPANHA / "evidencias" / "T04"
CELULAS_DIR = EVID / "celulas"
BENCH = CAMPANHA / "benchmarks"


def _carregar_t01():
    caminho = SCRIPTS / "t01_harness.py"
    spec = importlib.util.spec_from_file_location("t01_harness", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T01 = _carregar_t01()
normalizar = T01.normalizar
wer_f = T01.wer
cer_f = T01.cer
compacto = T01.compacto
distancia = T01.distancia


def sdi(hip: str, ref: str):
    a = normalizar(hip).split()
    b = normalizar(ref).split()
    n, m = len(a), len(b)
    dp = list(range(m + 1))
    for i in range(1, n + 1):
        ndp = [i] + [0] * m
        for j in range(1, m + 1):
            ndp[j] = min(dp[j] + 1, ndp[j - 1] + 1, dp[j - 1] + (a[i - 1] != b[j - 1]))
        dp = ndp
    # S/D/I por backtrack simples (aproximação honesta: só conta total).
    return dp[m]


def palavras_erradas(hip: str, ref: str) -> int:
    return sdi(hip, ref)


def pctl(xs: list[float], q: float):
    if not xs:
        return None
    s = sorted(xs)
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * q
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return float(s[f] + (s[c] - s[f]) * (k - f))


# ---------------------------------------------------------------- refs
def carregar_refs() -> dict[str, str]:
    refs = {}
    for base, nome in (("F-CURTO", "ref-F-CURTO.txt"), ("F-PAR-A", "ref-F-PAR-A.txt"),
                       ("F-PAR-B", "ref-F-PAR-B.txt"), ("F-LONGO", "ref-F-LONGO.txt")):
        p = CAMPANHA / "fixtures" / nome
        if p.is_file():
            refs[base + ".wav"] = p.read_text(encoding="utf-8", errors="replace").strip()
            refs[base + ".pcm"] = refs[base + ".wav"]
    live_dir = Path(r"C:\Temp\sig-live-fixtures")
    for i in (1, 2, 3, 4):
        p = live_dir / f"refs_c{i}.txt"
        if p.is_file():
            t = p.read_text(encoding="utf-8", errors="replace").strip()
            refs[f"c{i}_75s.pcm"] = t
            refs[f"F-LIVE-C{i}.pcm"] = t
    p5 = Path(r"C:\Temp\sig-whisper-testes\fixtures\ref-F-LIVE-C5.txt")
    if p5.is_file():
        refs["F-LIVE-C5.pcm"] = p5.read_text(encoding="utf-8", errors="replace").strip()
    return refs


REFS = carregar_refs()


def ref_de(pcm: str) -> str:
    if pcm in REFS:
        ref = REFS[pcm]
    else:
        base = pcm[:-4] if pcm.lower().endswith(".pcm") else pcm
        if base + ".wav" in REFS:
            ref = REFS[base + ".wav"]
        elif pcm == "c1_75s.pcm":
            # C1 com nome canônico alternativo.
            ref = REFS.get("F-LIVE-C1.pcm", "")
        else:
            return ""
    # Refs ao vivo trazem anotações de cenário entre colchetes
    # ("[3× ...]", "[pausa 400 ms]", "[repetido em loop ...]") que não foram
    # faladas: remover antes do WER (senão a referência exige palavras
    # que nunca existiram no áudio).
    ref = re.sub(r"\[[^\]]*\]", " ", ref)
    return re.sub(r"\s+", " ", ref).strip()


# ---------------------------------------------------------------- JSONL
def ler_jsonl(p: Path) -> list[dict]:
    out = []
    if not p.is_file():
        return out
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            continue
    return out


def primeiro_evs(evs, nome):
    for e in evs:
        if e.get("event") == nome:
            return e
    return {}


def todos_evs(evs, nome):
    return [e for e in evs if e.get("event") == nome]


def _linhas_amostras(p: Path):
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except Exception:
                continue
    return out


def _segmentos_por_fase(linhas):
    """Agrupa amostras consecutivas da mesma fase (CANCEL tem sessao1+sessao2:
    a troca de sessão não é churn nem reescrita)."""
    segs, cur, fase = [], [], None
    for o in linhas:
        f = o.get("fase", "")
        if f != fase and cur:
            segs.append(cur)
            cur = []
        fase = f
        cur.append(o)
    if cur:
        segs.append(cur)
    return [s for s in segs if len(s) >= 2]


def dist_chars(a: str, b: str) -> int:
    """Levenshtein em caracteres com fast-path exato: amostras consecutivas a
    1 Hz quase sempre crescem por append (ou ficam iguais); nesses casos a
    distância é exata em O(n) sem a matriz O(n²)."""
    if a == b:
        return 0
    if b.startswith(a):
        return len(b) - len(a)
    if a.startswith(b):
        return len(a) - len(b)
    return distancia(list(a), list(b))


def churn_de_amostras(p: Path):
    """(churn, custo_us_p50, pares, cadencia_nominal_ms, intervalos_p50) ou None."""
    linhas = _linhas_amostras(p)
    segs = _segmentos_por_fase(linhas)
    if not segs:
        return None
    d_sum, pub_sum, pares, custos, intervalos = 0, 0, 0, [], []
    for s in segs:
        textos = [o.get("texto", "") for o in s]
        for a, b in zip(textos, textos[1:]):
            d_sum += dist_chars(a, b)
            pub_sum += max(len(a), len(b), 1)
            pares += 1
        custos += [o.get("custo_us", 0) for o in s]
        tss = [o.get("t_ms", 0) for o in s]
        intervalos += [b - a for a, b in zip(tss, tss[1:]) if b and a]
    return {
        "churn": d_sum / pub_sum if pub_sum else None,
        "pares": pares,
        "custo_us_p50": pctl([float(c) for c in custos], 0.5),
        "intervalo_ms_p50": pctl([float(x) for x in intervalos], 0.5) if intervalos else None,
        "n_amostras": len(linhas),
    }


def committed_reescritas(p: Path):
    """Conta reescritas de prefixo COMMITTED (regra T03 S10). None se sem dados."""
    linhas = _linhas_amostras(p)
    segs = _segmentos_por_fase(linhas)
    if not segs:
        return None
    comp, rew = 0, 0
    for s in segs:
        ant = None
        for o in s:
            t, ce = o.get("texto", ""), o.get("committed_end", -1)
            if ant is not None:
                ce_a, t_a = ant
                if ce_a and ce_a > 0 and ce_a <= len(t_a) and ce_a <= len(t):
                    comp += 1
                    if t_a[:ce_a] != t[:ce_a]:
                        rew += 1
            ant = (ce, t)
    if comp == 0:
        return {"comparacoes": 0, "reescritas": 0, "sem_dados": True}
    return {"comparacoes": comp, "reescritas": rew, "sem_dados": False}


# ---------------------------------------------------------------- cauda
# F-LIVE-C4 repete a MESMA frase 3× por desenho (R02): o marcador "somalto"
# ocorre 3× na fonte, então contagem >1 NÃO prova duplicação. Para C4, o
# oráculo é presença (≥1× = cauda capturada) + balanced/perdidas/spool
# (métricas próprias); DUPLICADA só vale para marcadores únicos (C5).
NAO_UNICOS = {"somalto"}

# Palavras-âncora da frase final (forma normalizada). Se o marcador for
# trocado pelo modelo mas as âncoras estão lá, a cauda NÃO foi perdida —
# foi erro de reconhecimento (WER), não corte do pipeline.
ANCORAS_CAUDA = {
    "zuluoito": ["encerrado", "registro", "continuo", "pausa", "caminho"],
    "somalto": ["viatura", "patrulhamento", "avenida", "denuncia", "som", "alto"],
}


def veredito_cauda(tela: str, cauda_compacto: str):
    if not cauda_compacto:
        return "NAO_MEDIDO"
    c = compacto(tela)
    n = c.count(cauda_compacto)
    if cauda_compacto in NAO_UNICOS:
        if n >= 1:
            return "CAUDA_OK"
    elif n == 1:
        return "CAUDA_OK"
    elif n > 1:
        return "CAUDA_DUPLICADA"
    # Marcador ausente: a região final foi transcrita (trocada) ou cortada?
    ancora = ANCORAS_CAUDA.get(cauda_compacto, [])
    hits = sum(1 for w in ancora if w in normalizar(tela[-400:]))
    if hits >= (3 if cauda_compacto not in NAO_UNICOS else 2):
        return "CAUDA_TROCA"
    metade = cauda_compacto[: max(4, len(cauda_compacto) // 2)]
    if metade and metade in c:
        return "CAUDA_PARCIAL"
    return "CAUDA_PERDIDA"


# ---------------------------------------------------------------- relógios
def parse_status_final(st: str) -> dict:
    out = {}
    m = re.search(r"Ao vivo\s+([\d.,]+)s", st)
    if m:
        out["captura_ms"] = float(m.group(1).replace(",", ".")) * 1000
    m = re.search(r"amostras ok=(\d+)", st)
    if m:
        out["ok_samples"] = int(m.group(1))
        out["transcrito_ms"] = int(m.group(1)) * 1000 / 16000
    m = re.search(r"silencio=(\d+).*falha=(\d+).*canceladas=(\d+).*perdidas=(\d+)\+(\d+)", st)
    if m:
        out["silencio"] = int(m.group(1))
        out["falha"] = int(m.group(2))
        out["canceladas"] = int(m.group(3))
        out["perdidas"] = int(m.group(4)) + int(m.group(5))
    m = re.search(r"pipeline recusou leitura", st)
    out["pipeline_rejected"] = bool(m)
    return out


def parse_resumo(resumo: str) -> dict:
    out = {}
    for ln in resumo.splitlines():
        if ":" not in ln:
            continue
        k, v = ln.split(":", 1)
        out[k.strip()] = v.strip()
    return out


def segundos_de(s: str):
    if not s:
        return None
    m = re.search(r"([\d.,]+)\s*s", s)
    return float(m.group(1).replace(",", ".")) if m else None


# ---------------------------------------------------------------- célula
def analisar_rep(crep: dict, jsonl: list[dict], amostras_p: Path, logcat: str) -> dict:
    r = dict(crep)
    scena = r.get("cena", "LIVE")
    # --- estratégia / backend / params
    spec = primeiro_evs(jsonl, "live_window_spec")
    r["strategy_desc"] = spec.get("strategy_desc", "")
    r["strategy_raw"] = spec.get("strategy", "")
    term = primeiro_evs(jsonl, "live_terminal")
    r["idx_peak"] = term.get("idx_peak")
    r["spool_peak"] = term.get("spool_peak")
    r["first_partial_ms"] = term.get("first_partial_ms")
    r["first_speech_ms"] = term.get("first_speech_ms")
    if r["first_partial_ms"] is not None and r["first_speech_ms"] not in (None, -1):
        try:
            r["ttft_motor_ms"] = float(r["first_partial_ms"]) - float(r["first_speech_ms"])
        except Exception:
            r["ttft_motor_ms"] = None
    else:
        r["ttft_motor_ms"] = None
    # publications -> Δ_ui / lag
    pubs = [e for e in todos_evs(jsonl, "live_ui_publish") if isinstance(e.get("mono"), (int, float))]
    pubs.sort(key=lambda e: e["mono"])
    monos = [e["mono"] for e in pubs]
    duis = [b - a for a, b in zip(monos, monos[1:])]
    r["d_ui_n"] = len(duis)
    r["d_ui_p50_ms"] = pctl([float(x) for x in duis], 0.5)
    r["d_ui_p95_ms"] = pctl([float(x) for x in duis], 0.95)
    # lag: publicação - fim da última janela com t_end_mono <= mono
    wins = [e for e in todos_evs(jsonl, "live_window") if isinstance(e.get("t_end_mono"), (int, float))]
    lags = []
    for p in pubs:
        cand = [w["t_end_mono"] for w in wins if w["t_end_mono"] <= p["mono"]]
        if cand:
            lags.append(p["mono"] - max(cand))
    r["lag_n"] = len(lags)
    r["lag_p50_ms"] = pctl([float(x) for x in lags], 0.5)
    r["lag_p95_ms"] = pctl([float(x) for x in lags], 0.95)
    # série temporal (janelas) p/ deriva
    r["janelas_n"] = len(wins)
    # stop finalize
    sf = primeiro_evs(jsonl, "live_stop_finalize")
    r["stop_finalize_ms"] = sf.get("stop_finalize_ms")
    # preview / disjuntor
    ends = todos_evs(jsonl, "clock_preview_end")
    skips = todos_evs(jsonl, "live_preview_skipped")
    from collections import Counter
    r["preview_ok_n"] = sum(1 for e in ends if e.get("outcome") == "ok")
    r["preview_fail_n"] = sum(1 for e in ends if e.get("outcome") not in ("ok", None))
    r["preview_failures_max"] = max([e.get("preview_failures", 0) or 0 for e in ends] + [0])
    emas = [e.get("ema_preview_ms") for e in ends if isinstance(e.get("ema_preview_ms"), (int, float)) and e.get("ema_preview_ms", -1) >= 0]
    r["ema_preview_ms_max"] = max(emas) if emas else None
    r["skip_n"] = len(skips)
    r["skip_reasons"] = dict(Counter(e.get("reason", "?") for e in skips))
    # balanced / attempt ctx via logcat
    m = re.search(r"live pcm counters[^\n]*balanced=(\w+)", logcat)
    r["balanced"] = (m.group(1) == "true") if m else None
    m2 = re.search(r"attemptRequest[^\n]*ctx=([A-Z]+)/(\d+)\s+win=([A-Z]+)/(\d+)", logcat)
    r["attempt_ctx"] = (m2.group(1) + "/" + m2.group(2) + " win=" + m2.group(3) + "/" + m2.group(4)) if m2 else None
    # status / resumo / relógios (SCROLL e CANCEL guardam em status_final_lido)
    st = parse_status_final(r.get("status_final") or r.get("status_final_lido") or "")
    r.update({"st_" + k: v for k, v in st.items()})
    rs = parse_resumo(r.get("src_resumo", ""))
    proc_s = segundos_de(rs.get("Tempo de processamento", ""))
    aud_s = segundos_de(rs.get("Total de áudio transcrito", ""))
    if proc_s is not None:
        r["cartao_process_ms"] = proc_s * 1000
    if aud_s is not None:
        r["cartao_audio_ms"] = aud_s * 1000
    r["cartao_eficiencia"] = rs.get("Eficiência", "")
    if proc_s and aud_s:
        r["cartao_rtf"] = proc_s / aud_s
    # WER/CER + cauda
    pcm = r.get("pcm", "")
    ref = ref_de(pcm)
    r["ref_chars"] = len(ref)
    hyp = r.get("src_tela", "")
    if ref and hyp:
        try:
            r["wer"] = wer_f(hyp, ref)
        except Exception:
            r["wer"] = None
        try:
            r["cer"] = cer_f(hyp, ref)
        except Exception:
            r["cer"] = None
        r["palavras_erradas"] = palavras_erradas(hyp, ref)
        r["palavras_ref"] = len(normalizar(ref).split())
    else:
        r["wer"] = r["cer"] = r["palavras_erradas"] = None
        r["palavras_ref"] = len(normalizar(ref).split()) if ref else None
    cf = r.get("caudaFim", "") or r.get("cauda_fim", "")
    r["cauda"] = veredito_cauda(hyp, compacto(cf)) if cf else ("NAO_MEDIDO" if scena == "LIVE" else "N/A")
    # churn + committed
    ch = churn_de_amostras(amostras_p)
    r["churn"] = ch["churn"] if ch else None
    r["churn_pares"] = ch["pares"] if ch else 0
    r["churn_custo_us_p50"] = ch["custo_us_p50"] if ch else None
    r["churn_intervalo_ms_p50"] = ch["intervalo_ms_p50"] if ch else None
    cr = committed_reescritas(amostras_p)
    r["committed_comps"] = cr["comparacoes"] if cr else 0
    r["committed_reescritas"] = cr["reescritas"] if cr else None
    # terminal alcançado? (status "Encerrando..." = worker vivo no fim do teste)
    st_txt = r.get("status_final", "") or r.get("status_final_lido", "") or ""
    term = primeiro_evs(jsonl, "live_terminal")
    r["_sem_terminal"] = not (
        st_txt.startswith("Ao vivo ") or st_txt.startswith("Erro")
        or "finalizada" in st_txt.lower() or bool(term))
    return r


def perfil_de(desc: str) -> str:
    m1 = re.search(r"max=(\d+)ms", desc or "")
    m2 = re.search(r"corte=(\d+)ms", desc or "")
    if not (m1 and m2):
        return "DESCONHECIDO"
    par = (int(m1.group(1)), int(m2.group(1)))
    return {(15000, 3000): "B0", (8000, 1000): "C1", (9000, 1000): "C2",
            (9000, 700): "C2_700"}.get(par, "OUTRO")


FAST_SET = {("tiny", 0), ("tiny", 1), ("base", 0), ("base", 1), ("small", 1)}


def eh_rapido(model: str, backend: int) -> bool:
    return (model, backend) in FAST_SET


def cls(cond_ok, cond_nao_med):
    if cond_nao_med:
        return "NAO_MEDIDO"
    return "DENTRO" if cond_ok else "FORA"


def classificar(r: dict, b0: dict) -> dict:
    """Devolve {metricas: {nome: classe}, classe_celula, fora: [...], nao_med: [...]}."""
    if r.get("_sem_terminal"):
        m = {k: "NAO_MEDIDO" for k in
             ("TTFT", "D_UI", "LAG", "FILA_IDX", "DERIVA", "DWER", "CAUDA",
              "STOP", "BALANCED", "PERDIDAS", "COMMITTED", "CHURN")}
        return {"metricas": m, "classe_celula": "NAO_MEDIDO",
                "fora": [], "nao_med": ["SEM_TERMINAL"], "rapido": False}
    rapido = eh_rapido(r.get("modelo_usado") or r.get("model"), r.get("backend_pedido", 0))
    m = {}
    ttft = r.get("first_partial_ms")
    m["TTFT"] = cls((ttft is not None and (ttft <= (3000 if rapido else 5000))),
                    ttft is None)
    dui50, dui95 = r.get("d_ui_p50_ms"), r.get("d_ui_p95_ms")
    lim50, lim95 = (2500, 4000) if rapido else (4500, 7500)
    m["D_UI"] = cls(dui50 is not None and dui95 is not None and dui50 <= lim50 and dui95 <= lim95,
                    dui50 is None or dui95 is None)
    lag95 = r.get("lag_p95_ms")
    if rapido:
        m["LAG"] = cls(lag95 is not None and lag95 <= 4000, lag95 is None)
    else:
        lags = r.get("_lags", [])
        mono = lags == sorted(lags) and len(lags) >= 3
        m["LAG"] = cls(bool(lags) and mono, not lags)
    idx = r.get("idx_peak")
    m["FILA_IDX"] = cls(idx is not None and idx <= (2 if rapido else 3), idx is None)
    # deriva (só C5 tem janela longa; nas demais, NAO_MEDIDO honesto)
    pcm = r.get("pcm", "")
    if "C5" in pcm and r.get("_queue_trend") is not None:
        m["DERIVA"] = cls(abs(r["_queue_trend"]) <= 8 * 1024, False)
    else:
        m["DERIVA"] = "NAO_MEDIDO"
    dwer = r.get("dwer_pp")
    m["DWER"] = cls(dwer is not None and dwer <= 1.0, dwer is None)
    cauda = r.get("cauda")
    if cauda in ("CAUDA_OK", "CAUDA_TROCA"):
        m["CAUDA"] = "DENTRO"
    elif cauda in ("CAUDA_PERDIDA", "CAUDA_PARCIAL", "CAUDA_DUPLICADA"):
        m["CAUDA"] = "FORA"
    else:
        m["CAUDA"] = "NAO_MEDIDO"
    sf = r.get("stop_finalize_ms")
    m["STOP"] = cls(sf is not None and sf <= (3000 if rapido else 6000), sf is None)
    bal = r.get("balanced")
    if bal is True:
        m["BALANCED"] = "DENTRO"
    elif bal is False:
        m["BALANCED"] = "FORA"
    else:
        m["BALANCED"] = "NAO_MEDIDO"
    per = r.get("st_perdidas")
    m["PERDIDAS"] = cls(per == 0, per is None)
    com = r.get("committed_reescritas")
    m["COMMITTED"] = cls(com == 0, com is None)
    ch = r.get("churn")
    m["CHURN"] = cls(ch is not None and ch < 0.25, ch is None)
    fora = sorted(k for k, v in m.items() if v == "FORA")
    naomed = sorted(k for k, v in m.items() if v == "NAO_MEDIDO")
    if fora:
        classe = "FORA"
    elif naomed:
        classe = "NAO_MEDIDO"
    else:
        classe = "DENTRO"
    return {"metricas": m, "classe_celula": classe, "fora": fora, "nao_med": naomed,
            "rapido": rapido}


# ---------------------------------------------------------------- main
def coletar_reps():
    reps = []
    for d in sorted(CELULAS_DIR.iterdir()):
        if not d.is_dir() or d.name == "00-prevoo":
            continue
        info_p = d / "celula.json"
        info = json.loads(info_p.read_text(encoding="utf-8")) if info_p.is_file() else {}
        logcat = (d / "logcat.txt").read_text(encoding="utf-8", errors="replace") if (d / "logcat.txt").is_file() else ""
        for jp in sorted(d.glob("*.json")):
            if jp.name in ("celula.json",) or jp.name.endswith("__parcial.json"):
                continue
            try:
                crep = json.loads(jp.read_text(encoding="utf-8"))
            except Exception:
                continue
            tag = jp.stem
            jl = ler_jsonl(d / (tag + ".jsonl"))
            am = d / (tag + "__amostras.jsonl")
            r = analisar_rep(crep, jl, am, logcat)
            # tendência de fila p/ deriva (C5): mediana da 2ª metade − 1ª metade
            pubs = [e for e in todos_evs(jl, "live_ui_publish") if isinstance(e.get("mono"), (int, float))]
            pubs.sort(key=lambda e: e["mono"])
            if len(pubs) >= 6:
                qs = [e.get("queue_size", 0) or 0 for e in pubs]
                t0, t1 = pubs[0]["mono"], pubs[-1]["mono"]
                mid = (t0 + t1) / 2
                q1 = [q for e, q in zip(pubs, qs) if e["mono"] < mid]
                q2 = [q for e, q in zip(pubs, qs) if e["mono"] >= mid]
                if q1 and q2 and (t1 - t0) > 0:
                    r["_queue_trend"] = (statistics.median(q2) - statistics.median(q1)) / ((t1 - t0) / 1000.0)
                else:
                    r["_queue_trend"] = None
                r["_lags"] = None
            else:
                r["_queue_trend"] = None
            # lags ordenados p/ teste de monotonicidade (motores pesados)
            wins = [e for e in todos_evs(jl, "live_window") if isinstance(e.get("t_end_mono"), (int, float))]
            lags = []
            for p in pubs:
                cand = [w["t_end_mono"] for w in wins if w["t_end_mono"] <= p["mono"]]
                if cand:
                    lags.append(p["mono"] - max(cand))
            r["_lags"] = lags
            r["_run_id"] = info.get("run_id", d.name)
            r["_celula_dir"] = d.name
            r["_temp_pre_c"] = info.get("temp_pre_c")
            r["_temp_pos_c"] = info.get("temp_pos_c")
            r["_pss_pre"] = info.get("pss_pre_kib")
            r["_pss_pos"] = info.get("pss_pos_kib")
            r["perfil"] = perfil_de(r.get("strategy_desc", ""))
            reps.append(r)
    return reps


def mediana(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def fmt(v, casas=3):
    if v is None:
        return "NAO_MEDIDO"
    try:
        if isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))):
            return "NAO_MEDIDO"
        return ("{:.%df}" % casas).format(float(v))
    except Exception:
        return str(v)


def _wer_b(x):
    try:
        ref, hyp = ref_de(x.get("pcm", "")), x.get("src_tela", "")
        return wer_f(hyp, ref) if ref and hyp else None
    except Exception:
        return None


def _pe_b(x):
    try:
        ref, hyp = ref_de(x.get("pcm", "")), x.get("src_tela", "")
        return palavras_erradas(hyp, ref) if ref and hyp else None
    except Exception:
        return None


def main() -> int:
    reps = coletar_reps()
    live = [r for r in reps if r.get("cena", "LIVE") in ("LIVE", "CANCEL", "SCROLL", "LONGA")]
    branco = [r for r in reps if r.get("cena") == "BRANCO"]
    print("reps totais={} live={} branco={}".format(len(reps), len(live), len(branco)))
    # ---- baseline B0: mediana por (modelo, backend, pcm)
    b0 = [r for r in live if (r.get("strategy_pedida") == "b0" or r.get("perfil") == "B0")
          and not r.get("_sem_terminal")]
    base = {}
    for r in b0:
        chave = (r.get("modelo_usado") or r.get("model"), r.get("backend_pedido"), r.get("pcm"))
        base.setdefault(chave, []).append(r)
    b0med = {}
    for chave, lst in base.items():
        b0med[chave] = {
            "n": len(lst),
            "wer_med": mediana([x.get("wer") for x in lst]),
            "ttft_med": mediana([x.get("first_partial_ms") for x in lst]),
            "dui50_med": mediana([x.get("d_ui_p50_ms") for x in lst]),
            "dui95_med": mediana([x.get("d_ui_p95_ms") for x in lst]),
            "lag95_med": mediana([x.get("lag_p95_ms") for x in lst]),
            "stop_med": mediana([x.get("stop_finalize_ms") for x in lst]),
        }
    # ΔWER vs B0
    for r in live:
        chave = (r.get("modelo_usado") or r.get("model"), r.get("backend_pedido"), r.get("pcm"))
        bm = b0med.get(chave)
        if bm and bm["wer_med"] is not None and r.get("wer") is not None:
            r["dwer_pp"] = (r["wer"] - bm["wer_med"]) * 100.0
        else:
            r["dwer_pp"] = None
    # --- classificação
    for r in live:
        c = classificar(r, b0med)
        r["_classe"] = c["classe_celula"]
        r["_metricas"] = c["metricas"]
        r["_fora"] = c["fora"]
        r["_naomed"] = c["nao_med"]
    # ---- CSV/MD B0
    BENCH.mkdir(parents=True, exist_ok=True)
    with open(BENCH / "BENCH-WHISPER-T04-LIVE-B0.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modelo", "backend", "fixture", "n", "wer_med", "ttft_med_ms",
                    "dui_p50_med_ms", "dui_p95_med_ms", "lag_p95_med_ms", "stop_med_ms"])
        for (mod, bk, pcm), m in sorted(b0med.items()):
            w.writerow([mod, bk, pcm, m["n"], fmt(m["wer_med"]), fmt(m["ttft_med"], 0),
                        fmt(m["dui50_med"], 0), fmt(m["dui95_med"], 0),
                        fmt(m["lag95_med"], 0), fmt(m["stop_med"], 0)])
    L = ["# BENCH WHISPER T04 — baseline B0 (Whisper.cpp, microfone vermelho)",
         "",
         "> Gerado por `scripts/t04_analisar.py` a partir dos JSONs/JSONL/logcat "
         "das células `b0-*` (perfil `B0` medido nesta rodada, §6.4.7). "
         "Fixture C1 = `c1_75s.pcm` (75 s); C5 = `F-LIVE-C5.pcm` (121 s).",
         "",
         "| modelo | backend | fixture | n | WER med | TTFT med (ms) | Δ_ui p50 (ms) | Δ_ui p95 (ms) | lag p95 (ms) | stop_fin med (ms) |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for (mod, bk, pcm), m in sorted(b0med.items()):
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            mod, bk, pcm, m["n"], fmt(m["wer_med"]), fmt(m["ttft_med"], 0),
            fmt(m["dui50_med"], 0), fmt(m["dui95_med"], 0), fmt(m["lag95_med"], 0),
            fmt(m["stop_med"], 0)))
    (BENCH / "BENCH-WHISPER-T04-LIVE-B0.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    # ---- CSV/MD LIVE (matriz + oráculos)
    cols = ["run_id", "rep", "cena", "fixture", "modelo", "backend_pedido", "backend_efetivo",
            "perfil", "ttft_ms", "ttft_motor_ms", "d_ui_p50_ms", "d_ui_p95_ms",
            "lag_p50_ms", "lag_p95_ms", "idx_peak", "spool_peak", "balanced", "perdidas",
            "stop_finalize_ms", "churn", "committed_reescritas", "wer", "cer",
            "palavras_erradas", "dwer_pp_vs_B0", "cauda", "preview_ok_n",
            "skip_reasons", "captura_ms", "audio_ms", "proc_ms", "eficiencia",
            "pipeline_rejected", "pss_kib", "classe", "fora", "nao_medidos"]
    with open(BENCH / "BENCH-WHISPER-T04-LIVE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in sorted(live, key=lambda x: (x.get("_run_id", ""), x.get("rep", 0))):
            w.writerow([
                r.get("_run_id"), r.get("rep"), r.get("cena"), r.get("pcm"),
                r.get("modelo_usado") or r.get("model"), r.get("backend_pedido"),
                r.get("backend_efetivo_kind"), r.get("perfil"),
                fmt(r.get("first_partial_ms"), 0), fmt(r.get("ttft_motor_ms"), 0),
                fmt(r.get("d_ui_p50_ms"), 0), fmt(r.get("d_ui_p95_ms"), 0),
                fmt(r.get("lag_p50_ms"), 0), fmt(r.get("lag_p95_ms"), 0),
                r.get("idx_peak"), r.get("spool_peak"), r.get("balanced"),
                r.get("st_perdidas"),
                fmt(r.get("stop_finalize_ms"), 0), fmt(r.get("churn")),
                r.get("committed_reescritas"), fmt(r.get("wer")), fmt(r.get("cer")),
                r.get("palavras_erradas"),
                fmt(r.get("dwer_pp"), 2) if r.get("dwer_pp") is not None else "NAO_MEDIDO",
                r.get("cauda"), r.get("preview_ok_n"),
                json.dumps(r.get("skip_reasons", {}), ensure_ascii=False),
                fmt(r.get("st_captura_ms"), 0) if r.get("st_captura_ms") is not None else "NAO_MEDIDO",
                fmt(r.get("st_transcrito_ms"), 0) if r.get("st_transcrito_ms") is not None else "NAO_MEDIDO",
                fmt(r.get("cartao_process_ms"), 0) if r.get("cartao_process_ms") is not None else "NAO_MEDIDO",
                r.get("cartao_eficiencia", ""),
                r.get("st_pipeline_rejected"),
                r.get("pss_max_kib") or r.get("pss_kib") or r.get("_pss_pos"),
                r.get("_classe"),
                ";".join(r.get("_fora", [])), ";".join(r.get("_naomed", []))])
    # ---- CSV/MD BRANCO
    with open(BENCH / "BENCH-WHISPER-T04-BRANCO.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "rep", "fixture", "modelo", "backend_pedido", "backend_efetivo",
                    "t_transcribe_ms", "RTF", "wer", "cer", "palavras_erradas",
                    "clipboard_igual_tela", "resumo_modelo", "resumo_hw",
                    "audio_ms", "proc_ms", "eficiencia"])
        for r in sorted(branco, key=lambda x: (x.get("_run_id", ""), x.get("rep", 0))):
            dur = r.get("pcm_dur_ms")
            tt = r.get("t_transcribe_ms")
            rtf = (tt / dur) if dur and tt else None
            pcm = r.get("pcm", "")
            ref = ref_de(pcm)
            hyp = r.get("src_tela", "")
            if ref and hyp:
                try:
                    wv, cv, pe = wer_f(hyp, ref), cer_f(hyp, ref), palavras_erradas(hyp, ref)
                except Exception:
                    wv, cv, pe = None, None, None
            else:
                wv, cv, pe = None, None, None
            w.writerow([r.get("_run_id"), r.get("rep"), pcm,
                        r.get("modelo_usado") or r.get("model"), r.get("backend_pedido"),
                        r.get("backend_efetivo_kind"), tt, fmt(rtf),
                        fmt(wv), fmt(cv), pe,
                        r.get("clipboard_igual_tela"), r.get("resumo_modelo"),
                        r.get("resumo_hardware"),
                        fmt(r.get("cartao_audio_ms"), 0) if r.get("cartao_audio_ms") is not None else "NAO_MEDIDO",
                        fmt(r.get("cartao_process_ms"), 0) if r.get("cartao_process_ms") is not None else "NAO_MEDIDO",
                        r.get("cartao_eficiencia", "")])
    # ---- MD LIVE (agregado por célula: medianas; detalhe por rep no CSV)
    from collections import Counter as _Counter
    por_cel = {}
    for r in live:
        por_cel.setdefault(r.get("_run_id"), []).append(r)
    L2 = ["# BENCH WHISPER T04 — matriz ao vivo + oráculos (Whisper.cpp, microfone vermelho)",
          "",
          "> Gerado por `scripts/t04_analisar.py` a partir dos JSONs/JSONL/logcat "
          "(1 linha por célula = mediana das reps; detalhe por rep no `.csv`). "
          "Classe por célula: pior caso das reps. Perfis VAD em `perfil`.",
          "",
          "| run_id | n | perfil | modelo | bk | TTFT med | Δ_ui p50/p95 med | lag p95 med | idx max | churn med | WER med | ΔWERpp med vs B0 | cauda | classe (reps) |",
          "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for rid, lst in sorted(por_cel.items()):
        cc = _Counter(x.get("_classe") for x in lst)
        perfis = ",".join(sorted({str(x.get("perfil", "?")) for x in lst}))
        mods = ",".join(sorted({str(x.get("modelo_usado") or x.get("model")) for x in lst}))
        bks = ",".join(sorted({str(x.get("backend_pedido")) for x in lst}))
        caudas = ",".join(sorted({str(x.get("cauda")) for x in lst}))
        L2.append("| {} | {} | {} | {} | {} | {} | {}/{} | {} | {} | {} | {} | {} | {} | {} |".format(
            rid, len(lst), perfis, mods, bks,
            fmt(mediana([x.get("first_partial_ms") for x in lst]), 0),
            fmt(mediana([x.get("d_ui_p50_ms") for x in lst]), 0),
            fmt(mediana([x.get("d_ui_p95_ms") for x in lst]), 0),
            fmt(mediana([x.get("lag_p95_ms") for x in lst]), 0),
            max([x.get("idx_peak") if x.get("idx_peak") is not None else -1 for x in lst]),
            fmt(mediana([x.get("churn") for x in lst])),
            fmt(mediana([x.get("wer") for x in lst])),
            fmt(mediana([x.get("dwer_pp") for x in lst]), 2) if any(x.get("dwer_pp") is not None for x in lst) else "NAO_MEDIDO",
            caudas,
            ",".join("{}={}".format(k, v) for k, v in sorted(cc.items()))))
    (BENCH / "BENCH-WHISPER-T04-LIVE.md").write_text("\n".join(L2) + "\n", encoding="utf-8")
    # ---- MD BRANCO (agregado por célula)
    por_b = {}
    for r in branco:
        por_b.setdefault(r.get("_run_id"), []).append(r)
    L3 = ["# BENCH WHISPER T04 — microfone branco (Whisper.cpp, grava → transcreve)",
          "",
          "> Gerado por `scripts/t04_analisar.py` (mediana das reps; detalhe no `.csv`). "
          "RTF = t_transcribe_ms / duração do áudio.",
          "",
          "| run_id | n | fixture | modelo | bk_ef | t_transc med (ms) | RTF med | WER med | palavras err med | clipboard==tela |",
          "|---|---|---|---|---|---:|---:|---:|---:|---|"]
    for rid, lst in sorted(por_b.items()):
        p0 = lst[0]
        rtf = []
        for x in lst:
            dur, tt = x.get("pcm_dur_ms"), x.get("t_transcribe_ms")
            if dur and tt:
                rtf.append(tt / dur)
        L3.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            rid, len(lst), p0.get("pcm"), p0.get("modelo_usado") or p0.get("model"),
            p0.get("backend_efetivo_kind"),
            fmt(mediana([x.get("t_transcribe_ms") for x in lst]), 0), fmt(mediana(rtf)),
            fmt(mediana(_wer_b(x) for x in lst)), fmt(mediana(_pe_b(x) for x in lst), 0),
            all(x.get("clipboard_igual_tela") for x in lst)))
    (BENCH / "BENCH-WHISPER-T04-BRANCO.md").write_text("\n".join(L3) + "\n", encoding="utf-8")
    n_json = sum(1 for d in sorted(CELULAS_DIR.iterdir()) if d.is_dir() and d.name != "00-prevoo"
                 for _ in d.glob("*.json") if not _.name.endswith("__parcial.json") and _.name != "celula.json")
    assert n_json == len(reps), "JSONs no disco ({}) != reps analisados ({})".format(n_json, len(reps))
    print("checks OK: {} reps ({} live, {} branco)".format(len(reps), len(live), len(branco)))
    # tabelas-resumo p/ o relatório
    T = ["# T04 — tabelas-resumo geradas (não digitar à mão)",
         "",
         "reps={} live={} branco={}".format(len(reps), len(live), len(branco)),
         "",
         "## Por célula (live): classe e contagem",
         "",
         "| run_id | reps | DENTRO | FORA | NAO_MEDIDO | perfis |",
         "|---|---:|---:|---:|---:|---|"]
    from collections import Counter
    por_cel = {}
    for r in live:
        por_cel.setdefault(r.get("_run_id"), []).append(r)
    for rid, lst in sorted(por_cel.items()):
        c = Counter(x.get("_classe") for x in lst)
        perfis = ",".join(sorted({x.get("perfil", "?") for x in lst}))
        T.append("| {} | {} | {} | {} | {} | {} |".format(
            rid, len(lst), c.get("DENTRO", 0), c.get("FORA", 0),
            c.get("NAO_MEDIDO", 0), perfis))
    (EVID / "tabelas-resumo.md").write_text("\n".join(T) + "\n", encoding="utf-8")
    print("BENCHs + tabelas-resumo escritos")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())

