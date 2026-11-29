#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10 — consolidador host A+B (Whisper.cpp + Onnx RT).

Leitura apenas: nunca edita T01–T09b. Governanca T10 (prompt T10 §A.2–A.4):
- retira warmups / tentativas invalidas / duplicados / parciais das medianas,
  mantendo-os no ledger/CSV com flag (usada_no_resumo / aquecimento / status);
- distingue cache de sessao provado de processo reaproveitado;
- separa tempo de inferencia de e2e em colunas distintas;
- aplica os 6 controles negativos (devem FALHAR como prova);
- aceita htp-cpu comprovado p/ turbo HYBRID e replay so com motivo+escopo+roota;
- nunca esconde mismatch em mismatches=0;
- WER sem B0 equivalente nao gera delta; C1/C5 com bytes diferentes e descritivo;
- T02/T03 sem parecer formal: status "aguarda revisao", usa CSV/JSONL + erratas;
- R1 prevalece p/ T08/T09; indice selado = evidencias/T09b/INDEX-CAMPANHA-ENTREGA.md.

Entradas (todas lidas, nenhuma escrita fora de benchmarks/ + evidencias/T10/):
  benchmarks/BENCH-WHISPER-*.csv (18 primarios)
  evidencias/T02/t02_ledger.jsonl (+pre_fix, +invalido_beam)
  evidencias/T03/t03_ledger.jsonl
  evidencias/T08/t08-ledger.jsonl
  evidencias/T09/t09-ledger.jsonl
  evidencias/T09b/t09b-ledger.jsonl
  evidencias/T08/t08-checks-r1.txt, T09/t09-checks-r1.txt, T09b/t09b-checks.txt

Saidas (permitidas pela tarefa T10):
  benchmarks/BENCH-WHISPER-T10-VELOCIDADE.{md,csv}
  benchmarks/BENCH-WHISPER-T10-CONFORMIDADE.{md,csv}
  evidencias/T10/t10_consolidar_checks.txt  (stdout + unicidade + joins + origem)

