#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T09: analisador da campanha (branco/vermelho/B0/paridade/texto/silencio).

Estilo t08_analisar.py: so le JSONs/JSONLs/CSVs/refs brutos, zero numero
digitado; exit 1 se qualquer check FAIL.

Entradas (evidencias/T09):
  00-prevoo/a2-perfil-padrao.json(.jsonl) + 00-prevoo-a2/ amostras
  02-branco/b2-*.json + art-lab/b2-*.jsonl + amostras
  03-b0/b3-*.json (+ jsonl/amostras)            [Bloco 3, strategy=b0]
  04-vermelho/b4-*.json (+ jsonl/amostras)      [Bloco 4, default]
  05-paridade/ ...                             [Bloco 5 (derivado + controle CPP)]
  06-oraculos/ ... 07-perfis/ ... 08-texto/ ... 09-silencio/ ... 10-sonda/
  t09-ledger.jsonl
Refs: fixtures/ref-F-CURTO.txt|ref-F-PAR-A.txt|ref-F-PAR-B.txt|
  ref-F-LONGO.txt|ref-F-SILENCIO.txt(vazio)|ref-F-LIVE-C5.txt +
  C:/Temp/sig-live-fixtures/refs_c{1,2,3,4}.txt
Baselines: benchmarks/BENCH-WHISPER-T04-LIVE.csv (ORT x CPP) e
  benchmarks/BENCH-WHISPER-T04-LIVE-B0.csv (contexto) +
  BENCH-WHISPER-T08-ORT-VELOCIDADE.csv (branco x arquivo T08).

Saidas (R1 — A.0 T09b, sem tocar nos brutos):
  benchmarks/BENCH-WHISPER-T09-BRANCO.{md,csv}
  benchmarks/BENCH-WHISPER-T09-LIVE-B0.{md,csv}
  benchmarks/BENCH-WHISPER-T09-LIVE.{md,csv} (corrigido: chunks htp/htp-cpu/cpu/rp + cauda TROCA)
  benchmarks/BENCH-WHISPER-T09-TEXTO.{md,csv}
  evidencias/T09/t09-checks-r1.txt (com check de integridade do relatorio T09)

Regras: rapidos = todas as rotas ORT NPU (incl. turbo NPU e turbo NPU->CPU)
+ ORT CPU tiny/base. Pesados = ORT CPU small/v3Turbo. Deltas "vs B0" contra
a B0 ORT medida nesta rodada (Bloco 3); cruzamento com B0 CPP (T04) e tabela
separada, informativa.
Uso: python docs/especialista/whisper/testes/scripts/t09_analisar.py [--bloco 02|03|...]
"""
import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

T = Path(__file__).resolve().parents[1]
EVID = T / "evidencias" / "T09"
LEDGER = EVID / "t09-ledger.jsonl"
OUT_CHECKS = EVID / "t09-checks-r1.txt"
REL_T09 = T / "relatorios" / "RELATORIO-WHISPER-TESTES-T09.md"
T04LIVE = T / "benchmarks" / "BENCH-WHISPER-T04-LIVE.csv"
T08CSV = T / "benchmarks" / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"

FILTRO_BLOCO = sys.argv[sys.argv.index("--bloco") + 1] if "--bloco" in sys.argv else ""

C = []


def ck(i, ok, d):
    C.append((i, bool(ok), str(d)))
    return bool(ok)


# ------------------------------------------------- norm/wer/cer (copia t08)
U = "zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split()
DD = {2: "vinte", 3: "trinta", 4: "quarenta", 5: "cinquenta", 6: "sessenta", 7: "setenta", 8: "oitenta", 9: "noventa"}
QQ = {1: "cento", 2: "duzentos", 3: "trezentos", 4: "quatrocentos", 5: "quinhentos", 6: "seiscentos", 7: "setecentos", 8: "oitocentos", 9: "novecentos"}


def num(n):
    return U[n] if n < 20 else (DD[n // 10] if n % 10 == 0 else DD[n // 10] + " e " + U[n % 10]) if n < 100 else ("cem" if n == 100 else QQ[n // 100] + ("" if n % 100 == 0 else " e " + num(n % 100)))


def norm(s):
    s = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()
    return re.sub(r"\d+", lambda m: num(int(m.group())) if int(m.group()) < 1000 else m.group(), s)


def lev(a, b):
    n, m = len(a), len(b)
    if not n:
        return m
    if not m:
        return n
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        cur = [i] + [0] * m
        ai = a[i - 1]
        for j in range(1, m + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ai != b[j - 1]))
        prev = cur
    return prev[m]


def wer(r, h):
    R, H = r.split(), h.split()
    e = lev(R, H)
    return (e / max(len(R), 1), e, len(R))


def cer(r, h):
    e = lev(r, h)
    return (e / max(len(r), 1), e, len(r))


def med(xs):
    xs = sorted(x for x in xs if x == x)
    n = len(xs)
    if not n:
        return float("nan")
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def f3(x):
    try:
        return "NAO_MEDIDO" if x != x else "%.3f" % x
    except Exception:
        return "NAO_MEDIDO"


# ------------------------------------------------- refs
REFS = {}
for nome, fx in (("ref-F-CURTO.txt", "CURTO"), ("ref-F-PAR-A.txt", "PAR-A"),
                 ("ref-F-PAR-B.txt", "PAR-B"), ("ref-F-LONGO.txt", "LONGO"),
                 ("ref-F-SILENCIO.txt", "SILENCIO"), ("ref-F-LIVE-C5.txt", "C5")):
    p = T / "fixtures" / nome
    if p.is_file():
        REFS[fx] = p.read_text(encoding="utf-8").strip()
for i in (1, 2, 3, 4):
    p = Path(r"C:\Temp\sig-live-fixtures") / ("refs_c%d.txt" % i)
    if p.is_file():
        REFS["C%d" % i] = p.read_text(encoding="utf-8").strip()
NREF = {k: norm(v) for k, v in REFS.items()}


def ref_para(pcm=None, fixture=None):
    """Ref de texto por nome de fixture/PCM."""
    s = (fixture or pcm or "").upper()
    if "PAR-A" in s or s.endswith("PAR-A"):
        return REFS.get("PAR-A", ""), "PAR-A"
    if "PAR-B" in s:
        return REFS.get("PAR-B", ""), "PAR-B"
    if "CURTO" in s:
        return REFS.get("CURTO", ""), "CURTO"
    if "LONGO" in s:
        return REFS.get("LONGO", ""), "LONGO"
    if "SILENCIO" in s:
        return REFS.get("SILENCIO", ""), "SILENCIO"
    if "C5" in s:
        return REFS.get("C5", ""), "C5"
    if "C1" in s or "75S" in s:
        return REFS.get("C1", ""), "C1"
    if "C2" in s:
        return REFS.get("C2", ""), "C2"
    if "C3" in s:
        return REFS.get("C3", ""), "C3"
    if "C4" in s:
        return REFS.get("C4", ""), "C4"
    return "", "?"


# ------------------------------------------------- cargas
def carrega_jsons():
    recs = []
    for sub in sorted(EVID.iterdir()):
        if not sub.is_dir():
            continue
        if FILTRO_BLOCO and sub.name != FILTRO_BLOCO:
            continue
        for p in sorted(sub.glob("*.json")):
            if p.suffix != ".json":
                # Windows: "*.json" casa "*.jsonl" (FindFirstFile); ignorar.
                continue
            if p.name.endswith(".FALTA") or "__parcial" in p.name:
                continue
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(r, dict) or "run_id" not in r:
                continue
            r["_arquivo"] = str(p.relative_to(T))
            r["_bloco"] = sub.name
            recs.append(r)
    return recs


def carrega_drive(run_id, bloco):
    """JSONL do Drive + amostras (nomes locais do driver: <run_id>.jsonl).
    Tolerant a linhas nao-JSON."""
    evs, ams = [], []
    pj = EVID / bloco / (run_id + ".jsonl")
    if pj.is_file():
        for l in pj.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            try:
                evs.append(json.loads(l))
            except Exception:
                pass
    pa = EVID / bloco / (run_id + "__amostras.jsonl")
    if pa.is_file():
        for l in pa.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            try:
                ams.append(json.loads(l))
            except Exception:
                pass
    return evs, ams


def busca_chave(o, chave):
    """Procura recursiva por chave num dict/list."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == chave:
                out.append(v)
            out += busca_chave(v, chave)
    elif isinstance(o, list):
        for v in o:
            out += busca_chave(v, chave)
    return out


