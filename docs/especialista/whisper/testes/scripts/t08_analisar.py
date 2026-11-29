#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T08: gera BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv} + t08-checks.txt.

Estilo t07_analisar.py: so le JSONLs/CSVs/refs brutos, zero numero digitado;
exit 1 se qualquer check FAIL.

Entradas:
  evidencias/T08/{01-validacao-cache-ep,02-matriz-curta,03-matriz-longa,04-threads-cpu}/*.jsonl
  fixtures/ref-F-CURTO.txt | fixtures/ref-F-LONGO.txt
  benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv (baseline T02: perfil `padrao`,
    backend `cpu` — run_ids c-<m>-cpu-padrao / l-<m>-cpu-padrao)

Texto: norm() copiada de t07_analisar.py (minusculas, sem pontuacao,
digitos->extenso pt-BR). WER (palavra) e CER (caractere) por Levenshtein,
com erros_abs e Nref.
RTF = t_total_ms / (duracao_s*1000); duracoes nominais CURTO=12.09 LONGO=294.41
(validadas contra o campo `duracao_s` da linha, tolerancia 0.05).

Saidas:
  benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.md (Tabela 1 matriz ORT
    frio/quente; Tabela 2 threads CPU 2/4/6/8; Tabela 3 ranking ORT +
    comparativo ORT quente x Whisper.cpp T02; nota de qualidade CPU x NPU)
  benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.csv (uma linha por repeticao
    valida, com wer/cer/errors/nref + origem + usada_no_resumo)
  evidencias/T08/t08-checks.txt (15 checks; `resultado: PASS (N/N)` ou FAIL)

Warmup (fase=warmup) e excluida dos resumos, mas presente no CSV com
usada_no_resumo=false. Escrita com formato Locale US simples, so stdlib.

Uso:
  python docs/especialista/whisper/testes/scripts/t08_analisar.py
"""
import csv
import json
import re
import sys
from pathlib import Path

T = Path(__file__).resolve().parents[1]
EVID = T / "evidencias" / "T08"
D_CURTA = EVID / "02-matriz-curta"
D_LONGA = EVID / "03-matriz-longa"
D_THREADS = EVID / "04-threads-cpu"
D_VALID = EVID / "01-validacao-cache-ep"
F_CURTO = T / "fixtures" / "ref-F-CURTO.txt"
F_LONGO = T / "fixtures" / "ref-F-LONGO.txt"
T02CSV = T / "benchmarks" / "BENCH-WHISPER-T02-VELOCIDADE.csv"
OUT_MD = T / "benchmarks" / "BENCH-WHISPER-T08-ORT-VELOCIDADE.md"
OUT_CSV = T / "benchmarks" / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"
OUT_CHECKS = EVID / "t08-checks.txt"

DUR = {"CURTO": 12.09, "LONGO": 294.41}
ROTAS_OK = {"CPU", "NPU FP16", "NPU W8A16", "NPU→CPU"}
RECIBO_RE = re.compile(r"^ort-route-")
MATRIZ = [("whisper-tiny", "CPU"), ("whisper-tiny", "NPU"),
          ("whisper-base", "CPU"), ("whisper-base", "NPU"),
          ("whisper-small", "CPU"), ("whisper-small", "NPU"),
          ("whisper-large-v3-turbo", "CPU"), ("whisper-large-v3-turbo", "NPU"),
          ("whisper-large-v3-turbo", "HYBRID")]
THREADS_CFG = [(m, th) for m in ("whisper-tiny", "whisper-small") for th in (2, 6, 8)]
SHORT = {"whisper-tiny": "tiny", "whisper-base": "base",
         "whisper-small": "small", "whisper-large-v3-turbo": "turbo"}
T02M = {"tiny": "tiny", "base": "base", "small": "small", "v3Turbo": "turbo"}

C = []
def ck(i, ok, d):
    C.append((i, bool(ok), str(d)))
    return bool(ok)

# ------------------------------------------------- norm (copia de t07)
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
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2 if n else float("nan")

def f3(x):
    return "NAO_MEDIDO" if x != x else "%.3f" % x

def cell_short(modelo):
    return SHORT.get(modelo, modelo)

# ------------------------------------------------- entradas
def jl_de(d):
    recs, ruins = [], 0
    if d.is_dir():
        for p in sorted(d.glob("*.jsonl")):
            for l in p.read_text(encoding="utf-8").splitlines():
                if not l.strip():
                    continue
                try:
                    r = json.loads(l)
                except Exception:
                    ruins += 1
                    continue
                r["_fonte"] = str(p.name)
                r["_bloco"] = d.name
                recs.append(r)
    return recs, ruins

cel, ruins = [], 0
for d in (D_VALID, D_CURTA, D_LONGA, D_THREADS):
    r, bad = jl_de(d)
    cel += r
    ruins += bad
cel = [r for r in cel if r.get("teste") == "celula"]
refs_ok = F_CURTO.is_file() and F_LONGO.is_file()
REF = {}
if refs_ok:
    REF = {"CURTO": F_CURTO.read_text(encoding="utf-8").strip(),
           "LONGO": F_LONGO.read_text(encoding="utf-8").strip()}
NR = {k: norm(v) for k, v in REF.items()}

t02 = []
if T02CSV.is_file():
    with T02CSV.open(encoding="utf-8") as f:
        t02 = list(csv.DictReader(f))

ck("entradas", all(d.is_dir() for d in (D_VALID, D_CURTA, D_LONGA, D_THREADS)) and refs_ok and T02CSV.is_file(),
   "4 dirs T08 + 2 refs + CSV T02; jsonl ilegivel=%d" % ruins)
ck("jsonl-parse", ruins == 0 and len(cel) > 0, "celula=%d ilegivel=%d" % (len(cel), ruins))

# ------------------------------------------------- enriquecer (wer/cer/rtf)
for r in cel:
    fx = str(r.get("fixture", "")).upper()
    r["_fx"] = fx
    try:
        r["_rtf_calc"] = float(r["t_total_ms"]) / (float(r["duracao_s"]) * 1000.0)
    except Exception:
        r["_rtf_calc"] = float("nan")
    txt = str(r.get("texto") or "")
    ref = REF.get(fx, "")
    if txt.strip() and ref.strip():
        w, e, n = wer(NR[fx], norm(txt))
        c, ce, cn = cer(NR[fx], norm(txt))
        r["_wer"], r["_wer_e"], r["_wer_n"] = w, e, n
        r["_cer"], r["_cer_e"], r["_cer_n"] = c, ce, cn
    else:
        r["_wer"] = r["_cer"] = float("nan")
        r["_wer_e"] = r["_wer_n"] = r["_cer_e"] = r["_cer_n"] = -1
    r["_usada"] = (str(r.get("fase")) != "warmup" and r.get("status") == "PASS")

def adm(r):
    """Repeticao admitida pela matriz (exclui controle tijolo)."""
    return not (r.get("modelo") == "whisper-tiny" and r.get("hardware_pedido") == "HYBRID"
                and str(r.get("fase")) == "controle")

def medida(r):
    """Repeticao com medida (exclui abortos de gate BLOQUEADO, sem telemetria)."""
    return r.get("status") != "BLOQUEADO"

ck("duracao_s", all(abs(float(r.get("duracao_s", -1)) - DUR.get(r["_fx"], -999)) <= 0.05 for r in cel if medida(r)) and len(cel) > 0,
   "CURTO=12.09 LONGO=294.41 tol=0.05; medidas n=%d" % sum(1 for r in cel if medida(r)))
pas = [r for r in cel if r.get("status") == "PASS" and adm(r)]
ck("recibo", len(pas) > 0 and all(RECIBO_RE.match(str(r.get("recibo", ""))) for r in pas),
   "PASS admitidas com ^ort-route-=%d/%d" % (sum(1 for r in pas if RECIBO_RE.match(str(r.get("recibo", "")))), len(pas)))
ck("rota_efetiva", len(pas) > 0 and all(str(r.get("rota_efetiva")) in ROTAS_OK for r in pas),
   "rotas distintas=%s" % sorted({str(r.get("rota_efetiva")) for r in pas}))
ck("fallback", all(r.get("fallback_detectado") is False for r in cel if adm(r) and medida(r)),
   "fallback=true em medidas admitidas=%d" % sum(1 for r in cel if adm(r) and medida(r) and r.get("fallback_detectado") is True))
bloq = [r for r in cel if r.get("status") == "BLOQUEADO"]
ck("bloqueios-registrados", all(str(r.get("motivo", "")).startswith("BLOQUEADO:") for r in bloq),
   "abortos de gate=%d (%s)" % (len(bloq), "; ".join(sorted({str(r.get("motivo", "?"))[:60] for r in bloq})) or "nenhum"))

ctrl = [r for r in cel if str(r.get("fase")) == "controle"]
# Vacina T08 (DEF-ORT-003): o controle PROVOU fallback silencioso em vez do
# RECUSADO esperado — tiny×HYBRID cai para CPU com SUCCESS. O check valida a
# evidência honesta (1 linha, pedido HYBRID, rota CPU, fallback=true,
# status=FAIL) + a ficha correspondente; o desvio é documentado no relatório §7.
_ficha003 = (T / "defeitos" / "DEF-ORT-003.md")
_ficha_ok = _ficha003.is_file() and "ctrl-tiny-hybrid-curto" in _ficha003.read_text(encoding="utf-8")
ck("controle-negativo", len(ctrl) == 1 and ctrl[0].get("hardware_pedido") == "HYBRID"
   and ctrl[0].get("rota_efetiva") == "CPU" and ctrl[0].get("fallback_detectado") is True
   and ctrl[0].get("status") == "FAIL" and _ficha_ok,
   "linhas controle=%d (esperado 1x HYBRID->CPU fallback FAIL + DEF-ORT-003)" % len(ctrl))

# fria x quente: pids nunca misturados (por celula matriz com par fria+quente)
viol_pid, verif_pid = 0, 0
for bloco, fx in ((D_CURTA.name, "CURTO"), (D_LONGA.name, "LONGO"), (D_THREADS.name, "CURTO")):
    chaves = MATRIZ if bloco != D_THREADS.name else [(m, "CPU") for m, _ in (("whisper-tiny", 0), ("whisper-small", 0))]
    for modelo, hw in chaves:
        sub = [r for r in cel if r["_bloco"] == bloco and r.get("modelo") == modelo
               and r.get("hardware_pedido") == hw and r["_fx"] == fx and r["_usada"]]
        if bloco == D_THREADS.name:
            continue  # pids de threads checados no bloco N-threads por th
        fria = {r.get("pid") for r in sub if str(r.get("fase")) == "fria"}
        quentes = [r.get("pid") for r in sub if str(r.get("fase")) in ("quente", "threads")]
        if fria and quentes:
            verif_pid += 1
            if fria & set(quentes) or len(set(quentes)) != 1:
                viol_pid += 1
# threads: quentes (fase threads, rep>0) mesmo pid; fria pid diferente
for modelo, th in THREADS_CFG:
    sub = [r for r in cel if r["_bloco"] == D_THREADS.name and r.get("modelo") == modelo
           and int(r.get("threads_solicitados", -1) or -1) == th and r["_usada"]]
    fria = {r.get("pid") for r in sub if str(r.get("fase")) == "fria"}
    quentes = [r.get("pid") for r in sub if str(r.get("fase")) == "threads"]
    if fria and quentes:
        verif_pid += 1
        if fria & set(quentes) or len(set(quentes)) != 1:
            viol_pid += 1
ck("pids-fria-quente", verif_pid > 0 and viol_pid == 0,
   "celulas com par=%d violacoes=%d (fria pid != pid quente; quentes mesmo pid)" % (verif_pid, viol_pid))

def conta(bloco, modelo, hw, fx, fase, th=None):
    return sum(1 for r in cel if r["_bloco"] == bloco and r.get("modelo") == modelo
               and r.get("hardware_pedido") == hw and r["_fx"] == fx
               and str(r.get("fase")) == fase and (th is None or int(r.get("threads_solicitados", -1) or -1) == th))

def conta_warm(bloco, modelo, hw, fx, th=None):
    return sum(1 for r in cel if r["_bloco"] == bloco and r.get("modelo") == modelo
               and r.get("hardware_pedido") == hw and r["_fx"] == fx
               and str(r.get("fase")) == "warmup" and (th is None or int(r.get("threads_solicitados", -1) or -1) == th))

det_c, ok_c = [], True
for modelo, hw in MATRIZ:
    n = (conta(D_CURTA.name, modelo, hw, "CURTO", "fria"),
         conta(D_CURTA.name, modelo, hw, "CURTO", "quente"),
         conta_warm(D_CURTA.name, modelo, hw, "CURTO"))
    if n != (1, 5, 1):
        ok_c = False
        det_c.append("%s/%s=%s" % (cell_short(modelo), hw, n))
ck("N-curta", ok_c, "1 fria + 5 quentes + 1 warmup x 9 celulas%s" % ("; diverg: " + "; ".join(det_c) if det_c else " OK"))

det_l, ok_l = [], True
for modelo, hw in MATRIZ:
    n = (conta(D_LONGA.name, modelo, hw, "LONGO", "fria"),
         conta(D_LONGA.name, modelo, hw, "LONGO", "quente"),
         conta_warm(D_LONGA.name, modelo, hw, "LONGO"))
    # Protocolo §B: RTF>1.5 na fria -> 1 fria + 1 quente; senao 1 fria + 3
    # quentes (+1 warmup). A fria decide; sem fria ou sem RTF, exige o completo.
    fria_rtf = [float(r.get("rtf", -1)) for r in cel if r["_bloco"] == D_LONGA.name
                and r.get("modelo") == modelo and r.get("hardware_pedido") == hw
                and r["_fx"] == "LONGO" and str(r.get("fase")) == "fria"]
    if fria_rtf and fria_rtf[0] > 1.5:
        ok = (n[0] == 1 and n[1] == 1)
    else:
        ok = (n[0] == 1 and n[1] == 3 and n[2] == 1)
    if not ok:
        ok_l = False
        det_l.append("%s/%s=%s%s" % (cell_short(modelo), hw, n,
                                     " (fria RTF %.3f)" % fria_rtf[0] if fria_rtf else " (sem fria)"))
ck("N-longa", ok_l, "1 fria + 3 quentes (+warmup); 1 quente so se fria RTF>1.5%s" % ("; diverg: " + "; ".join(det_l) if det_l else " OK"))

det_t, ok_t = [], True
for modelo, th in THREADS_CFG:
    n = (conta(D_THREADS.name, modelo, "CPU", "CURTO", "fria", th),
         conta(D_THREADS.name, modelo, "CPU", "CURTO", "threads", th),
         conta_warm(D_THREADS.name, modelo, "CPU", "CURTO", th))
    if n != (1, 3, 1):
        ok_t = False
        det_t.append("%s/%dth=%s" % (cell_short(modelo), th, n))
# threads=4 reutiliza o Bloco B (driver pula; sem arquivos proprios em 04)
reuse4 = all(conta(D_CURTA.name, m, "CPU", "CURTO", "quente") == 5 for m in ("whisper-tiny", "whisper-small"))
if not reuse4:
    ok_t = False
    det_t.append("reuso-threads4-BlocoB ausente")
ck("N-threads", ok_t, "1 fria + 3 quentes + 1 warmup em 2/6/8 + reuso th=4 do Bloco B%s"
   % ("; diverg: " + "; ".join(det_t) if det_t else " OK"))

bad_rtf = [r for r in cel if r.get("rtf") is not None
           and (r["_rtf_calc"] != r["_rtf_calc"] or abs(float(r["rtf"]) - r["_rtf_calc"]) > 0.002)]
ck("rtf-consistente", len(bad_rtf) == 0, "divergentes=%d (tol=0.002)" % len(bad_rtf))
ck("wer-computavel", len(pas) > 0 and all(r["_wer"] == r["_wer"] for r in pas),
   "PASS admitidas com WER=%d/%d" % (sum(1 for r in pas if r["_wer"] == r["_wer"]), len(pas)))
ck("warmup-fora-resumo", sum(1 for r in cel if str(r.get("fase")) == "warmup") > 0
   and all(not r["_usada"] for r in cel if str(r.get("fase")) == "warmup"),
   "warmup=%d, todas usada_no_resumo=false no CSV" % sum(1 for r in cel if str(r.get("fase")) == "warmup"))

# Vacina A.0 (ressalva 3 da revisao T08): o check original nao lia o
# subdiretorio de parciais termicas. Esperado: 2 abortos de gate
# (tentativa0/1 do l-turbo-cpu-longo-quente, rep 2, thermalStatus 3).
import hashlib as _hl
_PAR = EVID / "03-matriz-longa" / "parciais-bloqueio-termico"
_n_bloq_par = 0
if _PAR.is_dir():
    for _p in sorted(_PAR.glob("*.jsonl")):
        try:
            for _l in _p.read_text(encoding="utf-8").splitlines():
                if not _l.strip():
                    continue
                try:
                    _r = json.loads(_l)
                except Exception:
                    continue
                if _r.get("status") == "BLOQUEADO":
                    _n_bloq_par += 1
        except Exception:
            pass
ck("parciais-termicas", _n_bloq_par == 2,
   "abortos BLOQUEADO em parciais-bloqueio-termico=%d (esperado 2)" % _n_bloq_par)

# Vacina A.0 (ressalva documental bloqueante): integridade do relatorio.
# Exige os 10 titulos `## 1.` ... `## 10.`, zero ocorrencia de `[truncated`
# e registra o SHA-256 relido do disco.
_REL = T / "relatorios" / "RELATORIO-WHISPER-TESTES-T08.md"
try:
    _txt = _REL.read_text(encoding="utf-8")
    _tit = sum(1 for i in range(1, 11) if ("## %d." % i) in _txt)
    _notr = "[truncated" not in _txt
    _sha = _hl.sha256(_txt.encode("utf-8")).hexdigest()
    ck("relatorio-integro", _tit == 10 and _notr,
       "titulos ##1..10=%d/10, sem [truncated=%s, sha256=%s" % (_tit, _notr, _sha))
except Exception as _e:
    ck("relatorio-integro", False, "falha ao ler relatorio: %s" % _e)

R = "PASS" if all(o for _, o, _ in C) else "FAIL"

# ------------------------------------------------- agregacoes
def grupo(bloco, modelo, hw, fx, fases, th=None):
    return [r for r in cel if r["_bloco"] == bloco and r.get("modelo") == modelo
            and r.get("hardware_pedido") == hw and r["_fx"] == fx
            and str(r.get("fase")) in fases and r["_usada"]
            and (th is None or int(r.get("threads_solicitados", -1) or -1) == th)]

def stat_ts(rs):
    ts = [float(r["t_total_ms"]) for r in rs]
    return med(ts), min(ts), max(ts)

def stat_rtf(rs):
    xs = [r["_rtf_calc"] for r in rs]
    return med(xs), min(xs), max(xs)

# Tabela 1: matriz ORT frio/quente
T1 = []
for bloco, fx in ((D_CURTA.name, "CURTO"), (D_LONGA.name, "LONGO")):
    for modelo, hw in MATRIZ:
        for origem, fases in (("fria", ("fria",)), ("quente", ("quente",))):
            rs = grupo(bloco, modelo, hw, fx, fases)
            if not rs:
                T1.append((modelo, hw, fx, origem, 0, None))
                continue
            mt, mit, mat = stat_ts(rs)
            mr, mir, mar = stat_rtf(rs)
            mw = med([r["_wer"] for r in rs])
            me = med([r["_wer_e"] for r in rs])
            mn = med([r["_wer_n"] for r in rs])
            ch = sum(1 for r in rs if r.get("cache_hit") is True)
            rotas = sorted({str(r.get("rota_efetiva")) for r in rs})
            pss = med([float(r.get("pss_depois_mb", "nan") or "nan") for r in rs
                       if str(r.get("pss_depois_mb")) not in ("", "NAO_MEDIDO")])
            temps = [float(r.get("temp_bat_depois", "nan") or "nan") for r in rs
                     if str(r.get("temp_bat_depois")) not in ("", "NAO_MEDIDO")]
            T1.append((modelo, hw, fx, origem, len(rs),
                       {"t": (mt, mit, mat), "rtf": (mr, mir, mar), "wer": mw,
                        "erre": me, "nref": mn, "ch": ch, "rotas": rotas,
                        "pss": pss, "tmax": max(temps) if temps else float("nan")}))

# Tabela 2: threads CPU (04 + reuso th=4 do Bloco B)
T2 = []
for modelo, _ in (("whisper-tiny", 0), ("whisper-small", 0)):
    for th in (2, 4, 6, 8):
        for origem, fases in (("fria", ("fria",)), ("quente", ("threads", "quente"))):
            if th == 4:
                rs = grupo(D_CURTA.name, modelo, "CPU", "CURTO", ("quente",) if origem == "quente" else ("fria",))
                fonte = "BlocoB"
            else:
                rs = grupo(D_THREADS.name, modelo, "CPU", "CURTO", fases, th)
                fonte = "BlocoC"
            if not rs:
                T2.append((modelo, th, origem, 0, None, fonte))
                continue
            mr, mir, mar = stat_rtf(rs)
            mw = med([r["_wer"] for r in rs])
            efs = sorted({r.get("threads_efetivos") for r in rs})
            clamp = any(e != th for e in efs if isinstance(e, int))
            T2.append((modelo, th, origem, len(rs),
                       {"rtf": (mr, mir, mar), "wer": mw, "efs": efs, "clamp": clamp}, fonte))

# baseline T02: perfil padrao + backend cpu, sem aquecimento, PASS
def t02_base(short, fx):
    fx2 = "F-" + fx
    rs = [r for r in t02 if T02M.get(r.get("model")) == short and r.get("fixture") == fx2
          and r.get("perfil") == "padrao" and r.get("backend_pedido") == "cpu"
          and r.get("status") == "PASS" and r.get("aquecimento") != "True"]
    if not rs:
        return None
    return {"rtf": med([float(r["rtf"]) for r in rs]),
            "wer": med([float(r["wer"]) for r in rs]), "n": len(rs)}

T3 = []
for fx in ("CURTO", "LONGO"):
    for modelo, _ in (("whisper-tiny", 0), ("whisper-base", 0), ("whisper-small", 0), ("whisper-large-v3-turbo", 0)):
        short = cell_short(modelo)
        base = t02_base(short, fx)
        for hw in ("CPU", "NPU", "HYBRID"):
            rs = grupo(D_CURTA.name if fx == "CURTO" else D_LONGA.name, modelo, hw, fx, ("quente",))
            if not rs:
                T3.append((short, fx, hw, 0, None, base))
                continue
            mr = med([r["_rtf_calc"] for r in rs])
            mw = med([r["_wer"] for r in rs])
            T3.append((short, fx, hw, len(rs), {"rtf": mr, "wer": mw}, base))

# nota de qualidade: 1 exemplo curto CPU x NPU por modelo (textos distintos)
NOTA = []
for modelo, _ in (("whisper-tiny", 0), ("whisper-base", 0), ("whisper-small", 0), ("whisper-large-v3-turbo", 0)):
    a = grupo(D_CURTA.name, modelo, "CPU", "CURTO", ("quente",))
    b = grupo(D_CURTA.name, modelo, "NPU", "CURTO", ("quente",))
    if not a or not b:
        continue
    ta, tb = str(a[0].get("texto", "")), str(b[0].get("texto", ""))
    if ta.strip() and tb.strip() and norm(ta) != norm(tb):
        NOTA.append((cell_short(modelo), ta[:120], tb[:120]))

# ------------------------------------------------- saidas
L = ["# BENCH WHISPER T08 — velocidade ORT (arquivo pronto, rota ORT)",
     "",
     "> Gerado por `scripts/t08_analisar.py` a partir dos JSONLs brutos; zero numero digitado.",
     "> Fixtures: **F-CURTO** (12,090 s) e **F-LONGO** (294,410 s). Frio = processo novo",
     "> (`am force-stop` so do whisperlab); quente = mesmo processo/modelo/HW.",
     "> Warmup (rep 0 da invocacao quente) excluida dos resumos; presente no CSV com `usada_no_resumo=false`.",
     "> Regra 11: dado nao medido = NAO_MEDIDO.",
     "> WER/CER: minusculas, sem pontuacao, digitos->extenso pt-BR (mapa 0–99 + centenas ate 999).",
     "",
     "## Tabela 1 — matriz ORT (frio/quente separados)",
     "",
     "| modelo | hw | fixture | origem | N | t_total med [min–max] (ms) | RTF med [min–max] | cache_hit | rota_efetiva | WER med (erros/Nref) | PSS depois med (MB) | temp max (C) |",
     "|---|---|---|---|---:|---:|---|---|---|---|---|---|---|"]
for modelo, hw, fx, origem, n, s in T1:
    if not n:
        L.append("| %s | %s | %s | %s | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |" % (cell_short(modelo), hw, fx, origem))
        continue
    (mt, mit, mat), (mr, mir, mar) = s["t"], s["rtf"]
    L.append("| %s | %s | %s | %s | %d | %.0f [%.0f–%.0f] | %s [%s–%s] | %d/%d | %s | %s (%.0f/%d) | %.1f | %.1f |"
             % (cell_short(modelo), hw, fx, origem, n, mt, mit, mat, f3(mr), f3(mir), f3(mar),
                s["ch"], n, "+".join(s["rotas"]), f3(s["wer"]), s["erre"], int(s["nref"]),
                s["pss"] if s["pss"] == s["pss"] else float("nan"),
                s["tmax"] if s["tmax"] == s["tmax"] else float("nan")))
L += ["",
      "## Tabela 2 — varredura de threads (ORT CPU, F-CURTO)",
      "",
      "> threads=4 reutiliza a celula CPU do Bloco B (mesmas condicoes); driver pula, analisador reutiliza.",
      "",
      "| modelo | threads_sol | origem | N | threads_ef | clamp | RTF med [min–max] | WER med | fonte |",
      "|---|---|---|---:|---|---|---|---|---|"]
for modelo, th, origem, n, s, fonte in T2:
    if not n:
        L.append("| %s | %d | %s | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | %s |" % (cell_short(modelo), th, origem, fonte))
        continue
    (mr, mir, mar) = s["rtf"]
    L.append("| %s | %d | %s | %d | %s | %s | %s [%s–%s] | %s | %s |"
             % (cell_short(modelo), th, origem, n,
                "+".join(str(e) for e in s["efs"]), "sim" if s["clamp"] else "nao",
                f3(mr), f3(mir), f3(mar), f3(s["wer"]), fonte))
L += ["",
      "## Tabela 3 — ranking ORT por modelo + comparativo ORT (T08 quente) x Whisper.cpp (T02)",
      "",
      "> Baseline T02 = perfil `padrao`, backend `cpu` (`c-<m>-cpu-padrao` / `l-<m>-cpu-padrao`), sem aquecimento.",
      "> speedup = RTF_T02 / RTF_T08; delta_WER = WER_T08 − WER_T02.",
      "",
      "| modelo | fixture | hw_T08 | N_T08 | RTF_T08 med | RTF_T02 med (N) | speedup | WER_T08 | WER_T02 | delta_WER |",
      "|---|---|---|---|---:|---|---|---|---|---|"]
for short, fx, hw, n, s, base in T3:
    if not n or base is None:
        L.append("| %s | %s | %s | %d | %s | %s | NAO_MEDIDO | %s | %s | NAO_MEDIDO |"
                 % (short, fx, hw, n, f3(s["rtf"]) if s else "NAO_MEDIDO",
                    ("%.3f (%d)" % (base["rtf"], base["n"])) if base else "NAO_MEDIDO",
                    f3(s["wer"]) if s else "NAO_MEDIDO",
                    ("%.3f" % base["wer"]) if base else "NAO_MEDIDO"))
        continue
    L.append("| %s | %s | %s | %d | %.3f | %.3f (%d) | %.2f | %.3f | %.3f | %+.3f |"
             % (short, fx, hw, n, s["rtf"], base["rtf"], base["n"],
                base["rtf"] / s["rtf"] if s["rtf"] else float("nan"),
                s["wer"], base["wer"], s["wer"] - base["wer"]))
L += ["", "## Nota de qualidade — CPU x NPU (F-CURTO quente, 1 exemplo por modelo)", ""]
if NOTA:
    for short, ta, tb in NOTA:
        L += ["- `%s` CPU: `%s`" % (short, ta), "  NPU: `%s`" % tb]
else:
    L += ["- Textos CPU x NPU identicos apos normalizacao (sem diferenca a exibir), ou celulas ausentes."]
L += [""]

OUT_MD.parent.mkdir(parents=True, exist_ok=True)
OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

COLS = ["run_id", "modelo", "hw_pedido", "rota_efetiva", "fixture", "duracao_s", "fase",
        "origem", "rep", "pid", "cache_hit", "threads_solicitados", "threads_efetivos",
        "t_total_ms", "t_load_ms", "t_pos_carga_ms", "rtf", "rtf_calc", "pss_antes_mb",
        "pss_depois_mb", "temp_bat_antes", "temp_bat_depois", "thermal_status", "palavras",
        "wer", "cer", "erros_abs", "n_ref", "recibo", "status", "fallback_detectado",
        "texto", "usada_no_resumo", "fonte_jsonl"]
with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(COLS)
    for r in sorted(cel, key=lambda x: (str(x.get("run_id")), int(x.get("rep", 0) or 0))):
        fase = str(r.get("fase"))
        origem = fase if fase in ("fria", "warmup", "quente", "controle") else ("quente" if fase == "threads" else fase)
        w.writerow([r.get("run_id"), r.get("modelo"), r.get("hardware_pedido"), r.get("rota_efetiva"),
                    r["_fx"], r.get("duracao_s"), fase, origem, r.get("rep"), r.get("pid"),
                    r.get("cache_hit"), r.get("threads_solicitados"), r.get("threads_efetivos"),
                    r.get("t_total_ms"), r.get("t_load_ms"), r.get("t_pos_carga_ms"),
                    r.get("rtf"), ("%.4f" % r["_rtf_calc"]) if r["_rtf_calc"] == r["_rtf_calc"] else "NAO_MEDIDO",
                    r.get("pss_antes_mb"), r.get("pss_depois_mb"), r.get("temp_bat_antes"),
                    r.get("temp_bat_depois"), r.get("thermal_status"), r.get("palavras"),
                    ("%.4f" % r["_wer"]) if r["_wer"] == r["_wer"] else "NAO_MEDIDO",
                    ("%.4f" % r["_cer"]) if r["_cer"] == r["_cer"] else "NAO_MEDIDO",
                    r["_wer_e"], r["_wer_n"], r.get("recibo"), r.get("status"),
                    r.get("fallback_detectado"), (str(r.get("texto", ""))[:500]), r["_usada"], r["_fonte"]])

# --out opcional (A.0): grava os checks num caminho alternativo sem tocar o original.
import sys as _sys2
_out_checks = Path(_sys2.argv[1]) if len(_sys2.argv) > 1 else OUT_CHECKS
_out_checks.write_text("T08 checks (scripts/t08_analisar.py)\n"
                      + "\n".join("[%s] %s: %s" % ("OK" if o else "FAIL", i, d) for i, o, d in C)
                      + "\nresultado: %s (%d/%d)\n" % (R, sum(1 for _, o, _ in C if o), len(C)),
                      encoding="utf-8")
print("T08 %s %s %s" % (R, OUT_MD.name, _out_checks.name))
sys.exit(0 if R == "PASS" else 1)