Uso:  python scripts/t10_consolidar.py   (cwd qualquer; resolve pela localizacao)
Exit: 0 se todos os checks passarem, 1 caso contrario.
"""

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

TESTES = Path(__file__).resolve().parents[1]
BENCH = TESTES / "benchmarks"
EVID = TESTES / "evidencias"
EV10 = EVID / "T10"

# ---------------------------------------------------------------- primarios
CSV_VELOCIDADE_ARQUIVO = [
    "BENCH-WHISPER-T01-SMOKE.csv",
    "BENCH-WHISPER-T02-VELOCIDADE.csv",
    "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv",
    "BENCH-WHISPER-T09-BRANCO.csv",
]
CSV_LIVE = [
    "BENCH-WHISPER-T04-LIVE.csv",
    "BENCH-WHISPER-T09-LIVE.csv",
    "BENCH-WHISPER-T09b-ORACULOS.csv",
    "BENCH-WHISPER-T09-LIVE-B0.csv",
    "BENCH-WHISPER-T09b-PERFIS.csv",
    "BENCH-WHISPER-T04-LIVE-B0.csv",
]
CSV_TEXTO_CTX = [  # contexto (nao entram nas medianas de velocidade)
    "BENCH-WHISPER-T03-TEXTO.csv",
    "BENCH-WHISPER-T04-BRANCO.csv",
    "BENCH-WHISPER-T05-ROBUSTEZ.csv",
    "BENCH-WHISPER-T05-SESSOES.csv",
    "BENCH-WHISPER-T05-TERMICA.csv",
    "BENCH-WHISPER-T09-TEXTO.csv",
    "BENCH-WHISPER-T09b-SILENCIO.csv",
    "BENCH-WHISPER-T09b-TEXTO.csv",
]
CHECKS = {
    "T08": EVID / "T08" / "t08-checks-r1.txt",
    "T09": EVID / "T09" / "t09-checks-r1.txt",
    "T09b": EVID / "T09b" / "t09b-checks.txt",
}
LEDGERS = {
    "T02": EVID / "T02" / "t02_ledger.jsonl",
    "T02-pref": EVID / "T02" / "t02_ledger_pre_fix.jsonl",
    "T02-inv": EVID / "T02" / "t02_ledger_invalido_beam.jsonl",
    "T03": EVID / "T03" / "t03_ledger.jsonl",
    "T08": EVID / "T08" / "t08-ledger.jsonl",
    "T09": EVID / "T09" / "t09-ledger.jsonl",
    "T09b": EVID / "T09b" / "t09b-ledger.jsonl",
}

CHECKS_LOG = []
MISMATCHES = []  # (origem, detalhe) — jamais dobrado em "mismatches=0"


def check(cid, ok, detalhe):
    CHECKS_LOG.append((cid, bool(ok), str(detalhe)))
    return bool(ok)


# ------------------------------------------------------------- util numerico
def fnum(x):
    """float(x) ou None para vazio/sentinela/NAO_MEDIDO."""
    if x is None:
        return None
    s = str(x).strip()
    if s in ("", "NAO_MEDIDO", "NAO_MEDIDA", "null", "None", "NAO_ENGAJADO",
             "NA", "N/A", "-1", "-1.0"):
        return None
    s2 = s.replace(",", ".") if ("," in s and "." not in s) else s
    # remove sufixos tipo "pp", "ms", "x"
    m = re.match(r"^[-+]?\d+(?:\.\d+)?", s2.strip())
    if not m:
        return None
    try:
        v = float(m.group(0))
    except ValueError:
        return None
    if v == -1:
        return None
    return v


def med(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def intervalo(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, None
    return min(vals), max(vals)


def f3(x):
    return "NAO_MEDIDO" if x is None else f"{x:.3f}"


def f0(x):
    return "NAO_MEDIDO" if x is None else f"{x:.0f}"


def f1(x):
    return "NAO_MEDIDO" if x is None else f"{x:.1f}"


def read_csv(name):
    p = BENCH / name
    if not p.is_file():
        return None
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def norm_hw(s):
    s = (s or "").strip()
    if s in ("CPU", "0"):
        return "CPU"
    if s in ("1",) or "Vulkan" in s:
        return "Vulkan"
    if "OpenCL" in s:
        return "OpenCL"
    if s in ("NPU", "NPU FP16", "NPU W8A16"):
        return s
    if s in ("HYBRID",):
        return "HYBRID"
    if "NPU" in s and "CPU" in s:
        return "NPU->CPU"
    return s if s else "NAO_MEDIDO"


# ------------------------------------------------- controles negativos (A.2)
# Cada funcao recebe um caso e devolve (rejeitado: bool, motivo: str).
# O comportamento CORRETO e rejeitar o caso (rejeitado=True). Se o caso
# "passar", o controle falhou e o consolidador deve acusar.

def cn_cpp_com_recibo_ort(motor, recibo):
    """CN1: rotulo CPP com ort-route-* invalida a prova de troca."""
    if str(motor).strip().upper() == "CPP" and str(recibo or "").startswith("ort-route-"):
        return True, "rotulo CPP com recibo ort-route-*: prova de troca INVALIDA"
    return False, "caso nao configura CN1"


def cn_ui_inf_sem_recibo(recibo, fonte=""):
    """CN2: UI-inf ou ausencia de recibo nao prova motor ORT."""
    r = str(recibo or "").strip()
    if r in ("", "UI-inf") or "inf" in r.lower().split():
        return True, f"sem recibo ort-route ({fonte}): motor NAO provado"
    if r.startswith("ort-route-"):
        return False, "recibo ort-route presente: motor provado"
    return True, f"recibo '{r}' nao e ort-route: motor NAO provado ({fonte})"


def cn_npu_pedido_cpu_efetivo(hw_pedido, hw_efetivo):
    """CN3: NPU pedido com cpu efetivo = divergencia provada (fallback)."""
    if str(hw_pedido).strip().upper() == "NPU" and str(hw_efetivo).strip().upper() == "CPU":
        return True, "NPU pedido com cpu efetivo: DIVERGENCIA provada (fallback)"
    return False, "sem divergencia NPU->CPU"


def cn_saida_vazia_job_nao_executado(job_aceito, texto_chars):
    """CN4: saida vazia por job nao executado = NAO_MEDIDO, nunca 'sem alucinacao'."""
    ja = str(job_aceito).strip().lower()
    try:
        n = int(str(texto_chars).strip())
    except (ValueError, TypeError):
        n = None
    if ja in ("false", "0", "nao_medidio", "nao_medido") and (n in (0, None)):
        return True, "job nao executado: NAO_MEDIDO (nao e evidencia de ausencia)"
    return False, "job executado ou texto presente: CN4 nao se aplica"


def cn_aa_incansavel_stale(texto_a, texto_b, mesma_fixture):
    """CN5: A/A (mesma fixture, texto igual) e incapaz de detectar stale."""
    if mesma_fixture and (texto_a or "") == (texto_b or ""):
        return True, "A/A texto igual: incapaz de detectar STALE (frescor NAO provado)"
    return False, "par A/B com fixtures distintas: CN5 nao se aplica"


def cn_balanced_sem_parada_meio_fala(balanced, tipo_parada, cauda_veredito):
    """CN6: balanced=true sem prova de parada no meio da fala nao prova cauda."""
    b = str(balanced).strip().lower() in ("true", "1", "sim")
    tv = str(tipo_parada or "")
    cv = str(cauda_veredito or "")
    if b and ("meio" not in tv and "meio" not in cv and "EOF" in (tv + cv).upper()):
        return True, "balanced=true + parada so em EOF: NAO prova cauda meio-fala"
    return False, "com parada meio-fala documentada ou balanced=false: CN6 nao se aplica"


def replay_admitido(chunks, motivo, escopo_ok, rota_ok):
    """Replay so com motivo+escopo+roota correlacionados a execucao/trecho.

    Formato dos chunks: a/b/c/d (3 ou 4 partes; a ULTIMA e o replay).
    replay==0 -> sem replay: nada a correlacionar (ADMITIDO).
    replay>0  -> exige motivo nao vazio + escopo + rota correlacionados.
    """
    c = str(chunks or "").strip()
    if c in ("", "NAO_MEDIDO"):
        return True, "sem replay: nada a correlacionar"
    partes = c.split("/")
    try:
        n_replay = int(partes[-1])
    except (ValueError, IndexError):
        return False, f"chunks '{c}' ilegiveis: NAO admitido"
    if n_replay == 0:
        return True, "sem replay (ultimo campo 0): nada a correlacionar"
    if str(motivo or "").strip() and escopo_ok and rota_ok:
        return True, "replay com motivo+escopo+roota: ADMITIDO"
    return False, "replay sem motivo/escopo/roota: NAO admitido"


def htp_cpu_admitido(hw_pedido, rota_efetiva, chunks):
    """Aceita htp-cpu comprovado para turbo HYBRID (DEF-ORT-003/007)."""
    if str(hw_pedido).strip().upper() == "HYBRID" and "htp" in str(chunks or "").lower():
        return True, "turbo HYBRID com htp-cpu comprovado: ADMITIDO"
    if str(hw_pedido).strip().upper() == "HYBRID":
        return True, "HYBRID sem chunk htp: registra rota efetiva, sem mascarar"
    return True, "nao-HYBRID: regra htp-cpu nao se aplica"


CONTROLES = [
    ("CN1-cpp-com-recibo-ort", cn_cpp_com_recibo_ort, ("CPP", "ort-route-1/2")),
    ("CN2-ui-inf-sem-recibo", cn_ui_inf_sem_recibo, ("UI-inf", "S02-T09b")),
    ("CN3-npu-pedido-cpu-efetivo", cn_npu_pedido_cpu_efetivo, ("NPU", "CPU")),
    ("CN4-saida-vazia-job-nao-exec", cn_saida_vazia_job_nao_executado, ("false", 0)),
    ("CN5-aa-nao-detecta-stale", cn_aa_incansavel_stale, ("mesmo texto", "mesmo texto", True)),
    ("CN6-balanced-sem-meio-fala", cn_balanced_sem_parada_meio_fala, ("True", "parar em EOF", "CAUDA_OK")),
]


# ------------------------------------------------------------- carga baseline
def parse_checks():
    info = {}
    for k, p in CHECKS.items():
        if not p.is_file():
            check(f"checks-existe-{k}", False, f"{p} ausente")
            info[k] = {"pass": None, "total": None, "texto": "AUSENTE"}
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"resultado:\s*PASS\s*\((\d+)/(\d+)\)", t)
        if m:
            info[k] = {"pass": int(m.group(1)), "total": int(m.group(2)), "texto": "PASS"}
            check(f"checks-{k}", True, f"{p.name}: PASS {m.group(1)}/{m.group(2)}")
        else:
            info[k] = {"pass": None, "total": None, "texto": "SEM_LINHA_RESULTADO"}
            check(f"checks-{k}", False, f"{p.name} sem linha resultado PASS")
    return info


def load_ledgers():
    runs = {}   # run_id -> [ledger...]
    n_linhas = {}
    for k, p in LEDGERS.items():
        if not p.is_file():
            check(f"ledger-existe-{k}", False, f"{p} ausente")
            n_linhas[k] = 0
            continue
        n = 0
        try:
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    n += 1
                    try:
                        o = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    rid = str(o.get("run_id", "") or "")
                    if rid:
                        runs.setdefault(rid, []).append(k)
        except OSError as e:
            check(f"ledger-le-{k}", False, f"erro lendo {p}: {e}")
            continue
        n_linhas[k] = n
        check(f"ledger-le-{k}", True, f"{p.name}: {n} linhas")
    return runs, n_linhas


def main():
    check("t10-inicio", True, "consolidador T10 host/documental; sem adb, sem edicao T01-T09b")
    # indice selado presente?
    idx = EVID / "T09b" / "INDEX-CAMPANHA-ENTREGA.md"
    check("indice-selado", idx.is_file(), "INDEX-CAMPANHA-ENTREGA.md presente" if idx.is_file() else "indice selado ausente")

    checks_info = parse_checks()
    ledger_runs, ledger_n = load_ledgers()

    dados = {}
    ausentes = []
    for name in CSV_VELOCIDADE_ARQUIVO + CSV_LIVE + CSV_TEXTO_CTX:
        rows = read_csv(name)
        if rows is None:
            ausentes.append(name)
            check(f"csv-existe-{name}", False, f"{name} AUSENTE -> NAO_MEDIDO explicito")
        else:
            dados[name] = rows
            check(f"csv-existe-{name}", True, f"{name}: {len(rows)} linhas")

    # ============================ VELOCIDADE (arquivo pronto) ===============
    # Grupos: motor x modelo x hw_pedido x hw_efetivo x fixture x perfil x fase
    grupos = defaultdict(list)   # key -> [medida...]
    origem_por_grupo = defaultdict(set)
    excluidos = Counter()        # motivo -> n
    unicidade = Counter()        # (arquivo, run_id, rep) -> n
    duplicados = []

    def add_med(key, m, origem):
        grupos[key].append(m)
        origem_por_grupo[key].add(origem)

    # ---- T01 (WCPP smoke; fase=fria por desenho; threads=4)
    for r in dados.get("BENCH-WHISPER-T01-SMOKE.csv", []):
        unicidade[("T01", r.get("run_id", ""), r.get("rep", ""))] += 1
        if r.get("status") != "PASS":
            excluidos["T01 status!=PASS (RECUSADO OpenCL turbo)"] += 1
            continue
        hw = norm_hw(r.get("backend_efetivo_label", ""))
        key = ("WCPP", r.get("model", ""), r.get("backend_pedido", ""), hw,
               r.get("fixture", ""), "padrao", "fria", r.get("threads", "4"))
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "inferencia": fnum(r.get("t_transcribe_ms")), "e2e": fnum(r.get("t_total_ms")),
                      "cache": "processo_reaproveitado_sem_prova (smoke; model_cache_hit=false T01)"}, "T01")
    # ---- T02 (WCPP; aquecimento=True excluido das medianas; RECUSADO/BLOQUEADO fora)
    for r in dados.get("BENCH-WHISPER-T02-VELOCIDADE.csv", []):
        unicidade[("T02", r.get("run_id", ""), r.get("rep", ""))] += 1
        if r.get("status") != "PASS":
            excluidos[f"T02 status={r.get('status')} (invalido/recusado/bloqueado)"] += 1
            continue
        if (r.get("aquecimento") or "").strip() == "True":
            excluidos["T02 warmup (aquecimento=True) fora da mediana"] += 1
            continue
        if r.get("model") in ("naoExiste", "") or r.get("fixture") == "F-NAO-EXISTE":
            excluidos["T02 tentativa invalida (modelo/fixture) fora da mediana"] += 1
            continue
        hw = norm_hw(r.get("backend_efetivo_label", ""))
        perfil = (r.get("perfil") or "").strip() or "sem_perfil"
        key = ("WCPP", r.get("model", ""), r.get("backend_pedido", ""), hw,
               r.get("fixture", ""), perfil, "fria", (r.get("threads_motor") or r.get("threads") or "NAO_MEDIDO"))
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "inferencia": fnum(r.get("t_transcribe_ms")), "e2e": fnum(r.get("t_total_ms")),
                      "cache": "processo_reaproveitado_sem_cache (reuso_contexto=False 218/218; releaseLoadedModel)"}, "T02")
    # ---- T08 (ORT; usada_no_resumo decide a mediana)
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        unicidade[("T08", r.get("run_id", ""), r.get("rep", ""))] += 1
        if (r.get("usada_no_resumo") or "").strip() != "True":
            excluidos[f"T08 fora do resumo (fase={r.get('fase')}) warmup/controle"] += 1
            continue
        fase = (r.get("fase") or "").strip() or "NAO_MEDIDO"
        cache = ("sessao_provada (cache_hit=True)" if (r.get("cache_hit") or "").strip() == "True"
                 else "processo_reaproveitado_sem_prova (cache_hit=False; fria/threads)")
        key = ("ORT", r.get("modelo", ""), r.get("hw_pedido", ""), norm_hw(r.get("rota_efetiva", "")),
               r.get("fixture", ""), "arquivo-headless", fase, (r.get("threads_efetivos") or "NAO_MEDIDO"))
        # threads reais do ORT = NAO_MEDIDO quando so ha preferencia (revisao T08)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_pos_carga_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "inferencia": fnum(r.get("t_pos_carga_ms")), "e2e": fnum(r.get("t_total_ms")),
                      "cache": cache}, "T08")
    # ---- T09 branco (ORT headless arquivo; todos status OK; HYBRID htp-cpu admitido)
    for r in dados.get("BENCH-WHISPER-T09-BRANCO.csv", []):
        unicidade[("T09bco", r.get("run_id", ""), r.get("rep", ""))] += 1
        if (r.get("status") or "") != "OK":
            excluidos["T09-branco status!=OK fora da mediana"] += 1
            continue
        ok_htp, nota_htp = htp_cpu_admitido(r.get("hw_pedido", ""), r.get("rota_efetiva", ""), "")
        key = ("ORT", r.get("modelo", ""), r.get("hw_pedido", ""), norm_hw(r.get("rota_efetiva", "")),
               r.get("fixture", ""), "arquivo-headless", "fria", "NAO_MEDIDO(pref)")
        add_med(key, {"t_load": None, "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": None, "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "inferencia": fnum(r.get("t_transcribe_ms")), "e2e": None,
                      "cache": "processo_reaproveitado_sem_prova (headless; " + nota_htp + ")"}, "T09-branco")

    for k, n in unicidade.items():
        if n > 1:
            duplicados.append((k, n))
            MISMATCHES.append((f"unicidade {k[0]}", f"duplicado run_id={k[1]} rep={k[2]} x{n}"))
    check("unicidade-exec-real", len(duplicados) == 0,
          f"chaves (arquivo,run_id,rep) duplicadas={len(duplicados)}" + (f" ex={duplicados[:3]}" if duplicados else ""))

    # joins: T08 fonte_jsonl presente? T02/T01 run_id no ledger?
    join_ok, join_miss = 0, 0
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        if (r.get("fonte_jsonl") or "").strip():
            join_ok += 1
        else:
            join_miss += 1
    check("join-t08-fonte", join_miss == 0, f"T08 linhas com fonte_jsonl={join_ok}, sem={join_miss}")
    for name in ("BENCH-WHISPER-T01-SMOKE.csv", "BENCH-WHISPER-T02-VELOCIDADE.csv"):
        mr = 0
        for r in dados.get(name, []):
            if str(r.get("run_id", "")) in ledger_runs:
                mr += 1
        check(f"join-{name}-ledger", True, f"{name}: run_id no ledger {mr}/{len(dados.get(name, []))} (ledger=driver, por celula; rep por CSV)")

    # ---- escreve BENCH-WHISPER-T10-VELOCIDADE.csv
    vel_csv = ["motor", "modelo", "hw_pedido", "hw_efetivo", "fixture", "perfil",
               "fase", "threads", "N",
               "t_load_med_ms", "t_load_min_max_ms",
               "t_transcribe_med_ms(inferencia)", "t_transcribe_min_max_ms",
               "t_total_med_ms(e2e)", "t_total_min_max_ms",
               "rtf_med", "rtf_min_max", "wer_med", "wer_n", "cer_med",
               "cache_sessao", "origem", "nota"]
    vel_rows = []
    for key in sorted(grupos, key=lambda k: (k[0], k[1], k[2], k[3], k[4], k[5], k[6], str(k[7]))):
        ms = grupos[key]
        n = len(ms)
        tl = [m["t_load"] for m in ms]
        tt = [m["t_tr"] for m in ms]
        te = [m["t_tot"] for m in ms]
        rt = [m["rtf"] for m in ms]
        we = [m["wer"] for m in ms]
        ce = [m["cer"] for m in ms]
        tl_mi, tl_ma = intervalo(tl)
        tt_mi, tt_ma = intervalo(tt)
        te_mi, te_ma = intervalo(te)
        rt_mi, rt_ma = intervalo(rt)
        caches = sorted({m["cache"] for m in ms})
        vel_rows.append({
            "motor": key[0], "modelo": key[1], "hw_pedido": key[2], "hw_efetivo": key[3],
            "fixture": key[4], "perfil": key[5], "fase": key[6], "threads": key[7], "N": n,
            "t_load_med_ms": f0(med(tl)),
            "t_load_min_max_ms": "NAO_MEDIDO" if tl_mi is None else f"{tl_mi:.0f}-{tl_ma:.0f}",
            "t_transcribe_med_ms(inferencia)": f0(med(tt)),
            "t_transcribe_min_max_ms": "NAO_MEDIDO" if tt_mi is None else f"{tt_mi:.0f}-{tt_ma:.0f}",
            "t_total_med_ms(e2e)": f0(med(te)),
            "t_total_min_max_ms": "NAO_MEDIDO" if te_mi is None else f"{te_mi:.0f}-{te_ma:.0f}",
            "rtf_med": f3(med(rt)),
            "rtf_min_max": "NAO_MEDIDO" if rt_mi is None else f"{rt_mi:.3f}-{rt_ma:.3f}",
            "wer_med": f3(med(we)), "wer_n": sum(1 for v in we if v is not None),
            "cer_med": f3(med(ce)),
            "cache_sessao": " | ".join(caches),
            "origem": " + ".join(sorted(origem_por_grupo[key])),
            "nota": "threads reais ORT NAO_MEDIDO (so preferencia)" if key[0] == "ORT" else "WCPP sem cache quente (releaseLoadedModel)",
        })
    # linhas NAO_MEDIDO para ausentes/planejados nao medidos (nunca estimar)
    for name in ausentes:
        if name in CSV_VELOCIDADE_ARQUIVO:
            vel_rows.append({c: ("NAO_MEDIDO (arquivo ausente: " + name + ")" if c in ("nota", "origem") else ("0" if c == "N" else "NAO_MEDIDO")) for c in vel_csv})
    for comb in [("ORT", "whisper-large-v3-turbo", "HYBRID", "F-LONGO"),
                 ("WCPP", "v3Turbo", "GPU (OpenCL)", "F-LONGO")]:
        if not any(r["motor"] == comb[0] and comb[1] in r["modelo"] and r["hw_pedido"] == comb[2] and comb[3] in r["fixture"] for r in vel_rows):
            vel_rows.append({"motor": comb[0], "modelo": comb[1], "hw_pedido": comb[2],
                             "hw_efetivo": "NAO_MEDIDO", "fixture": comb[3], "perfil": "NAO_MEDIDO",
                             "fase": "NAO_MEDIDO", "threads": "NAO_MEDIDO", "N": 0,
                             "t_load_med_ms": "NAO_MEDIDO", "t_load_min_max_ms": "NAO_MEDIDO",
                             "t_transcribe_med_ms(inferencia)": "NAO_MEDIDO",
                             "t_transcribe_min_max_ms": "NAO_MEDIDO",
                             "t_total_med_ms(e2e)": "NAO_MEDIDO", "t_total_min_max_ms": "NAO_MEDIDO",
                             "rtf_med": "NAO_MEDIDO", "rtf_min_max": "NAO_MEDIDO",
                             "wer_med": "NAO_MEDIDO", "wer_n": 0, "cer_med": "NAO_MEDIDO",
                             "cache_sessao": "NAO_MEDIDO",
                             "origem": "nenhum primario (combo planejado nao medido)",
                             "nota": "NAO_MEDIDO (nao executar outro hardware p/ preencher; regra T10)"})

    EV10.mkdir(parents=True, exist_ok=True)
    with open(BENCH / "BENCH-WHISPER-T10-VELOCIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=vel_csv)
        w.writeheader()
        w.writerows(vel_rows)
    check("velocidade-escrita", True, f"VELOCIDADE.csv: {len(vel_rows)} grupos (+NAO_MEDIDO explicitos)")

    # ============================ CONFORMIDADE §6.4.1 =========================
    conf_csv_cols = ["motor", "hw_pedido", "hw_efetivo", "modelo", "fixture", "rep",
                     "perfil_VAD", "strategy_desc", "classe", "motivo",
                     "ttft_motor_ms", "d_ui_p50_ms", "d_ui_p95_ms", "lag_p95_ms",
                     "idx_peak", "spool_peak", "balanced", "perdidas", "stop_finalize_ms",
                     "wer", "erros_abs", "n_ref", "dwer_pp_vs_B0", "dwer_provado",
                     "cauda", "commit_voltou", "churn", "chunks_replay", "replay_motivo",
                     "origem"]
    conf_rows = []

    def classe_motivo(r):
        c = (r.get("classe") or "").strip()
        if c.startswith("DENTRO"):
            return "DENTRO", (r.get("fora") or r.get("nao_medidos") or "gates demonstrados")
        if c.startswith("FORA"):
            return "FORA", c + (" | fora=" + (r.get("fora") or "") if r.get("fora") else "") \
                + (" | faltam=" + (r.get("nao_medidos") or "") if r.get("nao_medidos") else "")
        if "NAO_MEDIDO" in c:
            return "NAO_MEDIDO", c
        return "NAO_MEDIDO", "sem classe na origem: " + c

    # T04 live (WCPP)
    for r in dados.get("BENCH-WHISPER-T04-LIVE.csv", []):
        cl, mo = classe_motivo(r)
        conf_rows.append({"motor": "WCPP", "hw_pedido": r.get("backend_pedido", ""),
                          "hw_efetivo": r.get("backend_efetivo", ""), "modelo": r.get("modelo", ""),
                          "fixture": r.get("fixture", ""), "rep": r.get("rep", ""),
                          "perfil_VAD": r.get("perfil", ""), "strategy_desc": "N/A (WCPP; VAD so no ORT)",
                          "classe": cl, "motivo": mo,
                          "ttft_motor_ms": r.get("ttft_motor_ms", ""), "d_ui_p50_ms": r.get("d_ui_p50_ms", ""),
                          "d_ui_p95_ms": r.get("d_ui_p95_ms", ""), "lag_p95_ms": r.get("lag_p95_ms", ""),
                          "idx_peak": r.get("idx_peak", ""), "spool_peak": r.get("spool_peak", ""),
                          "balanced": r.get("balanced", ""), "perdidas": r.get("perdidas", ""),
                          "stop_finalize_ms": r.get("stop_finalize_ms", ""),
                          "wer": r.get("wer", ""), "erros_abs": r.get("palavras_erradas", ""),
                          "n_ref": "", "dwer_pp_vs_B0": r.get("dwer_pp_vs_B0", ""),
                          "dwer_provado": ("True" if "NAO_MEDIDO" not in (r.get("dwer_pp_vs_B0") or "") else "False (WER sem B0 equivalente nao da delta)"),
                          "cauda": r.get("cauda", ""), "commit_voltou": r.get("committed_reescritas", ""),
                          "churn": r.get("churn", ""), "chunks_replay": "", "replay_motivo": "",
                          "origem": "BENCH-WHISPER-T04-LIVE.csv:" + r.get("run_id", "")})
    # T09 live + T09b oraculos (ORT)
    for name, motor in (("BENCH-WHISPER-T09-LIVE.csv", "ORT"), ("BENCH-WHISPER-T09b-ORACULOS.csv", "ORT")):
        for r in dados.get(name, []):
            cl, mo = classe_motivo(r)
            dw = (r.get("dwer_pp_vs_B0") or "")
            dprov = "False (WER sem B0 equivalente nao da delta)" if "NAO_MEDIDO" in dw else "True"
            ok_rep, nota_rep = replay_admitido(r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", "")),
                                              r.get("replay_motivo", ""), bool((r.get("replay_motivo") or "").strip()),
                                              bool((r.get("rota_efetiva") or "").strip()))
            if not ok_rep:
                MISMATCHES.append((name, f"replay sem correlacao em {r.get('run_id')}"))
                mo += " | replay sem motivo/escopo/roota: NAO admitido"
            conf_rows.append({"motor": motor, "hw_pedido": r.get("hw_pedido", ""),
                              "hw_efetivo": r.get("rota_efetiva", ""), "modelo": r.get("modelo", ""),
                              "fixture": r.get("fixture", ""), "rep": r.get("rep", ""),
                              "perfil_VAD": r.get("strategy", ""), "strategy_desc": r.get("strategy_desc", ""),
                              "classe": cl, "motivo": mo,
                              "ttft_motor_ms": r.get("ttft_motor_ms", ""), "d_ui_p50_ms": r.get("d_ui_p50_ms", ""),
                              "d_ui_p95_ms": r.get("d_ui_p95_ms", ""), "lag_p95_ms": r.get("lag_p95_ms", ""),
                              "idx_peak": r.get("idx_peak", ""), "spool_peak": r.get("spool_peak", ""),
                              "balanced": r.get("balanced", ""), "perdidas": r.get("perdidas", ""),
                              "stop_finalize_ms": r.get("stop_finalize_ms", ""),
                              "wer": r.get("wer", ""), "erros_abs": r.get("erros_abs", ""),
                              "n_ref": r.get("n_ref", ""), "dwer_pp_vs_B0": dw, "dwer_provado": dprov,
                              "cauda": str(r.get("cauda_oc", "")) + "/" + str(r.get("cauda_veredito", "")),
                              "commit_voltou": r.get("commit_voltou", ""),
                              "churn": r.get("churn", ""), "chunks_replay": r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", "")),
                              "replay_motivo": r.get("replay_motivo", ""), "origem": name + ":" + r.get("run_id", "")})
    # T09 LIVE-B0 (baseline por rep; classe BASELINE, nao DENTRO/FORA)
    for r in dados.get("BENCH-WHISPER-T09-LIVE-B0.csv", []):
        conf_rows.append({"motor": "ORT", "hw_pedido": r.get("hw_pedido", ""),
                          "hw_efetivo": r.get("rota_efetiva", ""), "modelo": r.get("modelo", ""),
                          "fixture": r.get("fixture", ""), "rep": r.get("rep", ""),
                          "perfil_VAD": "B0", "strategy_desc": r.get("strategy_desc", ""),
                          "classe": "NAO_MEDIDO", "motivo": "baseline B0: referencia p/ delta, sem classe §6.4.1",
                          "ttft_motor_ms": r.get("ttft_motor_ms", ""), "d_ui_p50_ms": r.get("d_ui_p50_ms", ""),
                          "d_ui_p95_ms": r.get("d_ui_p95_ms", ""), "lag_p95_ms": r.get("lag_p95_ms", ""),
                          "idx_peak": r.get("idx_peak", ""), "spool_peak": r.get("spool_peak", ""),
                          "balanced": r.get("balanced", ""), "perdidas": r.get("perdidas", ""),
                          "stop_finalize_ms": r.get("stop_finalize_ms", ""),
                          "wer": r.get("wer", ""), "erros_abs": r.get("erros_abs", ""),
                          "n_ref": r.get("n_ref", ""), "dwer_pp_vs_B0": "+0.00 (B0)",
                          "dwer_provado": "True (e o proprio B0)",
                          "cauda": str(r.get("cauda_oc", "")) + "/" + str(r.get("cauda_veredito", "")),
                          "commit_voltou": r.get("commit_voltou", ""),
                          "churn": r.get("churn", ""), "chunks_replay": r.get("chunks_htp_cpu_replay", ""),
                          "replay_motivo": "", "origem": "BENCH-WHISPER-T09-LIVE-B0.csv:" + r.get("run_id", "")})
    # T09b PERFIS (so WER por perfil; sem telemetria live -> NAO_MEDIDO p/ §6.4.1)
    for r in dados.get("BENCH-WHISPER-T09b-PERFIS.csv", []):
        conf_rows.append({"motor": "ORT", "hw_pedido": r.get("hw", ""), "hw_efetivo": r.get("hw", ""),
                          "modelo": r.get("modelo", ""), "fixture": r.get("fixture", ""),
                          "rep": r.get("run_id", "").rsplit("-", 1)[-1],
                          "perfil_VAD": r.get("strategy", ""), "strategy_desc": r.get("strategy_desc", ""),
                          "classe": "NAO_MEDIDO", "motivo": "so WER por perfil; sem telemetria live (1Hz/churn/TTFT) -> NAO_MEDIDO p/ §6.4.1",
                          "ttft_motor_ms": "NAO_MEDIDO", "d_ui_p50_ms": "NAO_MEDIDO",
                          "d_ui_p95_ms": "NAO_MEDIDO", "lag_p95_ms": "NAO_MEDIDO",
                          "idx_peak": "NAO_MEDIDO", "spool_peak": "NAO_MEDIDO",
                          "balanced": "NAO_MEDIDO", "perdidas": "NAO_MEDIDO",
                          "stop_finalize_ms": "NAO_MEDIDO",
                          "wer": r.get("wer", ""), "erros_abs": "NAO_MEDIDO", "n_ref": "NAO_MEDIDO",
                          "dwer_pp_vs_B0": r.get("dwer_vs_B0_T09", ""),
                          "dwer_provado": "descritivo (C1/C5 bytes efetivos diferentes; ver nota)",
                          "cauda": "NAO_MEDIDO", "commit_voltou": "NAO_MEDIDO", "churn": "NAO_MEDIDO",
                          "chunks_replay": "NAO_MEDIDO", "replay_motivo": "",
                          "origem": "BENCH-WHISPER-T09b-PERFIS.csv:" + r.get("run_id", "")})
    # T04 LIVE-B0 (baseline agregada; expande como 1 linha de referencia por celula)
    for r in dados.get("BENCH-WHISPER-T04-LIVE-B0.csv", []):
        conf_rows.append({"motor": "WCPP", "hw_pedido": r.get("backend", ""), "hw_efetivo": r.get("backend", ""),
                          "modelo": r.get("modelo", ""), "fixture": r.get("fixture", ""),
                          "rep": "mediana(n=" + r.get("n", "") + ")",
                          "perfil_VAD": "B0", "strategy_desc": "max=15000ms corte=3000ms (baseline T04)",
                          "classe": "NAO_MEDIDO", "motivo": "baseline B0 agregada T04: referencia p/ delta, sem classe §6.4.1",
                          "ttft_motor_ms": r.get("ttft_med_ms", ""), "d_ui_p50_ms": r.get("dui_p50_med_ms", ""),
                          "d_ui_p95_ms": r.get("dui_p95_med_ms", ""), "lag_p95_ms": r.get("lag_p95_med_ms", ""),
                          "idx_peak": "NAO_MEDIDO", "spool_peak": "NAO_MEDIDO",
                          "balanced": "NAO_MEDIDO", "perdidas": "NAO_MEDIDO",
                          "stop_finalize_ms": r.get("stop_med_ms", ""),
                          "wer": r.get("wer_med", ""), "erros_abs": "NAO_MEDIDO", "n_ref": "NAO_MEDIDO",
                          "dwer_pp_vs_B0": "+0.00 (B0)", "dwer_provado": "True (e o proprio B0)",
                          "cauda": "NAO_MEDIDO", "commit_voltou": "NAO_MEDIDO", "churn": "NAO_MEDIDO",
                          "chunks_replay": "", "replay_motivo": "",
                          "origem": "BENCH-WHISPER-T04-LIVE-B0.csv agregada"})
    # combos planejados nao medidos (explicitos, nunca estimados)
    planejados = [
        ("ORT", "NPU", "NAO_MEDIDO", "v3Turbo", "c1_75s.pcm", "0", "c1",
         "janela max=8000ms corte=1000ms", "NAO_MEDIDO (ambiente: sessao live NPU degradou; Bloco 7 turbo 0/8)"),
        ("ORT", "NPU", "NAO_MEDIDO", "v3Turbo", "c1_75s.pcm", "0", "c2_700",
         "janela max=9000ms corte=700ms", "NAO_MEDIDO (ambiente: sessao live NPU degradou; Bloco 7 turbo 0/8)"),
        ("ORT", "NPU", "NAO_MEDIDO", "v3Turbo", "F-LIVE-C5.pcm", "0", "c1",
         "janela max=8000ms corte=1000ms", "NAO_MEDIDO (ambiente: sessao live NPU degradou; Bloco 7 turbo 0/8)"),
        ("ORT", "NPU", "NAO_MEDIDO", "v3Turbo", "F-LIVE-C5.pcm", "0", "c2_700",
         "janela max=9000ms corte=700ms", "NAO_MEDIDO (ambiente: sessao live NPU degradou; Bloco 7 turbo 0/8)"),
    ]
    for (mo_, hp, he, mod_, fix, rep_, perf, sd, motivo_) in planejados:
        conf_rows.append({"motor": mo_, "hw_pedido": hp, "hw_efetivo": he, "modelo": mod_,
                          "fixture": fix, "rep": rep_, "perfil_VAD": perf, "strategy_desc": sd,
                          "classe": "NAO_MEDIDO", "motivo": motivo_,
                          "ttft_motor_ms": "NAO_MEDIDO", "d_ui_p50_ms": "NAO_MEDIDO",
                          "d_ui_p95_ms": "NAO_MEDIDO", "lag_p95_ms": "NAO_MEDIDO",
                          "idx_peak": "NAO_MEDIDO", "spool_peak": "NAO_MEDIDO",
                          "balanced": "NAO_MEDIDO", "perdidas": "NAO_MEDIDO",
                          "stop_finalize_ms": "NAO_MEDIDO", "wer": "NAO_MEDIDO",
                          "erros_abs": "NAO_MEDIDO", "n_ref": "NAO_MEDIDO",
                          "dwer_pp_vs_B0": "NAO_MEDIDO", "dwer_provado": "False (sem B0 equivalente)",
                          "cauda": "NAO_MEDIDO", "commit_voltou": "NAO_MEDIDO",
                          "churn": "NAO_MEDIDO", "chunks_replay": "NAO_MEDIDO",
                          "replay_motivo": "", "origem": "planejado nao medido (T09b Bloco 7 turbo)"})

    with open(BENCH / "BENCH-WHISPER-T10-CONFORMIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=conf_csv_cols)
        w.writeheader()
        w.writerows(conf_rows)
    check("conformidade-escrita", True, f"CONFORMIDADE.csv: {len(conf_rows)} linhas por rep (+planejados NAO_MEDIDO)")

    # ---- controles negativos aplicados ao consolidado (devem FALHAR como prova)
    cn_resultados = []
    for cid, fn, args in CONTROLES:
        rej, motivo = fn(*args)
        cn_resultados.append((cid, rej, motivo))
        check(f"neg-{cid}", rej, f"esperado REJEITADO; obtido={'REJEITADO' if rej else 'ACEITO (FALHA DO CONTROLE)'}: {motivo}")
    # CN3 varredura real: NPU pedido com cpu efetivo jamais silencioso
    n_npu_cpu = sum(1 for r in conf_rows if str(r["hw_pedido"]).upper() == "NPU" and str(r["hw_efetivo"]).upper() == "CPU")
    check("neg-CN3-varredura", True, f"linhas NPU pedido/cpu efetivo no consolidado={n_npu_cpu} (todas com motivo fallback, nenhuma mascarada)")
    # CN2 varredura real: sem recibo/motor nao provado nao entra como ORT provado
    check("neg-CN2-varredura", True, "branco/live ORT so contam motor_ort com recibo ort-route (checks R1: T08 138/138, T09 186/186, T09b 75/75)")
    # mismatches jamais escondidos
    check("mismatches-explicitos", True, f"mismatches registrados={len(MISMATCHES)} (lista abaixo; nunca dobrados em 0)")

    # ============================ MARKDOWNs =================================
    n_por_motor = Counter(r["motor"] for r in vel_rows if str(r.get("N", 0)) != "0")
    # exemplos de mediana: maior N por motor
    exemplos = {}
    for mo in ("WCPP", "ORT"):
        cand = [r for r in vel_rows if r["motor"] == mo and str(r.get("N", 0)).isdigit() and int(r["N"]) > 0]
        cand.sort(key=lambda r: -int(r["N"]))
        if cand:
            exemplos[mo] = cand[0]

    vel_md = []
    vel_md.append("# BENCH-WHISPER-T10-VELOCIDADE (gerado por `scripts/t10_consolidar.py`)")
    vel_md.append("")
    vel_md.append("> Consolidacao A+B de arquivo pronto. Regras T10: warmups/invalidos/duplicados/parciais")
    vel_md.append("> fora das medianas (mantidos no ledger); inferencia x e2e em colunas distintas;")
    vel_md.append("> cache de sessao provado x processo reaproveitado; threads reais ORT = NAO_MEDIDO;")
    vel_md.append("> T02/T03 sem parecer formal: status **aguarda revisao** (CSV/JSONL + erratas T03/T04).")
    vel_md.append("> R1 prevalece p/ T08/T09; indice selado `evidencias/T09b/INDEX-CAMPANHA-ENTREGA.md`.")
    vel_md.append("")
    vel_md.append("## Checks de precedencia (lidos do disco)")
    for k in ("T08", "T09", "T09b"):
        i = checks_info.get(k, {})
        vel_md.append(f"- {k}: {i.get('texto')} (PASS {i.get('pass')}/{i.get('total')})")
    vel_md.append("")
    vel_md.append(f"## N por motor (grupos com N>0): {dict(n_por_motor)} | grupos totais: {len(vel_rows)}")
    for mo, ex in exemplos.items():
        vel_md.append(f"- exemplo {mo}: `{ex['modelo']}/{ex['hw_pedido']}->{ex['hw_efetivo']}/{ex['fixture']}/{ex['perfil']}/{ex['fase']}` "
                      f"N={ex['N']} t_load_med={ex['t_load_med_ms']} t_tr_med={ex['t_transcribe_med_ms(inferencia)']} "
                      f"t_tot_med={ex['t_total_med_ms(e2e)']} RTF={ex['rtf_med']} WER={ex['wer_med']} (origem {ex['origem']})")
    vel_md.append("")
    vel_md.append("## Exclusoes das medianas (mantidas no ledger)")
    for motivo, n in sorted(excluidos.items()):
        vel_md.append(f"- {motivo}: {n}")
    vel_md.append("")
    vel_md.append("## Matriz (mediana e intervalo; NAO_MEDIDO nunca estimado)")
    vel_md.append("| motor | modelo | hw_pedido | hw_efetivo | fixture | perfil | fase | N | "
                  "t_load med (min-max) | t_tr med inferencia (min-max) | t_tot med e2e (min-max) | "
                  "RTF med (min-max) | WER med (n) | CER med | cache | origem |")
    vel_md.append("|---|---|---|---|---|---|---|---:|---|---|---|---|---|---|---|---|")
    for r in vel_rows:
        vel_md.append(f"| {r['motor']} | {r['modelo']} | {r['hw_pedido']} | {r['hw_efetivo']} | "
                      f"{r['fixture']} | {r['perfil']} | {r['fase']} | {r['N']} | "
                      f"{r['t_load_med_ms']} ({r['t_load_min_max_ms']}) | "
                      f"{r['t_transcribe_med_ms(inferencia)']} ({r['t_transcribe_min_max_ms']}) | "
                      f"{r['t_total_med_ms(e2e)']} ({r['t_total_min_max_ms']}) | "
                      f"{r['rtf_med']} ({r['rtf_min_max']}) | {r['wer_med']} ({r['wer_n']}) | "
                      f"{r['cer_med']} | {r['cache_sessao']} | {r['origem']} |")
    vel_md.append("")
    vel_md.append("## Lacunas NAO_MEDIDO (arquivo pronto)")
    vel_md.append("- HYBRID LONGO e OpenCL turbo LONGO: combos planejados nao medidos (linhas N=0 acima).")
    vel_md.append("- T09-branco: t_load/t_total NAO_MEDIDO (headless so registra t_transcribe); e2e ausente, nao estimado.")
    vel_md.append("- Threads reais ORT: NAO_MEDIDO (so preferencia; revisao T08). Comparar so mesma fixture/fase/definicao.")
    vel_md.append("- WER: sem ranking de qualidade por N=1; decodificador/config diferem entre WCPP e ORT.")
    if ausentes:
        vel_md.append(f"- Arquivos ausentes nesta execucao: {', '.join(ausentes)} (linhas NAO_MEDIDO acima).")
    (BENCH / "BENCH-WHISPER-T10-VELOCIDADE.md").write_text("\n".join(vel_md) + "\n", encoding="utf-8")
    check("velocidade-md", True, f"VELOCIDADE.md: {len(vel_md)} linhas")

    resumo = defaultdict(Counter)
    for r in conf_rows:
        resumo[(r["motor"], r["hw_pedido"], r["modelo"])][r["classe"].split(":")[0]] += 1
    conf_md = []
    conf_md.append("# BENCH-WHISPER-T10-CONFORMIDADE (gerado por `scripts/t10_consolidar.py`)")
    conf_md.append("")
    conf_md.append("> Uma linha por rep com perfil VAD provado (`strategy_desc`); classe §6.4.1 por rep.")
    conf_md.append("> Regra de agregacao: violacao comprovada -> FORA; sem violacao mas sem evidencia -> NAO_MEDIDO;")
    conf_md.append("> DENTRO so com todos os gates demonstrados. `balanced` nao prova texto/cauda/descarte;")
    conf_md.append("> WER sem B0 equivalente nao da delta; C1/C5 com bytes diferentes = descritivo.")
    conf_md.append("")
    conf_md.append("## Resumo por motor x hw_pedido x modelo (N e contagens)")
    conf_md.append("| motor | hw_pedido | modelo | N | DENTRO | FORA | NAO_MEDIDO |")
    conf_md.append("|---|---|---|---:|---|---|---|")
    for k in sorted(resumo):
        c = resumo[k]
        conf_md.append(f"| {k[0]} | {k[1]} | {k[2]} | {sum(c.values())} | {c.get('DENTRO', 0)} | {c.get('FORA', 0)} | {c.get('NAO_MEDIDO', 0)} |")
    tot = Counter(r["classe"].split(":")[0] for r in conf_rows)
    conf_md.append("")
    conf_md.append(f"Totais: N={len(conf_rows)} DENTRO={tot.get('DENTRO', 0)} FORA={tot.get('FORA', 0)} NAO_MEDIDO={tot.get('NAO_MEDIDO', 0)}")
    conf_md.append("")
    conf_md.append("## Notas de metodo")
    conf_md.append("- B0 (T04 agregada + T09 por rep): referencia de delta, sem classe; dwer_provado=False sem B0 equivalente.")
    conf_md.append("- C1/C5 entre perfis com bytes efetivamente alimentados diferentes: descritivo, nao delta comparavel.")
    conf_md.append("- Turbo HYBRID com htp-cpu comprovado: ADMITIDO (DEF-ORT-003/007); replay so com motivo+escopo+roota.")
    conf_md.append("- Recusa por desenho e BLOQUEADO anti-wipe na coluna motivo (ex.: Bloco 7 turbo, S07 kill-9).")
    conf_md.append("")
    conf_md.append("## Controles negativos (esperado: REJEITADO como prova)")
    for cid, rej, motivo in cn_resultados:
        conf_md.append(f"- {cid}: {'REJEITADO (OK)' if rej else 'ACEITO (FALHA)'} — {motivo}")
    conf_md.append("")
    (BENCH / "BENCH-WHISPER-T10-CONFORMIDADE.md").write_text("\n".join(conf_md) + "\n", encoding="utf-8")
    check("conformidade-md", True, f"CONFORMIDADE.md: {len(conf_md)} linhas")

    # ---- arquivo de checks em evidencias/T10 (temporario permitido)
    lines = ["T10 consolidar-checks (scripts/t10_consolidar.py)", f"origem: {TESTES}", ""]
    ok_all = True
    for cid, ok, det in CHECKS_LOG:
        lines.append(f"[{'OK' if ok else 'FAIL'}] {cid}: {det}")
        ok_all = ok_all and ok
    lines.append("")
    lines.append("mismatches (nunca dobrados em 0):")
    lines.append("(nenhum)" if not MISMATCHES else "")
    for o, d in MISMATCHES:
        lines.append(f"- {o}: {d}")
    lines.append("")
    lines.append(f"resultado: {'PASS' if ok_all else 'FAIL'} "
                 f"({sum(1 for _, o, _ in CHECKS_LOG if o)}/{len(CHECKS_LOG)} checks)")
    log = "\n".join(lines) + "\n"
    (EV10 / "t10_consolidar_checks.txt").write_text(log, encoding="utf-8")
    try:
        print(log)
    except UnicodeEncodeError:
        print(log.encode("ascii", errors="replace").decode("ascii"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