CEL = carrega_jsons()

t04 = []
if T04LIVE.is_file():
    import csv as _csv
    with T04LIVE.open(encoding="utf-8") as f:
        t04 = list(_csv.DictReader(f))

ck("entradas", len(CEL) > 0, "jsons T09 lidos=%d" % len(CEL))

# ------------------------------------------------- enriquecer
ROTA_OK = {"CPU", "NPU FP16", "NPU W8A16", "NPU→CPU"}


def norm_rota(x, modelo=None):
    s = (x or "").strip()
    # builds antigos gravavam "cpu replay=-" (take(120)); isolar o 1o token
    s = s.split()[0] if s.split() else ""
    if s.upper() == "CPU":
        return "CPU"
    if s.lower() in ("htp-cpu", "npu-cpu", "htp_cpu"):
        return "NPU→CPU"
    if "→" in s or "->" in s or "NPU" in s.upper() and "CPU" in s.upper():
        return "NPU→CPU"
    if "FP16" in s.upper():
        return "NPU FP16"
    if "W8A16" in s.upper():
        return "NPU W8A16"
    if s.lower() == "htp":
        # rota crua do log: o rotulo honesto depende do modelo (T08 §4)
        m = (modelo or "").lower()
        if "small" in m or "turbo" in m or "v3" in m:
            return "NPU W8A16"
        return "NPU FP16"
    return s or "NAO_MEDIDO"


def eh_pesado(modelo, hw):
    m = (modelo or "").lower()
    h = (hw or "").upper()
    if h == "CPU" and ("small" in m or "turbo" in m or "v3" in m):
        return True
    return False


for r in CEL:
    cena = str(r.get("cena", ""))
    # rota efetiva: preferencia ao recibo do logcat; senao resumo hardware
    rotas = r.get("logcat_rotas_distintas") or []
    r["_rota"] = norm_rota(rotas[0] if rotas else r.get("resumo_hardware"), r.get("model_pedido"))
    r["_motor_ok"] = bool(r.get("motor_ort_provado")) and bool(r.get("ativacao_active_ok", True))
    r["_pesado"] = eh_pesado(r.get("model_pedido"), r.get("hw_pedido"))
    # WER/CER
    ref, r["_ref_id"] = ref_para(r.get("pcm"), r.get("fixture"))
    txt = str(r.get("src_tela") or "")
    if txt.strip() and ref.strip():
        w, e, n = wer(NREF.get(r["_ref_id"], ""), norm(txt))
        c, ce, cn = cer(NREF.get(r["_ref_id"], ""), norm(txt))
        r["_wer"], r["_wer_e"], r["_wer_n"] = w, e, n
        r["_cer"] = c
    else:
        if r["_ref_id"] == "SILENCIO":
            # silencio: qualquer palavra e alucinacao; WER nao se aplica
            r["_wer"] = float("nan")
            r["_wer_e"] = len(txt.split())
            r["_wer_n"] = 0
            r["_cer"] = float("nan")
        else:
            r["_wer"] = r["_cer"] = float("nan")
            r["_wer_e"] = r["_wer_n"] = -1
    # Drive: eventos + amostras
    tag = "%s__%s__r%d" % (r.get("run_id"), cena, r.get("rep", 1))
    evs, ams = carrega_drive(str(r.get("run_id")), r["_bloco"])
    r["_evs"], r["_ams"] = evs, ams
    r["_amostras_n"] = len(ams)
    # strategy_desc
    if cena in ("LIVE", "PERFIL"):
        r["_strategy_ok"] = bool(str(r.get("strategy_desc") or "").strip()) and bool(r.get("strategy_evento"))
    else:
        r["_strategy_ok"] = True
    # churn das amostras: chars reescritos / chars publicados
    if ams:
        pub = 0
        rew = 0
        prev = ""
        for a in ams:
            t = str(a.get("texto", ""))
            pub += len(t)
            if prev and t != prev:
                # prefixo comum; resto = reescrita
                i = 0
                while i < min(len(prev), len(t)) and prev[i] == t[i]:
                    i += 1
                rew += (len(prev) - i) + (len(t) - i)
            prev = t
        r["_churn"] = (rew / max(pub, 1)) if pub else float("nan")
    else:
        r["_churn"] = float("nan")
    # COMMITTED rewrites: committed_end que volta + revised de live_commit_b
    coms = [a.get("committed_end", -1) for a in ams if isinstance(a.get("committed_end"), int)]
    r["_commit_voltou"] = sum(1 for a, b in zip(coms, coms[1:]) if b < a)
    # ---- telemetria do ao vivo (Drive JSONL) ----
    r["_live"] = lv = {}
    if cena in ("LIVE", "PERFIL") and evs:
        by = {}
        for e in evs:
            if isinstance(e, dict) and e.get("event"):
                by.setdefault(e["event"], []).append(e)
        lv["n_eventos"] = len(evs)
        job0 = (by.get("live_job_start") or [{}])[0]
        lv["job_mono"] = job0.get("mono")
        # first speech / partial
        fs = (by.get("live_first_speech") or [{}])[0]
        lv["first_speech_ms"] = fs.get("ms_job")
        term = (by.get("live_terminal") or [{}])[0]
        for k in ("first_partial_ms", "first_speech_ms", "idx_peak", "spool_peak",
                  "pending_samples", "decode_windows", "decode_wall_ms",
                  "vad_windows", "vad_forced_cuts", "vad_tails", "vad_gaps",
                  "outcome", "verdict"):
            lv[k] = term.get(k)
        if lv.get("first_partial_ms") is None:
            # sem previa (B0/C1): primeira publicacao definitiva como proxy
            pubs0 = [e for e in by.get("live_ui_publish", [])
                     if not e.get("is_partial") and isinstance(e.get("mono"), (int, float))]
            if pubs0 and isinstance(lv.get("job_mono"), (int, float)):
                lv["first_partial_ms"] = pubs0[0]["mono"] - lv["job_mono"]
        try:
            lv["ttft_motor_ms"] = lv["first_partial_ms"] - lv["first_speech_ms"]
        except Exception:
            lv["ttft_motor_ms"] = float("nan")
        # Δ_ui: TODAS as publicacoes (previa + definitivas), como manda o
        # §6.4.2 ("clock_preview_end com outcome ok + janelas definitivas").
        pubs = [e for e in by.get("live_ui_publish", [])
                if isinstance(e.get("mono"), (int, float))]
        pubs_def = [e for e in pubs if not e.get("is_partial")]
        pubs_par = [e for e in pubs if e.get("is_partial")]
        monos = sorted(e["mono"] for e in pubs)
        ds = [b - a for a, b in zip(monos, monos[1:]) if 0 < b - a < 120000]
        lv["d_ui"] = ds
        lv["pubs_n"] = len(pubs)
        lv["pubs_parcial_n"] = len(pubs_par)
        lv["pubs_def_n"] = len(pubs_def)
        # lag: publicacao DEFINITIVA - instante da ultima amostra da janela.
        # Ancora = live_job_start.mono; posicao da janela = unique_end/16 ms
        # (live_window do mesmo window_index).
        jm = lv.get("job_mono")
        jan = {}
        for e in by.get("live_window", []):
            wi, ue = e.get("window_index"), e.get("unique_end")
            if isinstance(wi, int) and isinstance(ue, (int, float)):
                jan[wi] = ue / 16.0
        lags = []
        for e in pubs_def:
            wi = e.get("window_index")
            if wi == -1:
                # publicacao do terminal/dreno: usa covered_audio_ms
                try:
                    lags.append(float(e["mono"]) - float(jm) - float(e.get("covered_audio_ms") or 0))
                except Exception:
                    pass
                continue
            if wi in jan and isinstance(jm, (int, float)):
                lags.append(float(e["mono"]) - float(jm) - jan[wi])
        lv["lag"] = [x for x in lags if -20000 < x < 300000]
        lv["queue_max"] = max([float(e.get("queue_size") or 0) for e in pubs] or [0])
        # balanced / perdidas do reason do live_terminal
        reason = str(term.get("reason") or "")
        lv["perdidas"] = 0 if "perdidas=0+0" in reason else (
            1 if "perdidas=" in reason else -1)
        lv["balanced"] = ("canceladas=0" in reason and "perdidas=0+0" in reason)
        m = re.search(r"amostras ok=(\d+)", reason)
        lv["ok_samples"] = int(m.group(1)) if m else -1
        m = re.search(r"Ao vivo ([\d.]+)s", reason)
        lv["captura_ms"] = float(m.group(1)) * 1000 if m else -1
        # stops / previa (C2+)
        cpe = by.get("clock_preview_end", [])
        lv["ema_preview_ms"] = cpe[-1].get("ema_preview_ms") if cpe else None
        lv["preview_failures"] = max([int(e.get("preview_failures") or 0) for e in cpe] or [0]) if cpe else 0
        skips = collections.Counter()
        for e in cpe:
            for s in busca_chave(e, "skip_reason"):
                skips[str(s)] += 1
        lv["skip_reasons"] = dict(skips)
        # cauda: marcador da ultima frase (C5: ECHO-DOIS / ZULU-OITO passa via t09_caudaFim)
        # relogios: proc do decode_wall; audio do ok_samples
        dw = lv.get("decode_wall_ms") or 0
        lv["proc_ms"] = float(dw) if dw else -1
        lv["audio_ms"] = lv["ok_samples"] / 16.0 if lv.get("ok_samples", -1) > 0 else -1
        # integralidade do committer
        ltf = (by.get("live_text_final") or [{}])[0]
        for k in ("committed_words", "held_words", "held_hypotheses",
                  "unresolved_regions", "regions_promoted_unconfirmed",
                  "regions_promoted_unconfirmed_words", "text_integral"):
            lv[k] = ltf.get(k)
        # commits KIND_SEG x KIND_EST: fonte = eventos `live_commit` parseados.
        # A chave `segments` existe exatamente quando o lab entregou segmentos
        # temporais ao committer (`LiveTelemetry.segmentsField`); omitida =
        # caminho estimado (KIND_EST). NAO confiar no contador do runner: a
        # versao antiga contava `live_commit_b` como estimado (bug do
        # instrumento, corrigido na analise em 2026-11-27).
        commits = by.get("live_commit", [])
        nseg = sum(1 for e in commits if "segments" in e)
        nest = len(commits) - nseg
        lv["kind_seg"] = nseg
        lv["kind_est"] = nest
        lv["commit_n"] = len(commits)
        lv["revised_total"] = sum(int(e.get("revised") or 0) for e in by.get("live_commit_b", []))
    # ---- logcat do host: rota efetiva POR CHUNK + replay (regra 10) ----
    # Cada janela definitiva registra `live ort-rota efetiva=<rota> replay=<x>`.
    try:
        import re as _re
        lgp = EVID / r["_bloco"] / ("logcat-%s.txt" % r.get("run_id"))
        n_htp = n_htpcpu = n_cpu = n_rep = 0
        motivos = set()
        if lgp.is_file():
            for l in lgp.read_text(encoding="utf-8", errors="replace").splitlines():
                if "ort-rota efetiva=" not in l:
                    continue
                m = _re.search(r"ort-rota efetiva=([a-z_\-]+)", l)
                if not m:
                    continue
                rota = m.group(1)
                mr = _re.search(r"replay=(\S+)", l)
                rep = mr.group(1) if mr else "-"
                if rota == "htp":
                    n_htp += 1
                elif rota == "htp-cpu":
                    n_htpcpu += 1
                elif rota == "cpu":
                    n_cpu += 1
                if rep != "-":
                    n_rep += 1
                    motivos.add(rep[:60])
        r["_chunks_htp"] = n_htp
        r["_chunks_htp_cpu"] = n_htpcpu
        r["_chunks_cpu"] = n_cpu
        r["_chunks_replay"] = n_rep
        r["_replay_motivos"] = sorted(motivos)
    except Exception:
        r["_chunks_htp"] = r["_chunks_htp_cpu"] = r["_chunks_cpu"] = r["_chunks_replay"] = -1
        r["_replay_motivos"] = []
    cauda = str(r.get("cauda_fim") or "")
    if not cauda and "C5" in str(r.get("pcm") or ""):
        cauda = "ZULU-OITO"
    if cauda and txt:
        n_oc = norm(txt).count(norm(cauda).strip())
        r["_cauda_oc"] = n_oc
    else:
        r["_cauda_oc"] = -1
    # A.0 fix #3: distincao CAUDA_OK / CAUDA_TROCA / CAUDA_PERDIDA em C5.
    # Marcador literal pode falhar por troca fonetica de ASR ("Codeguzul 8",
    # "O Loito Incerrado") enquanto a frase final ("fim do registro" /
    # "nenhuma pausa longa") esta presente ate a ultima palavra -> TROCA,
    # nao PERDIDA (0% de perda de audio/EOF, coerente com balanced/perdidas).
    try:
        ntxt = norm(txt) if txt else ""
        tem_fim_reg = ("fim do registro" in ntxt) or ("fim registro" in ntxt)
        tem_pausa = ("nenhuma pausa longa" in ntxt) or ("pausa longa" in ntxt)
        r["_cauda_frase"] = bool(tem_fim_reg and tem_pausa)
    except Exception:
        r["_cauda_frase"] = False
    try:
        pcm_s = str(r.get("pcm") or "")
        if "C5" not in pcm_s:
            r["_cauda_veredito"] = "NA"
        elif (r.get("_cauda_oc") or 0) > 0:
            r["_cauda_veredito"] = "CAUDA_OK"
        elif r.get("_cauda_frase"):
            r["_cauda_veredito"] = "CAUDA_TROCA"
        else:
            r["_cauda_veredito"] = "CAUDA_PERDIDA" if str(r.get("stop_pedido")) == "parar" else "CAUDA_PARCIAL"
    except Exception:
        r["_cauda_veredito"] = "NAO_MEDIDO"


def adm(r):
    """Admitida: run OK com medida (nao BLOQUEADO/ERRO de instrumento)."""
    return r.get("run_status") == "OK"


pas = [r for r in CEL if adm(r)]
# Celulas que EXECUTAM inferencia ORT e portanto DEVEM ter recibo de rota.
# TEXTO/TELA/SONDA sao instrumentos de UI/estado: nao exigem recibo (o
# veredito deles e de integridade, nao de motor).
# A.0 fix #4: smoke-perfil e smoke de instrumento, nao inferencia da campanha:
# excluido do INFER e rotulado explicitamente no check (186 = 78 branco +
# 26 B0 + 81 vermelho + 1 A.2; o 187o era smoke-perfil2).
SMOKE_EXCLUIDO = [r for r in pas if str(r.get("run_id") or "").startswith("smoke-")]
INFER = [r for r in pas if (not str(r.get("run_id") or "").startswith("smoke-")) and (
    str(r.get("cena")) in ("LIVE", "BRANCO", "PERFIL") or (
    str(r.get("cena")) == "SILENCIO" and any(
        bool(p.get("job_aceito")) for p in (r.get("passos") or []) if isinstance(p, dict))))]


def has_recibo(r):
    """Recibo de rota do motor ORT: logcat do runner (live/BRANCO) ou recibo
    por chunk no logcat do host (`ort-rota efetiva=`), ambos do produto.
    A.0: inclui `htp-cpu` (NPU->CPU), antes ignorado no contador."""
    if (r.get("logcat_rotas_n") or 0) > 0:
        return True
    return ((r.get("_chunks_htp") or 0) + (r.get("_chunks_htp_cpu") or 0) + (r.get("_chunks_cpu") or 0)) > 0


ck("parse", len(pas) > 0, "OK=%d/%d (inferencia=%d; smoke excluido=%d: %s)" % (
    len(pas), len(CEL), len(INFER), len(SMOKE_EXCLUIDO),
    ",".join(sorted(str(r.get("run_id")) for r in SMOKE_EXCLUIDO)) or "nenhum"))
ck("recibo", all(has_recibo(r) for r in INFER) if INFER else False,
   "inferencia com recibo ort-rota=%d/%d (htp+htp-cpu+cpu)" % (sum(1 for r in INFER if has_recibo(r)), len(INFER)))
ck("rota_efetiva", all(r["_rota"] in ROTA_OK for r in INFER) if INFER else False,
   "rotas distintas na inferencia=%s" % sorted({r["_rota"] for r in INFER}))
ck("motor_ort", all(has_recibo(r) and r.get("motor_ort_provado") is not False for r in INFER) if INFER else False,
   "motor ORT provado na inferencia=%d/%d" % (sum(1 for r in INFER if has_recibo(r) and r.get("motor_ort_provado") is not False), len(INFER)))
# A.0 fix #2: check real de fallback (antes era no-op sempre-True).
# Regra: HYBRID em modelo menor -> FAIL (DEF-ORT-003, conversao silenciosa
# para CPU); v3Turbo x HYBRID com htp-cpu -> OK (NPU->CPU honrado);
# demais rota_efetiva != hw_pedido sem replay rotulado -> FAIL.
def _eh_menor(modelo):
    m = (modelo or "").lower()
    return ("tiny" in m) or ("base" in m) or ("small" in m)


def _esperada(hw, modelo):
    h = (hw or "").upper()
    if h == "CPU":
        return {"CPU"}
    if h == "NPU":
        return {"NPU FP16", "NPU W8A16"}
    if h == "HYBRID":
        if "turbo" in (modelo or "").lower() or "v3" in (modelo or "").lower() or "large" in (modelo or "").lower():
            return {"NPU→CPU"}
        return {"CPU"}  # menor: effectiveParaModelo mapeia HYBRID->CPU (DEF-ORT-003)
    return set()


_falhas_fb, _n_hyb_menor, _n_turbo_hyb_ok, _n_htpcpu_pos = [], 0, 0, 0
for _r in INFER:
    _hw = str(_r.get("hw_pedido"))
    _mo = str(_r.get("model_pedido"))
    _rt = _r.get("_rota")
    _esp = _esperada(_hw, _mo)
    if _hw.upper() == "HYBRID" and _eh_menor(_mo):
        _n_hyb_menor += 1
        # Na T09 nao ha HYBRID-menor medido; se houvesse, seria FAIL+DEF.
        _falhas_fb.append("%s: HYBRID em menor com rota %s (DEF-ORT-003, FAIL esperado)" % (_r.get("run_id"), _rt))
        continue
    if _hw.upper() == "HYBRID" and ("turbo" in _mo.lower() or "v3" in _mo.lower()):
        _n_htpcpu = int(_r.get("_chunks_htp_cpu") or 0)
        if _n_htpcpu > 0:
            _n_turbo_hyb_ok += 1
            _n_htpcpu_pos += 1
        else:
            # admite recibo via logcat_rotas_distintas quando o log por chunk
            # nao foi coletado (branco: 1 recibo no runner); exige htp-cpu.
            _rotas = _r.get("logcat_rotas_distintas") or []
            if any("htp-cpu" in str(x) for x in _rotas) and _rt == "NPU→CPU":
                _n_turbo_hyb_ok += 1
            else:
                _falhas_fb.append("%s: turbo HYBRID sem chunks htp-cpu>0 (rota=%s)" % (_r.get("run_id"), _rt))
        continue
    if _rt not in _esp:
        _rep = int(_r.get("_chunks_replay") or 0)
        if _rep > 0:
            continue  # replay rotulado admite troca
        _falhas_fb.append("%s: hw=%s modelo=%s rota=%s (esperada %s)" % (_r.get("run_id"), _hw, _mo, _rt, sorted(_esp)))
ck("fallback", len(_falhas_fb) == 0,
   "HYBRID-menor=%d (FAIL+DEF se >0); turbo-HYBRID htp-cpu OK=%d; mismatches=%d%s" % (
       _n_hyb_menor, _n_turbo_hyb_ok, len(_falhas_fb),
       (": " + "; ".join(_falhas_fb[:3])) if _falhas_fb else ""))
ck("strategy_desc", all(r["_strategy_ok"] for r in pas if str(r.get("cena")) in ("LIVE", "PERFIL")) if [r for r in pas if str(r.get("cena")) in ("LIVE", "PERFIL")] else True,
   "live/PERFIL com strategy_desc=%d" % sum(1 for r in pas if str(r.get("cena")) in ("LIVE", "PERFIL") and r["_strategy_ok"]))
ck("amostras", all((r["_amostras_n"] or 0) > 0 for r in pas if str(r.get("cena")) == "LIVE") if [r for r in pas if str(r.get("cena")) == "LIVE"] else True,
   "LIVE com amostras 1Hz=%d" % sum(1 for r in pas if str(r.get("cena")) == "LIVE" and (r["_amostras_n"] or 0) > 0))


def grupo(cena=None, bloco=None, modelo=None, hw=None, strategy=None, pcm=None):
    out = []
    for r in pas:
        if cena and str(r.get("cena")) != cena:
            continue
        if bloco and r["_bloco"] != bloco:
            continue
        if modelo and str(r.get("model_pedido")) != modelo:
            continue
        if hw and str(r.get("hw_pedido")) != hw:
            continue
        if strategy is not None and str(r.get("strategy_pedida") or "") != strategy:
            continue
        if pcm and str(r.get("pcm")) != pcm:
            continue
        out.append(r)
    return out


def p50(xs):
    xs = sorted(x for x in xs if x == x)
    if not xs:
        return float("nan")
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def p95(xs):
    xs = sorted(x for x in xs if x == x)
    if not xs:
        return float("nan")
    i = min(len(xs) - 1, int(len(xs) * 0.95))
    return xs[i]


def live_med(rs, campo):
    return med([r["_live"].get(campo) for r in rs
                if isinstance(r.get("_live"), dict)
                and isinstance(r["_live"].get(campo), (int, float))])


def live_lista(rs, campo):
    out = []
    for r in rs:
        lv = r.get("_live") or {}
        v = lv.get(campo)
        if isinstance(v, list):
            out += [x for x in v if isinstance(x, (int, float))]
    return out


# ------------------------------------------------- saidas
def tabela_branco():
    L = ["# BENCH WHISPER T09 — branco ORT (Bloco 2)",
         "",
         "> Gerado por `scripts/t09_analisar.py`. RTF = t_transcribe/duracao.",
         "> Oraculo de 6 fontes por celula; WER vs T08-arquivo na Tabela 2.",
         "",
         "## Tabela 1 — matriz branco ORT",
         "",
         "| modelo | hw | fixture | N | t_transcribe med [min–max] (ms) | RTF med | WER med (erros/Nref) | tela=clip | tela=a11y | motor ORT |",
         "|---|---|---|---|---:|---|---|---|---|---|"]
    rows = []
    for (mo, hw) in [("tiny", "CPU"), ("tiny", "NPU"), ("base", "CPU"), ("base", "NPU"),
                     ("small", "CPU"), ("small", "NPU"), ("turbo", "CPU"), ("turbo", "NPU"), ("turbo", "HYBRID")]:
        for fx in ("F-CURTO.pcm", "F-PAR-A.pcm", "F-PAR-B.pcm"):
            rs = grupo(cena="BRANCO", modelo=mo if mo != "turbo" else "v3Turbo", hw=hw)
            rs = [r for r in rs if str(r.get("pcm")) == fx]
            # modelo gravado pode ser tiny|...|v3Turbo; aceitar ambos
            if not rs:
                rs = [r for r in grupo(cena="BRANCO", hw=hw) if str(r.get("pcm")) == fx
                      and str(r.get("model_pedido")).lower().startswith(mo[:4])]
            if not rs:
                L.append("| %s | %s | %s | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |" % (mo, hw, fx))
                continue
            ts = [float(r["t_transcribe_ms"]) for r in rs]
            dur = float(rs[0].get("pcm_dur_ms") or 0) / 1000.0
            rtf = [(t / 1000.0) / dur for t in ts] if dur > 0 else []
            mw = med([r["_wer"] for r in rs])
            me = med([r["_wer_e"] for r in rs])
            mn = int(med([r["_wer_n"] for r in rs if r["_wer_n"] >= 0]) or 0)
            clip = sum(1 for r in rs if r.get("or_clip_igual_tela")) + 0
            a11y = sum(1 for r in rs if r.get("or_a11y_contem_tela"))
            mot = sum(1 for r in rs if r["_motor_ok"])
            L.append("| %s | %s | %s | %d | %.0f [%.0f–%.0f] | %s | %s (%.0f/%d) | %d/%d | %d/%d | %d/%d |"
                     % (mo, hw, fx, len(rs), med(ts), min(ts), max(ts), f3(med(rtf)),
                        f3(mw), me or 0, mn, clip, len(rs), a11y, len(rs), mot, len(rs)))
            for r in rs:
                rows.append(r)
    L += [""]
    return L, rows


# ------------------------------------------------- ao vivo (B0, matriz, paridade)
# A.0: chunks agora em 4 partes htp/htp-cpu/cpu/rp (htp-cpu era ignorado);
# cauda com veredito OK/TROCA/PERDIDA alem da contagem literal.
COLS_B0 = ["run_id", "modelo", "hw_pedido", "rota_efetiva", "fixture", "rep",
           "strategy_desc", "first_speech_ms", "first_partial_ms", "ttft_motor_ms",
           "d_ui_p50_ms", "d_ui_p95_ms", "lag_p50_ms", "lag_p95_ms",
           "idx_peak", "spool_peak", "balanced", "perdidas", "stop_finalize_ms",
           "wer", "erros_abs", "n_ref", "churn", "commit_voltou",
           "kind_seg", "kind_est", "text_integral", "captura_ms", "audio_ms",
           "proc_ms", "motor_ort", "chunks_htp_htpcpu_cpu_replay", "status"]

COLS_LIVE = ["run_id", "bloco", "modelo", "hw_pedido", "rota_efetiva", "fixture", "rep",
             "strategy", "strategy_desc", "first_speech_ms", "first_partial_ms",
             "ttft_motor_ms", "d_ui_p50_ms", "d_ui_p95_ms", "lag_p50_ms", "lag_p95_ms",
             "idx_peak", "spool_peak", "balanced", "perdidas", "stop_finalize_ms",
             "wer", "dwer_pp_vs_B0", "erros_abs", "n_ref", "churn", "commit_voltou",
             "kind_seg", "kind_est", "text_integral", "cauda_oc", "cauda_veredito", "captura_ms",
             "audio_ms", "proc_ms", "eficiencia", "motor_ort",
             "chunks_htp_htpcpu_cpu_replay", "replay_motivo", "classe", "status"]


def live_csv_dict(r, extra=False):
    """Linha do CSV por NOME de coluna (evita desalinhamento de insercao)."""
    lv = r.get("_live") or {}
    dus = lv.get("d_ui") or []
    lags = lv.get("lag") or []
    audio = lv.get("audio_ms", -1)
    proc = lv.get("proc_ms", -1)
    efic = (audio / proc) if audio and audio > 0 and proc and proc > 0 else float("nan")
    dw = b0_wer(r.get("model_pedido"), r.get("hw_pedido"), r.get("pcm"))
    d = {
        "run_id": r.get("run_id"),
        "bloco": r["_bloco"],
        "modelo": r.get("model_pedido"),
        "hw_pedido": r.get("hw_pedido"),
        "rota_efetiva": r["_rota"],
        "fixture": r.get("pcm"),
        "rep": r.get("rep"),
        "strategy": str(r.get("strategy_pedida") or ""),
        "strategy_desc": (str(r.get("strategy_desc") or "")[:80]),
        "first_speech_ms": lv.get("first_speech_ms"),
        "first_partial_ms": lv.get("first_partial_ms"),
        "ttft_motor_ms": lv.get("ttft_motor_ms"),
        "d_ui_p50_ms": p50(dus),
        "d_ui_p95_ms": p95(dus),
        "lag_p50_ms": p50(lags),
        "lag_p95_ms": p95(lags),
        "idx_peak": lv.get("idx_peak"),
        "spool_peak": lv.get("spool_peak"),
        "balanced": lv.get("balanced"),
        "perdidas": lv.get("perdidas"),
        "stop_finalize_ms": r.get("stop_finalize_ms"),
        "wer": ("%.4f" % r["_wer"]) if r["_wer"] == r["_wer"] else "NAO_MEDIDO",
        "dwer_pp_vs_B0": ("%+.2f" % ((r["_wer"] - dw) * 100)) if (r["_wer"] == r["_wer"] and dw == dw) else "NAO_MEDIDO",
        "erros_abs": r["_wer_e"],
        "n_ref": r["_wer_n"],
        "churn": f3(r.get("_churn")),
        "commit_voltou": r.get("_commit_voltou"),
        "kind_seg": lv.get("kind_seg"),
        "kind_est": lv.get("kind_est"),
        "text_integral": lv.get("text_integral"),
        "cauda_oc": r.get("_cauda_oc"),
        "cauda_veredito": r.get("_cauda_veredito"),
        "captura_ms": lv.get("captura_ms"),
        "audio_ms": lv.get("audio_ms"),
        "proc_ms": lv.get("proc_ms"),
        "eficiencia": f3(efic),
        "motor_ort": r["_motor_ok"],
        "chunks_htp_htpcpu_cpu_replay": "%s/%s/%s/%s" % (r.get("_chunks_htp", -1),
                                                        r.get("_chunks_htp_cpu", -1),
                                                        r.get("_chunks_cpu", -1),
                                                        r.get("_chunks_replay", -1)),
        # alias legado (3 partes) mantido para compat: htp inclui htp-cpu
        "chunks_htp_cpu_replay": "%s/%s/%s" % ((int(r.get("_chunks_htp") or 0) + int(r.get("_chunks_htp_cpu") or 0)),
                                               r.get("_chunks_cpu", -1),
                                               r.get("_chunks_replay", -1)),
        "replay_motivo": ";".join((r.get("_replay_motivos") or [])[:1]),
        "classe": classifica(r, dw),
        "status": r.get("run_status"),
    }
    return d


B0_CACHE = {}


def b0_wer(modelo, hw, pcm):
    """WER mediana da B0 ORT mesma modelo/hw/fixture (Bloco 3). NaN se sem B0."""
    key = (str(modelo), str(hw), str(pcm))
    if key not in B0_CACHE:
        rs = [r for r in grupo(cena="LIVE", bloco="03-b0")
              if str(r.get("model_pedido")) == str(modelo)
              and str(r.get("hw_pedido")) == str(hw) and str(r.get("pcm")) == str(pcm)]
        B0_CACHE[key] = med([r["_wer"] for r in rs]) if rs else float("nan")
    return B0_CACHE[key]


def classifica(r, dw):
    """Classe §6.4.1 por metrica; pior caso manda. WER so com B0 mesma fixture."""
    lv = r.get("_live") or {}
    pesado = r["_pesado"]
    dus = lv.get("d_ui") or []
    lags = lv.get("lag") or []
    fora, naomed = [], []
    # Δ_ui
    if dus:
        lim_p50, lim_p95 = (4500, 7500) if pesado else (2500, 4000)
        if p50(dus) > lim_p50 or p95(dus) > lim_p95:
            fora.append("D_UI")
    else:
        naomed.append("D_UI")
    # lag
    if lags:
        if (p95(lags) > 4000 and not pesado):
            fora.append("LAG")
        if (r.get("_bloco") == "04-vermelho" and "C5" in str(r.get("pcm"))):
            if (lv.get("idx_peak") or 0) > (3 if pesado else 2):
                fora.append("FILA_IDX")
    else:
        naomed.append("LAG")
    # WER vs B0
    if dw == dw and r["_wer"] == r["_wer"]:
        d = r["_wer"] - dw
        if d > 0.02:
            fora.append("WER(+%.1fpp)" % (d * 100))
    else:
        naomed.append("DWER")
    # cauda — A.0 fix #3: TROCA (frase final presente sem marcador literal)
    # e erro fonetico de ASR, nao perda de audio/EOF: nao e FORA.
    _ver = str(r.get("_cauda_veredito") or "")
    _pcm = str(r.get("pcm") or "")
    if "C5" in _pcm and str(r.get("stop_pedido")) == "parar":
        if _ver == "CAUDA_PERDIDA":
            fora.append("CAUDA")
        elif _ver in ("CAUDA_OK", "CAUDA_TROCA"):
            pass
        elif _ver in ("NA", "NAO_MEDIDO", ""):
            naomed.append("CAUDA")
        else:
            naomed.append("CAUDA")
    # stop
    try:
        if float(r.get("stop_finalize_ms")) > (6000 if pesado else 3000):
            fora.append("STOP")
    except Exception:
        naomed.append("STOP")
    # churn / balanced / committed
    try:
        if float(r.get("_churn")) >= 0.25:
            fora.append("CHURN")
    except Exception:
        naomed.append("CHURN")
    if lv.get("balanced") is False:
        fora.append("BALANCED")
    if (r.get("_commit_voltou") or 0) > 0:
        fora.append("COMMITTED")
    if fora:
        return "FORA:" + ",".join(fora)
    if naomed:
        return "NAO_MEDIDO:" + ",".join(naomed)
    return "DENTRO"


def tabela_b0():
    L = ["# BENCH WHISPER T09 — baseline B0 ORT (Bloco 3)",
         "",
         "> Gerado por `scripts/t09_analisar.py` (R1: A.0 T09b). Perfil `B0` (`max=15000ms, corte=3000ms`),",
         "> provado por `strategy_desc`. Deltas `vs B0` das demais tabelas usam ESTA baseline.",
         "",
         "## Tabela B0 — ORT por modelo × hardware × fixture",
         "",
         "| modelo | hw | fixture | N | strategy_desc OK | first_speech (ms) | first_partial (ms) | ttft_motor (ms) | Δ_ui p50/p95 (ms) | lag p50/p95 (ms) | idx_peak | spool_peak | balanced | perdidas | stop_fin (ms) | WER (erros/Nref) | churn | cauda_oc/veredito | relogios capt/audio/proc (ms) | motor |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for (mo, hw) in [("tiny", "CPU"), ("tiny", "NPU"), ("base", "CPU"), ("base", "NPU"),
                     ("small", "CPU"), ("small", "NPU"), ("v3Turbo", "NPU")]:
        for fx in ("c1_75s.pcm", "F-LIVE-C5.pcm"):
            rs = [r for r in grupo(cena="LIVE", bloco="03-b0")
                  if str(r.get("model_pedido")) in (mo, mo.replace("v3Turbo", "whisper-large-v3-turbo"))
                  and str(r.get("hw_pedido")) == hw and str(r.get("pcm")) == fx]
            if not rs:
                L.append("| %s | %s | %s | 0 | NAO_MEDIDO |" % (mo, hw, fx) + " NAO_MEDIDO |" * 15)
                continue
            lv0 = (rs[0].get("_live") or {})
            dus = live_lista(rs, "d_ui")
            lags = live_lista(rs, "lag")
            mw = med([r["_wer"] for r in rs])
            me = med([r["_wer_e"] for r in rs])
            mn = int(med([r["_wer_n"] for r in rs if r["_wer_n"] >= 0]) or 0)
            ch = med([r["_churn"] for r in rs])
            stops = [float(r.get("stop_finalize_ms")) for r in rs if r.get("stop_finalize_ms") not in (None, "NAO_MEDIDO")]
            L.append("| %s | %s | %s | %d | %d/%d | %.0f | %.0f | %.0f | %.0f/%.0f | %.0f/%.0f | %s | %s | %s | %s | %.0f | %s (%.0f/%d) | %s | %s | %s | %d/%d |"
                     % (mo, hw, fx, len(rs),
                        sum(1 for r in rs if r["_strategy_ok"]), len(rs),
                        live_med(rs, "first_speech_ms"), live_med(rs, "first_partial_ms"),
                        live_med(rs, "ttft_motor_ms"), p50(dus), p95(dus), p50(lags), p95(lags),
                        live_med(rs, "idx_peak"), live_med(rs, "spool_peak"),
                        sum(1 for r in rs if (r.get("_live") or {}).get("balanced") is True),
                        sum(1 for r in rs if (r.get("_live") or {}).get("perdidas") == 0),
                        med(stops) if stops else float("nan"),
                        f3(mw), me or 0, mn, f3(ch),
                        "+".join(sorted({("%s/%s" % (r.get("_cauda_oc"), r.get("_cauda_veredito"))) for r in rs})),
                        "/".join("%.0f" % live_med(rs, k) for k in ("captura_ms", "audio_ms", "proc_ms")),
                        sum(1 for r in rs if r["_motor_ok"]), len(rs)))
            rows += rs
    L += [""]
    return L, rows


def tabela_live():
    L = ["# BENCH WHISPER T09 — ao vivo ORT (matriz + cauda + relogios + paridade + ORT×CPP)",
         "",
         "> Gerado por `scripts/t09_analisar.py` (R1: A.0 T09b). `Δ_ui` = intervalo de PUBLICACAO",
         "> (limite superior; ver plano §6.4.5). `lag` = mono_pub − (job_start + audio).",
         "> Classe §6.4.1 por celula (DENTRO/FORA/NAO_MEDIDO) na ultima coluna.",
         "> chunks = htp/htp-cpu/cpu/rp (htp-cpu = NPU->CPU, antes ignorado).",
         "> cauda = oc literal + veredito (OK/TROCA/PERDIDA; TROCA = frase final",
         "> presente sem marcador literal, erro fonetico de ASR, nao perda).",
         "",
         "## Tabela 1 — matriz principal + perfis + cauda (uma linha por repeticao no CSV)",
         "",
         "| bloco | modelo | hw | fixture | strategy | N | first_speech | first_partial | ttft_motor | Δ_ui p50/p95 | lag p50/p95 | idx | spool | bal | perd | stop | WER (e/N) | ΔWER vs B0 | churn | COMMIT-rew | KIND seg/est | cauda_oc/veredito | relog capt/audio/proc | chunks htp/htp-cpu/cpu/rp | motor | classe |",
         "|---|---|---|---|---|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for r in sorted(pas, key=lambda x: (str(x.get("_bloco")), str(x.get("model_pedido")), str(x.get("hw_pedido")), str(x.get("pcm")), int(x.get("rep") or 0))):
        if str(r.get("cena")) != "LIVE":
            continue
        lv = r.get("_live") or {}
        dus = lv.get("d_ui") or []
        lags = lv.get("lag") or []
        dw = b0_wer(r.get("model_pedido"), r.get("hw_pedido"), r.get("pcm"))
        dwer = (r["_wer"] - dw) if (r["_wer"] == r["_wer"] and dw == dw) else float("nan")
        audio = lv.get("audio_ms", -1)
        proc = lv.get("proc_ms", -1)
        efic = (audio / proc) if audio and audio > 0 and proc and proc > 0 else float("nan")
        L.append("| %s | %s | %s | %s | %s | 1 | %.0f | %.0f | %.0f | %.0f/%.0f | %.0f/%.0f | %s | %s | %s | %s | %s | %s (%.0f/%d) | %s | %s | %d | %s/%s | %s | %.0f/%.0f/%.0f | %s | %s | %s |"
                 % (r["_bloco"], r.get("model_pedido"), r.get("hw_pedido"), r.get("pcm"),
                    str(r.get("strategy_pedida") or "default"),
                    lv.get("first_speech_ms") or float("nan"),
                    lv.get("first_partial_ms") or float("nan"),
                    lv.get("ttft_motor_ms") or float("nan"),
                    p50(dus), p95(dus), p50(lags), p95(lags),
                    lv.get("idx_peak"), lv.get("spool_peak"), lv.get("balanced"),
                    lv.get("perdidas"), r.get("stop_finalize_ms"),
                    f3(r["_wer"]), r["_wer_e"], r["_wer_n"],
                    ("%+.1fpp" % (dwer * 100)) if dwer == dwer else "NAO_MEDIDO",
                    f3(r.get("_churn")), r.get("_commit_voltou"),
                    lv.get("kind_seg"), lv.get("kind_est"),
                    "%s/%s" % (r.get("_cauda_oc"), r.get("_cauda_veredito")),
                    lv.get("captura_ms", -1), audio, proc,
                    "%s/%s/%s/%s" % (r.get("_chunks_htp", -1), r.get("_chunks_htp_cpu", -1),
                                     r.get("_chunks_cpu", -1), r.get("_chunks_replay", -1)),
                    "ORT" if r["_motor_ok"] else "?", classifica(r, dw)))
        rows.append(r)
    L += ["",
          "## Tabela 2 — conformidade parcial §6.4.1 (ORT × hardware × modelo, insumo da T10)",
          "",
          "| modelo | hw | fixture | metrica | classe | detalhe |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        cl = classifica(r, b0_wer(r.get("model_pedido"), r.get("hw_pedido"), r.get("pcm")))
        for met in cl.replace("FORA:", "").replace("DENTRO", "todas").replace("NAO_MEDIDO:", "faltam:").split(","):
            if met and met != "todas":
                L.append("| %s | %s | %s | %s | %s | celula %s |"
                         % (r.get("model_pedido"), r.get("hw_pedido"), r.get("pcm"),
                            met, "FORA" if cl.startswith("FORA") else "NAO_MEDIDO", r.get("run_id")))
    L += ["",
          "## Tabela 3 — ORT (T09) × Whisper.cpp (T04), mesma fixture+perfil, informativa",
          "",
          "| modelo | fixture | hw ORT | Δ_ui ORT p50 | Δ_ui CPP p50 | lag ORT p95 | lag CPP p95 | stop ORT | stop CPP | WER ORT | WER CPP |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in t04:
        try:
            mo = {"tiny": "tiny", "base": "base", "small": "small", "turbo": "v3Turbo"}.get(row.get("modelo"), row.get("modelo"))
            fx = {"c1_75s.pcm": "c1_75s.pcm", "F-LIVE-C5.pcm": "F-LIVE-C5.pcm"}.get(row.get("fixture"), row.get("fixture"))
            rs = [r for r in rows if str(r.get("model_pedido")) == mo and str(r.get("pcm")) == fx]
            if not rs:
                continue
            dus = live_lista(rs, "d_ui")
            lags = live_lista(rs, "lag")
            stops = [float(r.get("stop_finalize_ms")) for r in rs if r.get("stop_finalize_ms") not in (None, "NAO_MEDIDO")]
            mw = med([r["_wer"] for r in rs])
            L.append("| %s | %s | %s | %.0f | %s | %.0f | %s | %.0f | %s | %s | %s |"
                     % (mo, fx, "+".join(sorted({str(r["_rota"]) for r in rs})),
                        p50(dus), row.get("d_ui_p50_ms"), p95(lags), row.get("lag_p95_ms"),
                        med(stops) if stops else float("nan"), row.get("stop_finalize_ms"),
                        f3(mw), row.get("wer")))
        except Exception:
            continue
    L += ["",
          "## Tabela 4 — paridade do ao vivo ORT (§6.4.4e)",
          "",
          "> Controle positivo do instrumento + medicao + veredito por item.",
          "",
          "| item | instrumento (controle +) | medicao ORT | veredito |",
          "|---|---|---|---|"]
    # 5.1 KIND_SEG x KIND_EST a partir dos live_commit do lab
    seg = sum(int((r.get("_live") or {}).get("kind_seg") or 0) for r in rows)
    est = sum(int((r.get("_live") or {}).get("kind_est") or 0) for r in rows)
    L.append("| 5.1 `LiveSegmentTime` → committer | `live_commit` com `segments[]` presente/omitido (mesmo produto) | janelas KIND_SEG=%d, KIND_EST=%d | %s |"
             % (seg, est, "PARIDADE_OK" if seg > 0 else ("SEM_PARIDADE" if est else "NAO_MEDIDO")))
    L += ["",
          "> Itens 5.2–5.5 calculados no relatorio §5 a partir dos JSONs (parciais,",
          "> previewCancelled, telemetria campo a campo vs T04).",
          ""]
    return L, rows


def tabela_texto():
    L = ["# BENCH WHISPER T09 — integridade do texto (Bloco 8) e silencio/alucinacao (Bloco 9)",
         "",
         "> Gerado por `scripts/t09_analisar.py`.",
         "> **Bloco 8 = NAO_MEDIDO (instrumento)**: `despacharOrtParaTeste` devolveu",
         "> `job_aceito=false` e o fallback de UI parou em \"Midia selecionada.\"; nenhuma",
         "> transcricao aconteceu. Os vereditos `STALE` gravados pelo runner sao artefato",
         "> de comparacao de dois textos VAZIOS e estao ANULADOS aqui (regra 7).",
         "",
         "## Tabela 1 — Bloco 8 (texto): estado real do instrumento",
         "",
         "| cenario | modelo/hw | reps | job_aceito | status final | veredito do runner | veredito valido |",
         "|---|---|---|---|---|---|---|"]
    rows = []
    for r in sorted([x for x in CEL if str(x.get("cena")) == "TEXTO"],
                    key=lambda x: (str(x.get("run_id") or ""), int(x.get("rep") or 0))):
        parts = str(r.get("run_id") or "").split("-")
        cen = "-".join(parts[1:3]).upper() if len(parts) > 2 else "?"
        passos = r.get("passos") or []
        aceito = any(bool(p.get("job_aceito")) for p in passos if isinstance(p, dict)) if passos else None
        stat = str((passos[0] or {}).get("status_depois", "")) if passos else ""
        L.append("| %s | %s/%s | 1 | %s | %s | %s | NAO_MEDIDO (instrumento) |"
                 % (cen, r.get("model_pedido"), r.get("hw_pedido"),
                    "true" if aceito else "false", stat[:40], r.get("veredito")))
        rows.append(r)
    L += ["",
          "## Tabela 2 — Bloco 9 (F-SILENCIO, rota arquivo): estado real do instrumento",
          "",
          "> **ATENCAO (regra 7):** nas células abaixo `job_aceito=false` e o status final é",
          "> `Mídia selecionada.` — a transcrição **nunca rodou**. `texto_saida` vazio NÃO é",
          "> evidência de ausência de alucinação: é ausência de execução. Bloco 9 = NAO_MEDIDO.",
          "",
          "| modelo | hw | rep | texto de saida | job_aceito | status final | evidencia de alucinacao |",
          "|---|---|---|---|---|---|---|"]
    sil = [x for x in CEL if str(x.get("cena")) == "SILENCIO"]
    for r in sorted(sil, key=lambda x: (str(x.get("model_pedido")), str(x.get("hw_pedido")))):
        passos = r.get("passos") or []
        aceito = any(bool(p.get("job_aceito")) for p in passos if isinstance(p, dict)) if passos else None
        stat = str((passos[0] or {}).get("status_depois", "")) if passos else ""
        txt = r.get("texto_saida")
        L.append("| %s | %s | %s | %s | %s | %s | %s |"
                 % (r.get("model_pedido"), r.get("hw_pedido"), r.get("rep"),
                    "''" if not str(txt or "").strip() else str(txt)[:40].replace("|", "/"),
                    "true" if aceito else "false", stat[:32],
                    "NAO_MEDIDO (job nao aceito)" if not aceito else
                    ("SIM" if str(txt or "").strip() else "NAO")))
        rows.append(r)
    n_rodou = sum(1 for r in sil if any(bool(p.get("job_aceito"))
                                       for p in (r.get("passos") or []) if isinstance(p, dict)))
    L += ["",
          "> Resumo Bloco 9: **%d/%d células tiveram job aceito**. Sem job aceito não há" % (n_rodou, len(sil)),
          "> medição de alucinação: o bloco entra como `NAO_MEDIDO (instrumento)` no relatório.",
          ""]
    return L, rows


def main():
    Lb, rows_b = tabela_branco()
    (T / "benchmarks" / "BENCH-WHISPER-T09-BRANCO.md").write_text("\n".join(Lb) + "\n", encoding="utf-8")
    with (T / "benchmarks" / "BENCH-WHISPER-T09-BRANCO.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "modelo", "hw_pedido", "rota_efetiva", "fixture", "rep",
                    "t_transcribe_ms", "rtf", "wer", "cer", "erros_abs", "n_ref",
                    "tela_clip_igual", "tela_a11y_contem", "motor_ort", "status"])
        for r in rows_b:
            dur = float(r.get("pcm_dur_ms") or 0) / 1000.0
            rtf = ((float(r["t_transcribe_ms"]) / 1000.0) / dur) if dur > 0 else float("nan")
            w.writerow([r.get("run_id"), r.get("model_pedido"), r.get("hw_pedido"),
                        r["_rota"], r.get("pcm"), r.get("rep"), r.get("t_transcribe_ms"),
                        ("%.4f" % rtf) if rtf == rtf else "NAO_MEDIDO",
                        ("%.4f" % r["_wer"]) if r["_wer"] == r["_wer"] else "NAO_MEDIDO",
                        ("%.4f" % r["_cer"]) if r["_cer"] == r["_cer"] else "NAO_MEDIDO",
                        r["_wer_e"], r["_wer_n"], r.get("or_clip_igual_tela"),
                        r.get("or_a11y_contem_tela"), r["_motor_ok"], r.get("run_status")])
    Ll0, rows_b0 = tabela_b0()
    (T / "benchmarks" / "BENCH-WHISPER-T09-LIVE-B0.md").write_text("\n".join(Ll0) + "\n", encoding="utf-8")
    with (T / "benchmarks" / "BENCH-WHISPER-T09-LIVE-B0.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS_B0)
        for r in rows_b0:
            d = live_csv_dict(r)
            w.writerow([d.get(c) for c in COLS_B0])
    Ll, rows_l = tabela_live()
    (T / "benchmarks" / "BENCH-WHISPER-T09-LIVE.md").write_text("\n".join(Ll) + "\n", encoding="utf-8")
    with (T / "benchmarks" / "BENCH-WHISPER-T09-LIVE.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS_LIVE)
        for r in rows_l:
            d = live_csv_dict(r, extra=True)
            w.writerow([d.get(c) for c in COLS_LIVE])
    Lt, rows_t = tabela_texto()
    (T / "benchmarks" / "BENCH-WHISPER-T09-TEXTO.md").write_text("\n".join(Lt) + "\n", encoding="utf-8")
    with (T / "benchmarks" / "BENCH-WHISPER-T09-TEXTO.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "cena", "modelo", "hw_pedido", "rota", "rep",
                    "job_aceito", "status_final", "texto_saida_chars",
                    "texto_vazio", "veredito_runner", "veredito_valido", "status"])
        for r in rows_t:
            passos = r.get("passos") or []
            aceito = any(bool(p.get("job_aceito")) for p in passos if isinstance(p, dict)) if passos else None
            stat = str((passos[0] or {}).get("status_depois", "")) if passos else ""
            txt = r.get("texto_saida")
            vazio = not str(txt or "").strip()
            valido = ("NAO_MEDIDO (instrumento)" if not aceito else
                      ("ALUCINOU" if not vazio else "SEM_TEXTO"))
            w.writerow([r.get("run_id"), r.get("cena"), r.get("model_pedido"),
                        r.get("hw_pedido"), r.get("rota"), r.get("rep"),
                        "true" if aceito else "false", stat[:60],
                        len(str(txt or "")), vazio, r.get("veredito"), valido,
                        r.get("run_status")])
    R = "PASS" if all(o for _, o, _ in C) else "FAIL"
    # vacina A.0/T09: integridade do relatorio T09 (relido do disco).
    # Interim (--bloco): sem relatorio ainda -> registra PENDENTE sem falhar.
    import hashlib as _hl
    try:
        _txt = REL_T09.read_text(encoding="utf-8")
        _tit = sum(1 for i in range(1, 11) if ("## %d." % i) in _txt)
        _notr = "[truncated" not in _txt
        _sha = _hl.sha256(_txt.encode("utf-8")).hexdigest()
        C.append(("relatorio-integro", _tit == 10 and _notr,
                  "titulos ##1..10=%d/10, sem [truncated=%s, sha256=%s" % (_tit, _notr, _sha)))
    except FileNotFoundError:
        C.append(("relatorio-integro", bool(FILTRO_BLOCO),
                  "relatorio ainda nao emitido (interim --bloco)" if FILTRO_BLOCO
                  else "AUSENTE: relatorio T09 nao encontrado"))
    except Exception as e:
        C.append(("relatorio-integro", False, "falha ao ler relatorio: %s" % e))
    R = "PASS" if all(o for _, o, _ in C) else "FAIL"
    OUT_CHECKS.write_text("T09 checks R1 — A.0 T09b (scripts/t09_analisar.py corrigido)\n"
                          "Originais preservados: t09-checks.txt e MANIFESTO-T09.sha256 inalterados.\n"
                          + "\n".join("[%s] %s: %s" % ("OK" if o else "FAIL", i, d) for i, o, d in C)
                          + "\nresultado: %s (%d/%d)\n" % (R, sum(1 for _, o, _ in C if o), len(C)),
                          encoding="utf-8")
    print("T09 R1 %s checks=%d" % (R, len(C)))
    sys.exit(0 if R == "PASS" else 1)


main()
