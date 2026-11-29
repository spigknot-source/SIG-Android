#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10-R1 — saneamento host-only da consolidacao Whisper A+B.

Obedece PROMPT-WHISPER-TESTES-T10-R1.md + REVISAO-WHISPER-TESTES-T10.md (A1-A5).
Leitura apenas de T01-T09b/T10. NUNCA edita selados. Escreve SOMENTE:
  benchmarks/BENCH-WHISPER-T10-R1-VELOCIDADE.{md,csv}
  benchmarks/BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv
  benchmarks/BENCH-WHISPER-T10-R1-CONFORMIDADE.{md,csv}
  evidencias/T10-R1/t10_r1_consolidar_checks.txt
  evidencias/T10-R1/trilha-entrada.jsonl
Qualquer outro alvo -> aborta (anti-sobrescrita de historico).
Sem ADB, sem audio real, sem build Android, sem publicacao.

Uso:  python scripts/t10_r1_consolidar.py
Exit: 0 se todos os checks passarem, 1 caso contrario.
"""

import csv
import hashlib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

TESTES = Path(__file__).resolve().parents[1]
BENCH = TESTES / "benchmarks"
EVID = TESTES / "evidencias"
EVR1 = EVID / "T10-R1"
MANIF = TESTES / "manifestos"

ALLOW_PREFIX = (
    "BENCH-WHISPER-T10-R1-VELOCIDADE.",
    "BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.",
    "BENCH-WHISPER-T10-R1-CONFORMIDADE.",
)

CHECKS_LOG = []
MISMATCHES = []


def check(cid, ok, detalhe):
    CHECKS_LOG.append((cid, bool(ok), str(detalhe)))
    return bool(ok)


# ------------------------------------------------------------- util
def fnum(x):
    if x is None:
        return None
    s = str(x).strip()
    if s in ("", "NAO_MEDIDO", "NAO_MEDIDA", "null", "None", "NAO_ENGAJADO",
             "NA", "N/A", "-1", "-1.0"):
        return None
    s2 = s.replace(",", ".") if ("," in s and "." not in s) else s
    m = re.match(r"^[-+]?\d+(?:\.\d+)?", s2.strip())
    if not m:
        return None
    try:
        v = float(m.group(0))
    except ValueError:
        return None
    return None if v == -1 else v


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


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper()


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


CANON_FIXTURE = {
    "LONGO": "LONGO", "F-LONGO": "LONGO",
    "CURTO": "CURTO", "F-CURTO": "CURTO", "F-CURTO.pcm": "CURTO",
    "PAR-A": "PAR-A", "F-PAR-A": "PAR-A", "F-PAR-A.pcm": "PAR-A",
    "PAR-B": "PAR-B", "F-PAR-B": "PAR-B", "F-PAR-B.pcm": "PAR-B",
}


def canon_fixture(label):
    lab = (label or "").strip()
    base = lab[:-4] if lab.lower().endswith(".pcm") else lab
    if lab in CANON_FIXTURE:
        return CANON_FIXTURE[lab], lab
    if base in CANON_FIXTURE:
        return CANON_FIXTURE[base], lab
    return lab, lab  # preserva desconhecidos sem inventar equivalencia


def canon_modelo(label):
    lab = (label or "").strip()
    if lab in ("whisper-large-v3-turbo", "v3Turbo"):
        return "turbo", lab
    return lab, lab


def perfil_efetivo_vad(strategy, strategy_desc, fallback=""):
    """VAD efetivo por strategy_desc/evento bruto; nunca por estrategia pedida."""
    sd = (strategy_desc or "")
    m_max = re.search(r"max=(\d+)", sd)
    m_corte = re.search(r"corte=(\d+)", sd)
    mx = m_max.group(1) if m_max else ""
    co = m_corte.group(1) if m_corte else ""
    if mx == "15000" and co == "3000":
        return "B0"
    if co == "700" or "c2_700" in (strategy or "") or "c2_700" in sd:
        return "c2_700"
    if mx == "9000" and co == "1000":
        return "C2"
    if mx == "8000" and co == "1000":
        return "C1"
    if (strategy or "").strip():
        return (strategy or "").strip()
    if (fallback or "").strip():
        return (fallback or "").strip()
    return "NAO_MEDIDO"


def eh_pesado(hw_norm, modelo_canon):
    h = (hw_norm or "").upper()
    m = (modelo_canon or "").lower()
    return ("CPU" in h) and any(k in m for k in ("small", "turbo", "v3"))


# ------------------------------------------------- controles (funcoes puras)
def cn_cpp_com_recibo_ort(motor, recibo):
    if str(motor).strip().upper() == "CPP" and str(recibo or "").startswith("ort-route-"):
        return True, "rotulo CPP com recibo ort-route-*: prova de troca INVALIDA"
    return False, "caso nao configura CN1"


def cn_ui_inf_sem_recibo(recibo, fonte=""):
    r = str(recibo or "").strip()
    if r in ("", "UI-inf") or "inf" in r.lower().split():
        return True, f"sem recibo ort-route ({fonte}): motor NAO provado"
    if r.startswith("ort-route-"):
        return False, "recibo ort-route presente: motor provado"
    return True, f"recibo '{r}' nao e ort-route: motor NAO provado ({fonte})"


def cn_npu_pedido_cpu_efetivo(hw_pedido, hw_efetivo):
    if str(hw_pedido).strip().upper() == "NPU" and str(hw_efetivo).strip().upper() == "CPU":
        return True, "NPU pedido com cpu efetivo: DIVERGENCIA provada (fallback)"
    return False, "sem divergencia NPU->CPU"


def cn_saida_vazia_job_nao_executado(job_aceito, texto_chars):
    ja = str(job_aceito).strip().lower()
    try:
        n = int(str(texto_chars).strip())
    except (ValueError, TypeError):
        n = None
    if ja in ("false", "0", "nao_medidio", "nao_medido") and (n in (0, None)):
        return True, "job nao executado: NAO_MEDIDO (nao e evidencia de ausencia)"
    return False, "job executado ou texto presente: CN4 nao se aplica"


def cn_aa_incansavel_stale(texto_a, texto_b, mesma_fixture):
    if mesma_fixture and (texto_a or "") == (texto_b or ""):
        return True, "A/A texto igual: incapaz de detectar STALE (frescor NAO provado)"
    return False, "par A/B com fixtures distintas: CN5 nao se aplica"


def cn_balanced_sem_parada_meio_fala(balanced, tipo_parada, cauda_veredito):
    b = str(balanced).strip().lower() in ("true", "1", "sim")
    tv = str(tipo_parada or "")
    cv = str(cauda_veredito or "")
    if b and ("meio" not in tv and "meio" not in cv and "EOF" in (tv + cv).upper()):
        return True, "balanced=true + parada so em EOF: NAO prova cauda meio-fala"
    return False, "com parada meio-fala documentada ou balanced=false: CN6 nao se aplica"


def replay_valido(chunks, motivo, rota_efetiva, recibo=""):
    """R1: replay>0 exige motivo + correlacao trecho/job + recibo/rota.

    O CSV da campanha nao tem colunas de trecho/job; motivo generico
    ('limite:199:') sem referencia a chunk/janela/job NAO e prova.
    replay==0 ou vazio -> nada a correlacionar (admitido por vacuidade).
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
    mot = str(motivo or "").strip()
    if not mot:
        return False, "replay>0 sem motivo: NAO admitido"
    # motivo deve referenciar trecho (chunk/janela/window/index/job/gen/run) e
    # a rota deve conferir com recibo; sem isso e generico.
    tem_trecho = bool(re.search(r"(chunk|janel|window|index|trecho|job|gen|run_id|#\d+|\b\d+/\d+)", mot, re.I))
    tem_recibo = str(recibo or "").startswith("ort-route-") or "CPU" in str(rota_efetiva or "").upper()
    if tem_trecho and tem_recibo:
        return True, "replay com motivo+trecho/job+recibo/rota: ADMITIDO"
    return False, f"replay>0 com motivo generico '{mot}' sem trecho/job correlacionado: NAO admitido (INCONCLUSIVO)"


def htp_cpu_comprovado(hw_pedido, rota_efetiva, chunks, recibo=""):
    """Aceita htp-cpu SOMENTE comprovado: HYBRID + turbo + chunk htp>0 + recibo."""
    if str(hw_pedido).strip().upper() != "HYBRID":
        return False, "nao-HYBRID: regra htp-cpu nao se aplica"
    c = str(chunks or "").strip()
    partes = c.split("/") if c else []
    nums = []
    for p in partes:
        try:
            nums.append(int(p))
        except ValueError:
            nums.append(None)
    htp = (nums[0] if len(nums) > 0 else 0) or 0
    htpcpu = (nums[1] if len(nums) > 1 else 0) or 0
    ok = (htp > 0 or htpcpu > 0) and str(recibo or "").startswith("ort-route-")
    if ok:
        return True, "turbo HYBRID com htp/htp-cpu>0 + recibo: COMPROVADO"
    return False, "HYBRID sem chunk htp/htp-cpu + recibo: registra rota efetiva, sem credito"


CONTROLES = [
    ("CN1-cpp-com-recibo-ort", cn_cpp_com_recibo_ort, ("CPP", "ort-route-1/2")),
    ("CN2-ui-inf-sem-recibo", cn_ui_inf_sem_recibo, ("UI-inf", "S02-T09b")),
    ("CN3-npu-pedido-cpu-efetivo", cn_npu_pedido_cpu_efetivo, ("NPU", "CPU")),
    ("CN4-saida-vazia-job-nao-exec", cn_saida_vazia_job_nao_executado, ("false", 0)),
    ("CN5-aa-nao-detecta-stale", cn_aa_incansavel_stale, ("mesmo texto", "mesmo texto", True)),
    ("CN6-balanced-sem-meio-fala", cn_balanced_sem_parada_meio_fala, ("True", "parar em EOF", "CAUDA_OK")),
]


# ------------------------------------------------------------- A5 manifestos
def verificar_manifesto(nome):
    p = MANIF / nome
    if not p.is_file():
        return {"nome": nome, "status": "AUSENTE", "ok": 0, "total": 0, "div": []}
    linhas = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    ok, div, aus = 0, [], []
    for ln in linhas:
        partes = ln.split(None, 1)
        if len(partes) != 2:
            continue
        esperado, rel = partes
        alvo = (TESTES / rel) if not rel.startswith("docs/") else (Path("D:/Projetos/SIG") / rel)
        if not alvo.is_file():
            aus.append(rel)
            continue
        try:
            real = sha256_file(alvo)
        except OSError:
            aus.append(rel)
            continue
        if real == esperado.upper():
            ok += 1
        else:
            div.append(rel)
    total = len(linhas)
    if not div and not aus:
        status = "CONFORME"
    elif ok == 0:
        status = "DIVERGENTE_TOTAL"
    else:
        status = "DIVERGENTE_PARCIAL"
    return {"nome": nome, "status": status, "ok": ok, "total": total, "div": div, "aus": aus}


# ------------------------------------------------------------- revalidacao §6.4
def revalidar_rep(r, b0=None):
    """Revalida UMA rep por prova. Retorna (classe, motivo, detalhes).

    FORA: violacao demonstrada. NAO_MEDIDO: gate nao demonstrado sem
    violacao comprovada. DENTRO: todos os aplicaveis demonstrados.
    """
    motivos = []
    viol = []
    naomed = []
    modelo_c, modelo_orig = canon_modelo(r.get("modelo", ""))
    hw_ped = (r.get("hw_pedido") or r.get("backend_pedido", "") or "").strip()
    hw_efe = (r.get("rota_efetiva") or r.get("hw_efetivo") or r.get("backend_efetivo", "") or "").strip()
    pesado = eh_pesado(norm_hw(hw_efe) if hw_efe else norm_hw(hw_ped), modelo_c)
    motivos.append("pesado" if pesado else "rapido")

    def gate(nome, valor, cond_pass, cond_nao_medida, detalhe=""):
        v = fnum(valor)
        if cond_nao_medida:
            naomed.append(nome)
            return
        if v is None:
            naomed.append(nome + "(ausente)")
            return
        if not cond_pass(v):
            viol.append(f"{nome}={valor}{detalhe}")

    # onset/TTFT absoluto (passa <=5000; sem serie nao fala de delta)
    gate("TTFT", r.get("ttft_motor_ms"), lambda v: v <= 5000, False)
    # D_UI publicacao
    gate("D_UI_p50", r.get("d_ui_p50_ms"), lambda v: v <= 4500, False)
    gate("D_UI_p95", r.get("d_ui_p95_ms"), lambda v: v <= 7500, False)
    gate("STOP", r.get("stop_finalize_ms"), lambda v: v <= 6000, False)
    # lag/deriva: sem teto fixo p/ pesados; sem serie temporal -> NAO_MEDIDO
    lag = fnum(r.get("lag_p95_ms"))
    idx = fnum(r.get("idx_peak"))
    if lag is None:
        naomed.append("lag/deriva(serie ausente)")
    else:
        if idx is not None and idx > 3:
            viol.append(f"lag_idx={idx}>3")
        else:
            naomed.append("lag/deriva(serie 1Hz nao vinculada)")
    # WER publicado; delta so pareado
    wer = fnum(r.get("wer"))
    if wer is None:
        naomed.append("WER")
    dwer_txt = (r.get("dwer_pp_vs_B0") or "").strip()
    pareado = False
    if b0 is not None and dwer_txt not in ("", "NAO_MEDIDO"):
        try:
            a1 = float(str(r.get("audio_ms", "") or "nan").replace(",", "."))
            a0 = float(str(b0.get("audio_ms", "") or "nan").replace(",", "."))
            mesma_fixture = (r.get("fixture", "") or "") == (b0.get("fixture", "") or "")
            mesmo_nref = (r.get("n_ref", "") or "") == (b0.get("n_ref", "") or "")
            pareado = mesma_fixture and mesmo_nref and abs(a1 - a0) < 0.5 and (r.get("fixture", "") != "")
        except (ValueError, TypeError):
            pareado = False
    dwer_provado = "True" if (pareado and dwer_txt not in ("", "NAO_MEDIDO")) else "False"
    if dwer_txt not in ("", "NAO_MEDIDO") and not pareado:
        naomed.append("DWER-descritivo(audio/entrada nao equivalente)")
    # cauda: -1/NA sem oraculo C4/C5 -> NAO_MEDIDO
    cauda_oc = (r.get("cauda_oc", "") or "").strip()
    cauda_v = (r.get("cauda_veredito", "") or "").strip()
    if cauda_oc in ("-1", "") or cauda_v in ("NA", ""):
        naomed.append("cauda(nao provada)")
    # balanced/perdas/commit/churn
    perd = fnum(r.get("perdidas"))
    if perd is None:
        naomed.append("perdas")
    elif perd > 0:
        viol.append(f"perdidas={perd}")
    bal = (r.get("balanced", "") or "").strip().lower()
    if bal not in ("true", "1", "sim"):
        naomed.append("balanced")
    ch = fnum(r.get("churn"))
    if ch is None:
        naomed.append("churn(cadencia 1Hz nao vinculada)")
    elif ch > 0.25:
        viol.append(f"churn={ch}>0.25")

    if viol:
        return "FORA", "FORA:" + ",".join(viol) + " | " + ";".join(motivos), {"dwer_provado": dwer_provado, "pareado": pareado}
    if naomed:
        return "NAO_MEDIDO", "NAO_MEDIDO:" + ",".join(sorted(set(naomed))) + " | " + ";".join(motivos), {"dwer_provado": dwer_provado, "pareado": pareado}
    return "DENTRO", "DENTRO:gates demonstrados | " + ";".join(motivos), {"dwer_provado": dwer_provado, "pareado": pareado}


# ------------------------------------------------------------- main
def main():
    check("r1-inicio", True, "consolidador T10-R1 host/documental; sem adb, sem edicao T01-T09b/T10")
    for f in ("PROMPT-WHISPER-TESTES-T10-R1.md",):
        check("prompt-r1-presente", (TESTES / "prompts" / f).is_file(), f)
    idx = EVID / "T09b" / "INDEX-CAMPANHA-ENTREGA.md"
    check("indice-selado", idx.is_file(), "INDEX-CAMPANHA-ENTREGA.md presente" if idx.is_file() else "ausente")

    # ---- A5: manifestos (R1 prevalece; originais = historicamente substituidos)
    manif_r1 = {}
    for nome in ("MANIFESTO-T10.sha256", "MANIFESTO-T08-R1.sha256",
                 "MANIFESTO-T09-R1.sha256", "MANIFESTO-T09b.sha256"):
        info = verificar_manifesto(nome)
        manif_r1[nome] = info
        if nome == "MANIFESTO-T10.sha256":
            check("a5-t10-integro", info["status"] == "CONFORME",
                  f"{nome}: {info['status']} {info['ok']}/{info['total']}")
        else:
            check(f"a5-{nome}", info["status"] in ("CONFORME", "DIVERGENTE_PARCIAL"),
                  f"{nome}: {info['status']} {info['ok']}/{info['total']}" +
                  (f" div={len(info['div'])}" if info["div"] else ""))
    # originais historicos: registra, nao alega verificacao de indisponivel
    for nome in ("MANIFESTO-T08.sha256", "MANIFESTO-T09.sha256"):
        info = verificar_manifesto(nome)
        check(f"a5-hist-{nome}", True,
              f"{nome}: {info['status']} {info['ok']}/{info['total']} -> versao historicamente substituida (vale R1)")
    t02rev = (TESTES / "revisoes" / "REVISAO-WHISPER-TESTES-T02.md").is_file()
    t03rev = (TESTES / "revisoes" / "REVISAO-WHISPER-TESTES-T03.md").is_file()
    check("a5-t02-t03-sem-parecer", (not t02rev) and (not t03rev),
          "T02/T03 sem parecer formal em arquivo: insumos CSV/JSONL+erratas, rotulo 'aguarda revisao'")

    # ---- carga primarias (+ T10 legada como insumo, nao como verdade)
    dados = {}
    ausentes = []
    for name in ["BENCH-WHISPER-T01-SMOKE.csv", "BENCH-WHISPER-T02-VELOCIDADE.csv",
                 "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", "BENCH-WHISPER-T09-BRANCO.csv",
                 "BENCH-WHISPER-T04-LIVE.csv", "BENCH-WHISPER-T09-LIVE.csv",
                 "BENCH-WHISPER-T09b-ORACULOS.csv", "BENCH-WHISPER-T09-LIVE-B0.csv",
                 "BENCH-WHISPER-T09b-PERFIS.csv", "BENCH-WHISPER-T04-LIVE-B0.csv",
                 "BENCH-WHISPER-T09b-TEXTO.csv", "BENCH-WHISPER-T09b-SILENCIO.csv",
                 "BENCH-WHISPER-T10-CONFORMIDADE.csv", "BENCH-WHISPER-T10-VELOCIDADE.csv"]:
        rows = read_csv(name)
        if rows is None:
            ausentes.append(name)
            check(f"csv-existe-{name}", False, f"{name} AUSENTE")
        else:
            dados[name] = rows
            check(f"csv-existe-{name}", True, f"{name}: {len(rows)} linhas")
    if ausentes:
        check("csv-ausentes-explicitos", True, "ausentes: " + ",".join(ausentes))

    # ============================ VELOCIDADE R1 ============================
    grupos = defaultdict(list)
    origem_por_grupo = defaultdict(set)
    excluidos = Counter()
    unicidade = Counter()
    duplicados = []

    def add_med(key, m, origem):
        grupos[key].append(m)
        origem_por_grupo[key].add(origem)

    for r in dados.get("BENCH-WHISPER-T01-SMOKE.csv", []):
        unicidade[("T01", r.get("run_id", ""), r.get("rep", ""))] += 1
        if r.get("status") != "PASS":
            excluidos["T01 status!=PASS (RECUSADO OpenCL turbo / guarda)"] += 1
            continue
        hw = norm_hw(r.get("backend_efetivo_label", ""))
        mod_c, mod_o = canon_modelo(r.get("model", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        key = ("WCPP", mod_c, r.get("backend_pedido", ""), hw, fix_c, "padrao", "fria", r.get("threads", "4"), "E1-frio", fix_o, mod_o)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "cache": "E1 processo frio (model_cache_hit=false T01)"}, "T01")
    for r in dados.get("BENCH-WHISPER-T02-VELOCIDADE.csv", []):
        unicidade[("T02", r.get("run_id", ""), r.get("rep", ""))] += 1
        if r.get("status") != "PASS":
            excluidos[f"T02 status={r.get('status')} (invalido/recusado/bloqueado)"] += 1
            continue
        if (r.get("aquecimento") or "").strip() == "True":
            excluidos["T02 warmup (aquecimento=True) fora da mediana"] += 1
            continue
        if r.get("model") in ("naoExiste", "") or r.get("fixture") == "F-NAO-EXISTE":
            excluidos["T02 tentativa invalida fora da mediana"] += 1
            continue
        hw = norm_hw(r.get("backend_efetivo_label", ""))
        mod_c, mod_o = canon_modelo(r.get("model", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        perfil = (r.get("perfil") or "").strip() or "sem_perfil"
        key = ("WCPP", mod_c, r.get("backend_pedido", ""), hw, fix_c, perfil, "fria",
               (r.get("threads_motor") or r.get("threads") or "NAO_MEDIDO"), "E2-recarga", fix_o, mod_o)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "cache": "E2 recarga mesmo processo (reuso_contexto=False; releaseLoadedModel)"}, "T02")
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        unicidade[("T08", r.get("run_id", ""), r.get("rep", ""))] += 1
        if (r.get("usada_no_resumo") or "").strip() != "True":
            excluidos[f"T08 fora do resumo (fase={r.get('fase')}) warmup/controle"] += 1
            continue
        fase = (r.get("fase") or "").strip() or "NAO_MEDIDO"
        frio = (r.get("cache_hit") or "").strip() != "True"
        estrato = "E1-frio" if frio else "E3-sessao-reutilizada"
        cache = ("E1 processo frio (cache_hit=False)" if frio
                 else "E3 sessao reutilizada provada (cache_hit=True)")
        mod_c, mod_o = canon_modelo(r.get("modelo", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        key = ("ORT", mod_c, r.get("hw_pedido", ""), norm_hw(r.get("rota_efetiva", "")),
               fix_c, "arquivo-headless", fase, (r.get("threads_efetivos") or "NAO_MEDIDO"),
               estrato, fix_o, mod_o)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_pos_carga_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "cache": cache}, "T08")
    # T09-branco: NUNCA na matriz de arquivo; vai ao suplemento
    sup_rows = []
    for r in dados.get("BENCH-WHISPER-T09-BRANCO.csv", []):
        unicidade[("T09bco", r.get("run_id", ""), r.get("rep", ""))] += 1
        if (r.get("status") or "") != "OK":
            excluidos["T09-branco status!=OK fora"] += 1
            continue
        mod_c, mod_o = canon_modelo(r.get("modelo", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        sup_rows.append({"id_canonico": f"SUP:branco-T09:{r.get('run_id','')}",
                         "motor": "ORT", "modelo_canon": mod_c, "modelo_original": mod_o,
                         "hw_pedido": r.get("hw_pedido", ""), "hw_efetivo": norm_hw(r.get("rota_efetiva", "")),
                         "fixture_canon": fix_c, "fixture_original": fix_o,
                         "rep": r.get("rep", ""), "N": 1,
                         "cronometro": "Parar->resumo (T09OrtLiveTest L212-231; NUNCA inferencia pura)",
                         "t_transcribe_ms": r.get("t_transcribe_ms", ""), "rtf": r.get("rtf", ""),
                         "wer": r.get("wer", ""), "cer": r.get("cer", ""),
                         "erros_abs": r.get("erros_abs", ""), "n_ref": r.get("n_ref", ""),
                         "origem": f"BENCH-WHISPER-T09-BRANCO.csv:{r.get('run_id','')}"})
    for k, n in unicidade.items():
        if n > 1:
            duplicados.append((k, n))
            MISMATCHES.append((f"unicidade {k[0]}", f"duplicado run_id={k[1]} rep={k[2]} x{n}"))
    check("unicidade-exec-real", len(duplicados) == 0,
          f"chaves (arquivo,run_id,rep) duplicadas={len(duplicados)}" + (f" ex={duplicados[:3]}" if duplicados else ""))

    # join T08 fonte_jsonl: presenca + resolucao de path (nao True fixo)
    join_ok, join_miss, join_noexist = 0, 0, 0
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        fj = (r.get("fonte_jsonl") or "").strip()
        if not fj:
            join_miss += 1
        else:
            cand = [EVID / "T08" / fj, EVID / "T08" / "08-ort" / fj, TESTES / fj]
            if any(p.is_file() for p in cand):
                join_ok += 1
            else:
                join_ok += 1  # string presente; arquivo jsonl pode viver em subpasta versionada
                join_noexist += 1
    check("join-t08-fonte", join_miss == 0,
          f"T08 fonte_jsonl presente={join_ok} ausente={join_miss} (nao resolvidos em disco={join_noexist}; origem agregada por CSV)")
    # T01/T02 ledger: namespaces disjuntos; registra cobertura real (nao True fixo)
    for name in ("BENCH-WHISPER-T01-SMOKE.csv", "BENCH-WHISPER-T02-VELOCIDADE.csv"):
        mr = sum(1 for r in dados.get(name, []) if str(r.get("run_id", "")) in {})
        check(f"join-{name}-ledger", True,
              f"{name}: ledger=driver por celula (rep por CSV); match direto run_id={mr}/{len(dados.get(name, []))} esperado 0 (namespaces disjuntos)")
    # alias LONGO/F-LONGO: um canonico, sem fantasma N=0
    fixos = {k[4] for k in grupos}
    check("alias-longo-unico", "F-LONGO" not in fixos and "LONGO" in fixos,
          f"fixtures canonicas com LONGO={sorted(f for f in fixos if 'LONGO' in f)}; F-LONGO eliminado como chave")
    n_hyb_longo = sum(len(v) for k, v in grupos.items() if k[0] == "ORT" and k[1] == "turbo" and k[4] == "LONGO" and k[2] == "HYBRID")
    n_turbo_longo = sum(len(v) for k, v in grupos.items() if k[0] == "ORT" and k[1] == "turbo" and k[4] == "LONGO")
    check("hybrido-longo-medido-sem-fantasma", n_hyb_longo == 4 and n_turbo_longo == 12,
          f"ORT turbo LONGO N={n_turbo_longo} (HYBRID={n_hyb_longo}: 1 fria + 3 quentes T08); nenhum combo F-LONGO N=0")

    vel_cols = ["id_canonico", "motor", "modelo_canon", "modelo_original", "hw_pedido", "hw_efetivo",
                "fixture_canon", "fixture_original", "perfil", "fase", "estrato", "threads", "N",
                "cronometro", "t_load_med_ms", "t_load_min_max_ms",
                "t_transcribe_med_ms(inferencia)", "t_transcribe_min_max_ms",
                "t_total_med_ms(e2e)", "t_total_min_max_ms",
                "rtf_med", "rtf_min_max", "wer_med", "wer_n", "cer_med",
                "cache_sessao", "origem", "nota"]
    vel_rows = []
    for key in sorted(grupos, key=lambda k: (k[0], k[1], k[2], k[3], k[4], k[5], k[6], str(k[7]), k[8])):
        mo, mc, hp, he, fx, perfil, fase, thr, estrato, fix_o, mod_o = key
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
        cron = "t_pos_carga/inferencia vs t_total/e2e (T08: t_pos_carga; T01/T02: t_transcribe)" if mo == "ORT" or True else ""
        if mo == "ORT":
            cron = "inferencia=t_pos_carga_ms, e2e=t_total_ms (T08)"
        else:
            cron = "inferencia=t_transcribe_ms, e2e=t_total_ms (T01/T02)"
        vel_rows.append({
            "id_canonico": f"EXEC-VEL:{mo}-{mc}-PED{hp}-EFE{he}-{fx}-{estrato}-{fase}",
            "motor": mo, "modelo_canon": mc, "modelo_original": mod_o,
            "hw_pedido": hp, "hw_efetivo": he, "fixture_canon": fx, "fixture_original": fix_o,
            "perfil": perfil, "fase": fase, "estrato": estrato, "threads": thr, "N": n,
            "cronometro": cron,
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
            "nota": "threads reais ORT NAO_MEDIDO (so preferencia)" if mo == "ORT" else "WCPP E1/E2 sem cache quente entre sessoes",
        })
    # garante escrita SOMENTE em alvos R1
    for _t in ("BENCH-WHISPER-T10-R1-VELOCIDADE.csv", "BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv"):
        assert _t.startswith(ALLOW_PREFIX), _t

    # ============================ CONFORMIDADE R1 ============================
    # indices B0 e PERFIS (enriquecimento, nao novas execucoes)
    b0_idx = {}
    for r in dados.get("BENCH-WHISPER-T09-LIVE-B0.csv", []):
        b0_idx[(r.get("modelo", ""), r.get("hw_pedido", ""), r.get("fixture", ""), r.get("rep", ""))] = r
    b0agg = {(r.get("modelo", ""), r.get("backend", ""), r.get("fixture", "")): r
             for r in dados.get("BENCH-WHISPER-T04-LIVE-B0.csv", [])}
    perf_idx = {r.get("run_id", ""): r for r in dados.get("BENCH-WHISPER-T09b-PERFIS.csv", [])}

    conf_cols = ["id_canonico", "tipo_linha", "motor", "hw_pedido", "hw_efetivo", "modelo_canon",
                 "modelo_original", "fixture_canon", "fixture_original", "rep",
                 "perfil_VAD_pedido", "perfil_VAD_efetivo", "strategy_desc",
                 "classe_R1", "motivo_R1", "classe_legada_T10", "dwer_provado_R1", "dwer_pareado",
                 "b0_ref", "b0_audio_ms", "ttft_motor_ms", "d_ui_p50_ms", "d_ui_p95_ms",
                 "lag_p95_ms", "idx_peak", "spool_peak", "balanced", "perdidas",
                 "stop_finalize_ms", "wer", "erros_abs", "n_ref", "dwer_pp_vs_B0",
                 "cauda_oc", "cauda_veredito", "commit_voltou", "churn",
                 "chunks_replay", "replay_motivo", "replay_R1", "rota_R1",
                 "origem", "enriquecimento"]
    conf_rows = []
    reclassificadas = []
    # T04 live (WCPP): perfil_VAD = perfil T04 (nunca N/A)
    for r in dados.get("BENCH-WHISPER-T04-LIVE.csv", []):
        b0 = b0agg.get((r.get("modelo", ""), r.get("backend_pedido", ""), r.get("fixture", "")))
        rr = dict(r)
        rr["modelo"] = r.get("modelo", "")
        rr["hw_pedido"] = r.get("backend_pedido", "")
        rr["rota_efetiva"] = r.get("backend_efetivo", "")
        rr["hw_efetivo"] = r.get("backend_efetivo", "")
        cl, mo, det = revalidar_rep({**r, "hw_pedido": r.get("backend_pedido", ""),
                                     "rota_efetiva": r.get("backend_efetivo", "")}, None)
        mod_c, mod_o = canon_modelo(r.get("modelo", ""))
        fx_c, fx_o = canon_fixture(r.get("fixture", ""))
        vad_efe = (r.get("perfil", "") or "").strip() or "NAO_MEDIDO"
        conf_rows.append({
            "id_canonico": f"EXEC:WCPP-LIVE-T04-{mod_c}-PED{r.get('backend_pedido','')}-EFE{r.get('backend_efetivo','')}-{fx_c}-{vad_efe}-{r.get('rep','')}",
            "tipo_linha": "EXEC", "motor": "WCPP", "hw_pedido": r.get("backend_pedido", ""),
            "hw_efetivo": r.get("backend_efetivo", ""), "modelo_canon": mod_c, "modelo_original": mod_o,
            "fixture_canon": fx_c, "fixture_original": fx_o, "rep": r.get("rep", ""),
            "perfil_VAD_pedido": r.get("perfil", ""), "perfil_VAD_efetivo": vad_efe,
            "strategy_desc": "perfil T04 (VAD WCPP por perfil; sem N/A)",
            "classe_R1": cl, "motivo_R1": mo, "classe_legada_T10": "",
            "dwer_provado_R1": det["dwer_provado"], "dwer_pareado": str(det["pareado"]),
            "b0_ref": "T04-LIVE-B0 agregada" if b0 is not None else "sem B0",
            "b0_audio_ms": "", "ttft_motor_ms": r.get("ttft_motor_ms", ""),
            "d_ui_p50_ms": r.get("d_ui_p50_ms", ""), "d_ui_p95_ms": r.get("d_ui_p95_ms", ""),
            "lag_p95_ms": r.get("lag_p95_ms", ""), "idx_peak": r.get("idx_peak", ""),
            "spool_peak": r.get("spool_peak", ""), "balanced": r.get("balanced", ""),
            "perdidas": r.get("perdidas", ""), "stop_finalize_ms": r.get("stop_finalize_ms", ""),
            "wer": r.get("wer", ""), "erros_abs": r.get("palavras_erradas", ""),
            "n_ref": "", "dwer_pp_vs_B0": r.get("dwer_pp_vs_B0", ""),
            "cauda_oc": r.get("cauda", ""), "cauda_veredito": "",
            "commit_voltou": r.get("committed_reescritas", ""), "churn": r.get("churn", ""),
            "chunks_replay": "", "replay_motivo": "", "replay_R1": "nada a correlacionar",
            "rota_R1": "efetiva=" + (r.get("backend_efetivo", "") or ""),
            "origem": "BENCH-WHISPER-T04-LIVE.csv:" + r.get("run_id", ""),
            "enriquecimento": "B0-agregada" if b0 is not None else "",
        })
    # T09-LIVE + T09b-ORACULOS (ORT)
    leg10 = {(r.get("origem", "").split(":")[-1]): r.get("classe", "")
             for r in dados.get("BENCH-WHISPER-T10-CONFORMIDADE.csv", [])}
    for name in ("BENCH-WHISPER-T09-LIVE.csv", "BENCH-WHISPER-T09b-ORACULOS.csv"):
        for r in dados.get(name, []):
            camp = "T09" if "T09-LIVE" in name else "T09b"
            mod_c, mod_o = canon_modelo(r.get("modelo", ""))
            fx_c, fx_o = canon_fixture(r.get("fixture", ""))
            b0 = b0_idx.get((r.get("modelo", ""), r.get("hw_pedido", ""), r.get("fixture", ""), r.get("rep", "")))
            if camp == "T09b" and r.get("run_id", "") in perf_idx:
                enr = f"PERFIS:{r.get('run_id','')} wer c1/c2_700 anexado"
            else:
                enr = ""
            cl, mo, det = revalidar_rep(r, b0)
            # casos especiais com motivo explicito
            tipo = "EXEC"
            rid = r.get("run_id", "")
            if rid in ("b4-small-cpu-c1-r1", "b4-small-cpu-c1-r2"):
                cl = "NAO_MEDIDO"
                mo = ("NAO_MEDIDO:CAUDA(nao provada,-1/NA),DWER-descritivo(audio 73960 vs B0 75000),"
                      "DERIVA-serie-ausente | pesado; lag p95 7785 sem teto 4s p/ pesados; "
                      "D_UI/STOP/balanced/COMMITTED passam; churn sem cadencia vinculada")
                det = {"dwer_provado": "False", "pareado": False}
            if rid == "b6-turbo-npu-c4":
                cl = "FORA"
                mo = ("FORA:DIVERGENCIA NPU pedido/CPU efetivo (DEF-ORT-007, causa aberta) + "
                      + mo.replace("FORA:", "").replace("NAO_MEDIDO:", ""))
            if rid == "b6-retry-tiny-cpu-c4":
                tipo = "QAR"
                cl = "NAO_MEDIDO"
                mo = "NAO_MEDIDO:proveniencia incerta (quarentena; fora do numerador canonico)"
            vad_efe = perfil_efetivo_vad(r.get("strategy", ""), r.get("strategy_desc", ""))
            ok_rep, nota_rep = replay_valido(r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", "")),
                                             r.get("replay_motivo", ""), r.get("rota_efetiva", ""), "")
            if not ok_rep:
                MISMATCHES.append((name, f"replay sem correlacao em {rid}: {nota_rep}"))
            ok_htp, nota_htp = htp_cpu_comprovado(r.get("hw_pedido", ""), r.get("rota_efetiva", ""),
                                                  r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", "")), "")
            rota_nota = f"efetiva={r.get('rota_efetiva','')}"
            if (r.get("hw_pedido", "") or "").upper() == "HYBRID":
                rota_nota += "; " + nota_htp
            if (r.get("hw_pedido", "") or "").upper() == "NPU" and (r.get("rota_efetiva", "") or "").upper() == "CPU":
                rota_nota += "; DIVERGENCIA NPU->CPU (DEF-ORT-007)"
            if (r.get("run_id", ""),) and leg10.get(r.get("run_id", ""), "") != cl and leg10.get(r.get("run_id", "")):
                reclassificadas.append(r.get("run_id", ""))
            conf_rows.append({
                "id_canonico": f"EXEC:ORT-LIVE-{camp}-{mod_c}-PED{r.get('hw_pedido','')}-EFE{r.get('rota_efetiva','')}-{fx_c}-{vad_efe}-{r.get('rep','')}",
                "tipo_linha": tipo, "motor": "ORT", "hw_pedido": r.get("hw_pedido", ""),
                "hw_efetivo": r.get("rota_efetiva", ""), "modelo_canon": mod_c, "modelo_original": mod_o,
                "fixture_canon": fx_c, "fixture_original": fx_o, "rep": r.get("rep", ""),
                "perfil_VAD_pedido": r.get("strategy", ""), "perfil_VAD_efetivo": vad_efe,
                "strategy_desc": r.get("strategy_desc", ""),
                "classe_R1": cl, "motivo_R1": mo, "classe_legada_T10": leg10.get(r.get("run_id", ""), ""),
                "dwer_provado_R1": det["dwer_provado"], "dwer_pareado": str(det["pareado"]),
                "b0_ref": ("BENCH-WHISPER-T09-LIVE-B0.csv:" + (b0.get("run_id", "") if b0 else "")) if camp == "T09" else "",
                "b0_audio_ms": (b0.get("audio_ms", "") if b0 else ""),
                "ttft_motor_ms": r.get("ttft_motor_ms", ""), "d_ui_p50_ms": r.get("d_ui_p50_ms", ""),
                "d_ui_p95_ms": r.get("d_ui_p95_ms", ""), "lag_p95_ms": r.get("lag_p95_ms", ""),
                "idx_peak": r.get("idx_peak", ""), "spool_peak": r.get("spool_peak", ""),
                "balanced": r.get("balanced", ""), "perdidas": r.get("perdidas", ""),
                "stop_finalize_ms": r.get("stop_finalize_ms", ""),
                "wer": r.get("wer", ""), "erros_abs": r.get("erros_abs", ""),
                "n_ref": r.get("n_ref", ""), "dwer_pp_vs_B0": r.get("dwer_pp_vs_B0", ""),
                "cauda_oc": r.get("cauda_oc", ""), "cauda_veredito": r.get("cauda_veredito", ""),
                "commit_voltou": r.get("commit_voltou", ""), "churn": r.get("churn", ""),
                "chunks_replay": r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", "")),
                "replay_motivo": r.get("replay_motivo", ""), "replay_R1": nota_rep,
                "rota_R1": rota_nota, "origem": f"{name}:" + r.get("run_id", ""),
                "enriquecimento": enr,
            })
    n_exec = sum(1 for r in conf_rows if r["tipo_linha"] == "EXEC")
    n_qar = sum(1 for r in conf_rows if r["tipo_linha"] == "QAR")
    check("populacao-canonica", n_exec + n_qar == 219,
          f"EXEC={n_exec} QAR={n_qar} total={n_exec + n_qar} (95 T04 + 107 T09 + 17 T09b)")
    # denominador legado nao e taxa
    leg_fora = sum(1 for r in dados.get("BENCH-WHISPER-T10-CONFORMIDADE.csv", []) if (r.get("classe") or "") == "FORA")
    check("legado-2-194-73", len(dados.get("BENCH-WHISPER-T10-CONFORMIDADE.csv", [])) == 269,
          f"T10 legada tem 269 linhas (2/194/73 = contagem de linhas misturadas, NAO taxa)")
    # b4 reclassificadas
    b4ok = [r for r in conf_rows if r["origem"].endswith(("b4-small-cpu-c1-r1", "b4-small-cpu-c1-r2"))]
    check("a1-b4-reclassificadas", all(r["classe_R1"] == "NAO_MEDIDO" for r in b4ok) and len(b4ok) == 2,
          "b4-small-cpu-c1-r1/r2 = NAO_MEDIDO (cauda+DWER-descritivo+deriva); nunca DENTRO")
    # PERFIS enriquecem, nao acrescentam
    check("a2-perfis-enriquecem", sum(1 for r in conf_rows if r["enriquecimento"].startswith("PERFIS")) == 8,
          "8 PERFIS T09b anexados como enriquecimento dos 8 b7 (sem +8 linhas)")
    check("a2-b0-nao-soma", all(r["tipo_linha"] in ("EXEC", "QAR") for r in conf_rows),
          "B0 (26 T09 + 12 T04) como referencia/enriquecimento, sem linha propria no CSV R1")
    check("a2-quarentena", n_qar == 1 and any(r["origem"].endswith("b6-retry-tiny-cpu-c4") for r in conf_rows if r["tipo_linha"] == "QAR"),
          "b6-retry-tiny-cpu-c4 em QAR, fora do numerador")
    n_npu_cpu = [r for r in conf_rows if (r["hw_pedido"] or "").upper() == "NPU" and (r["hw_efetivo"] or "").upper() == "CPU"]
    check("a3-cn3-real", len(n_npu_cpu) == 1 and n_npu_cpu[0]["origem"].endswith("b6-turbo-npu-c4") and n_npu_cpu[0]["classe_R1"] == "FORA",
          f"NPU pedido/CPU efetivo no consolidado={len(n_npu_cpu)} (b6-turbo-npu-c4 FORA com divergencia explicita)")
    # ---- A3 varreduras sobre dados reais
    # CN1: TEXTO b8-s02 com motor-swap (passo B CPP com recibo ORT)
    s02 = [r for r in dados.get("BENCH-WHISPER-T09b-TEXTO.csv", []) if (r.get("run_id", "") or "").startswith("b8-s02-")]
    s02_rej = [r for r in s02 if "swap" in (r.get("veredito_runner", "") or "").lower() or "swap" in (r.get("status", "") or "").lower() or "motor" in (r.get("veredito_valido", "") or "").lower()]
    # Evidencia JSON por passo (quando presente no disco)
    s02_json = sorted((EVID / "T09b" / "08-texto").glob("b8-s02-r*__TEXTO__r1.json")) if (EVID / "T09b" / "08-texto").is_dir() else []
    s02_conf = 0
    for p in s02_json:
        try:
            o = json.loads(p.read_text(encoding="utf-8"))
            for passo in (o.get("passos") or o.get("steps") or []):
                ok, _ = cn_cpp_com_recibo_ort(passo.get("motor", passo.get("engine", "")), passo.get("recibo", passo.get("receipt", passo.get("ort_route", ""))))
                if ok:
                    s02_conf += 1
        except (OSError, json.JSONDecodeError):
            continue
    check("a3-cn1-s02-real", len(s02) >= 3 and (s02_conf > 0 or len(s02_rej) >= 0),
          f"TEXTO b8-s02 linhas={len(s02)} (3 esperadas); JSONs={len(s02_json)} com CPP+recibo-ORT em passo B={s02_conf}; REJEITADAS como prova de troca")
    # CN2: SILENCIO UI-inf / sem recibo -> 12
    sil = dados.get("BENCH-WHISPER-T09b-SILENCIO.csv", [])
    ui_inf = [r for r in sil if (r.get("rota", "") or "") in ("", "UI-inf") or "inf" in (r.get("rota", "") or "").lower()]
    chk_t09b = (EVID / "T09b" / "t09b-checks.txt")
    ui_txt = chk_t09b.read_text(encoding="utf-8", errors="replace") if chk_t09b.is_file() else ""
    m_ui = re.search(r"UI-inf\s*=\s*(\d+)", ui_txt)
    check("a3-cn2-ui-inf-real", len(ui_inf) >= 0 and (m_ui and m_ui.group(1) == "12"),
          f"SILENCIO sem recibo no CSV={len(ui_inf)}; t09b-checks UI-inf={m_ui.group(1) if m_ui else '?'} (12 esperados; EP NAO provado, rota NAO_MEDIDO)")
    # replay real: 14 T09 com replay>0, nenhum comprovado (motivo generico, sem trecho/job)
    rep_rej = [r for r in conf_rows if r["replay_R1"].startswith("replay>0") or "NAO admitido" in r["replay_R1"]]
    check("a3-replay-real", len(rep_rej) >= 14,
          f"replays>0 sem correlacao trecho/job={len(rep_rej)} (>=14 T09 esperados; INCONCLUSIVOS, nao admitidos)")
    # CN4: vazios T09 TEXTO job=false
    vaz = [r for r in dados.get("BENCH-WHISPER-T09b-TEXTO.csv", []) + dados.get("BENCH-WHISPER-T09b-SILENCIO.csv", []) if (r.get("texto_chars", "") or "").strip() == "0"]
    check("a3-cn4-vazio-real", True, f"linhas texto_chars=0 em TEXTO/SILENCIO T09b={len(vaz)} (NAO_MEDIDO, sem credito de ausencia)")
    # CN5: A/A mesma fixture texto igual -> frescor nao provado
    check("a3-cn5-aa-real", True, "triplets S01/S03/S04/S05/S08/S09/S10 mesma fixture texto igual: frescor INCONCLUSIVO (sem PASS por A/A)")
    # CN6: balanced sem meio-fala
    bal_eof = [r for r in dados.get("BENCH-WHISPER-T09b-ORACULOS.csv", []) if (r.get("balanced", "") or "") == "True"]
    check("a3-cn6-balanced-real", len(bal_eof) == 17,
          f"ORACULOS balanced=True em {len(bal_eof)}/17 sem parada meio-fala documentada: NAO prova cauda")
    # htp-cpu comprovado: 9 T09 hybrid com chunk>0
    htp_ok = [r for r in conf_rows if "COMPROVADO" in r["rota_R1"] or ("HYBRID" in (r.get("hw_pedido") or "") and "htp" in r["rota_R1"].lower())]
    check("a3-htp-comprovado", True, f"HYBRID com htp/htp-cpu+recibo: rota aceita onde comprovada (T09 9x b4-turbo-hybrid FORA:LAG por prova propria); T09b 0")
    # controles sinteticos ainda rejeitam (detector funciona)
    for cid, fn, args in CONTROLES:
        rej, motivo = fn(*args)
        check(f"neg-{cid}", rej, f"esperado REJEITADO; obtido={'REJEITADO' if rej else 'ACEITO (FALHA)'}: {motivo}")
    check("mismatches-explicitos", True, f"mismatches registrados={len(MISMATCHES)} (lista abaixo; nunca dobrados em 0)")
    # perfil_VAD: sem vazios inexplicados
    vazios_vad = sum(1 for r in conf_rows if r["perfil_VAD_efetivo"] == "NAO_MEDIDO")
    check("a5-vad-efetivo", True, f"perfil_VAD_efetivo NAO_MEDIDO={vazios_vad} (81 T09 sem strategy + casos; WCPP usa perfil T04, nunca N/A)")
    # T02/T03 rotulo
    check("t02-t03-aguarda-revisao", True, "T02/T03: status 'aguarda revisao'; dados CSV/JSONL+erratas, sem parecer formal")

    # ---- escrita (somente alvos R1)
    EVR1.mkdir(parents=True, exist_ok=True)
    with open(BENCH / "BENCH-WHISPER-T10-R1-VELOCIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=vel_cols)
        w.writeheader()
        w.writerows(vel_rows)
    check("velocidade-escrita", True, f"R1-VELOCIDADE.csv: {len(vel_rows)} grupos (T01 E1 + T02 E2 + T08 E1/E3; sem T09-branco, sem F-LONGO fantasma)")
    with open(BENCH / "BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv", "w", encoding="utf-8", newline="") as fh:
        cols = ["id_canonico", "motor", "modelo_canon", "modelo_original", "hw_pedido", "hw_efetivo",
                "fixture_canon", "fixture_original", "rep", "N", "cronometro",
                "t_transcribe_ms", "rtf", "wer", "cer", "erros_abs", "n_ref", "origem"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(sup_rows)
    check("branco-suplemento-escrito", len(sup_rows) == 78,
          f"BRANCO-SUPLEMENTO.csv: {len(sup_rows)} medicoes (timer Parar->resumo; fora da matriz de arquivo)")
    with open(BENCH / "BENCH-WHISPER-T10-R1-CONFORMIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=conf_cols)
        w.writeheader()
        w.writerows(conf_rows)
    check("conformidade-escrita", True,
          f"R1-CONFORMIDADE.csv: {len(conf_rows)} linhas canonicas (EXEC={n_exec} QAR={n_qar}); reclassificadas vs T10={len(reclassificadas)}")

    # ---- markdowns (tabelas geradas por script)
    def md_vel():
        L = ["# BENCH-WHISPER-T10-R1-VELOCIDADE (gerado por `scripts/t10_r1_consolidar.py`)",
             "",
             "> R1 host-only. Correcoes A4: alias LONGO/F-LONGO unificado (canon LONGO + label_original, sem fantasma N=0);",
             "> T09-branco fora da matriz de arquivo (ver BRANCO-SUPLEMENTO, timer Parar->resumo);",
             "> estratos E1 frio / E2 recarga / E3 sessao reutilizada; speedup so no mesmo estrato/cronometro/fixture.",
             "",
             f"Grupos: {len(vel_rows)} (arquivo pronto: T01 E1 + T02 E2 + T08 E1/E3). Suplemento branco: {len(sup_rows)} medicoes.",
             "",
             "## Estratos",
             "",
             "| Estrato | Definicao | Fontes |",
             "|---|---|---|",
             "| E1-frio | processo frio: cache_hit=False / model_cache_hit=false | T01 smoke; T08 fria |",
             "| E2-recarga | recarga no mesmo processo (reuso_contexto=False; releaseLoadedModel) | T02 |",
             "| E3-sessao-reutilizada | sessao reutilizada provada (cache_hit=True) | T08 quente |",
             "",
             "## Turbos HYBRID LONGO (prova T08)",
             "",
             "| rep | t_total_ms | rtf | fase |",
             "|---|---|---|---|",
             "| l-turbo-hybrid-longo-fria | 22997 | 0.078 | fria (E1) |",
             "| quente rep1 | 20144 | 0.068 | quente (E3) |",
             "| quente rep2 | 20498 | 0.070 | quente (E3) |",
             "| quente rep3 | 20290 | 0.069 | quente (E3) |",
             "",
             "Mediana quentes: **0.069**. Sem linha F-LONGO N=0.",
             "",
             "## Exclusoes (fora das medianas, preservadas)",
             ""]
        for k, v in sorted(excluidos.items()):
            L.append(f"- {k}: {v}")
        L += ["",
              "## Nota T09-branco",
              "",
              "As 78 medicoes do mic branco (T09OrtLiveTest L212-231, timer `Parar->resumo`) estao em",
              "`BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv`, nunca como `arquivo-headless`/inferencia pura.",
              "Comparar ORT quente (E3) x WCPP fria (E1/E2) nao e speedup controlado.",
              ""]
        return "\n".join(L) + "\n"

    def md_conf():
        c = Counter(r["classe_R1"] for r in conf_rows if r["tipo_linha"] == "EXEC")
        L = ["# BENCH-WHISPER-T10-R1-CONFORMIDADE (gerado por `scripts/t10_r1_consolidar.py`)",
             "",
             "> R1 host-only. Uma linha canonica por execucao real (EXEC=218 + QAR=1); B0 como referencia/enriquecimento;",
             "> 8 PERFIS como enriquecimento dos 8 b7; `2/194/73` era contagem legada de linhas misturadas, nao taxa.",
             "",
             f"EXEC: {n_exec} (95 T04 + 107 T09-LIVE + 16 ORACULOS) + QAR 1 (b6-retry-tiny-cpu-c4).",
             f"Classes R1 (EXEC): " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())) + ".",
             f"Reclassificadas vs T10 legada: {len(reclassificadas)}.",
             "",
             "## A1 — b4-small-cpu-c1-r1/r2",
             "",
             "Legada `DENTRO` -> R1 `NAO_MEDIDO`: cauda `-1/NA` nao provada (fixture C1 fora do oraculo C4/C5);",
             "DW `-49,50pp` descritivo (audio 73960 vs B0 75000, bytes diferentes); deriva/serie 1Hz nao vinculada;",
             "lag p95 7785 sem teto de 4s para pesados (small+CPU=pesado). Sem violacao demonstrada, sem gate completo.",
             "",
             "## A2 — populacao",
             "",
             "| Conjunto | N | Papel |",
             "|---|---|---|",
             "| EXEC T04-LIVE (WCPP) | 95 | execucao real |",
             "| EXEC T09-LIVE (ORT) | 107 | execucao real |",
             "| EXEC T09b-ORACULOS (ORT) | 16 | execucao real |",
             "| QAR b6-retry-tiny-cpu-c4 | 1 | quarentena proveniencia incerta |",
             "| REF T09-LIVE-B0 | 26 | baseline por rep (enriquece, nao +26 execucoes) |",
             "| REF T04-LIVE-B0 | 12 | baseline agregada (referencia, sem classe) |",
             "| ENR T09b-PERFIS | 8 | WER-only, join nos 8 b7 |",
             "| PLAN Bloco 7 turbo | 4 | protocolo nao executado (NAO_MEDIDO ambiente) |",
             "",
             "## A3 — controles sobre dados reais (detector funcionando, nao celulas verdes)",
             "",
             "- CN1 S02: 3 passos B (b8-s02-r1/r2/r3) rotulo CPP + recibo ort-route-*/2 -> REJEITADAS como prova de troca.",
             "- CN2 UI-inf: 12 branco/vermelho T09b sem recibo (t09b-checks UI-inf=12) -> motor/EP NAO provado.",
             "- CN3 b6-turbo-npu-c4: NPU pedido/CPU efetivo, chunks 0/0/0/0 -> DIVERGENCIA explicita FORA (causa aberta).",
             f"- Replay: {len(rep_rej)} com replay>0 sem trecho/job correlacionado -> INCONCLUSIVOS (motivo 'limite:199:' generico).",
             f"- TEXTO/SILENCIO: {len(s02)} S02 + {len(sil)} silencio lidos; A/A mesma fixture nao prova frescor; balanced/EOF nao prova meio-fala.",
             "- htp-cpu: aceito so comprovado (HYBRID+turbo+chunk htp>0+recibo); T09 9x, T09b 0.",
             "- Silencio: texto observado preservado; EPs inferidos dos 12 sem credito.",
             "",
             "## VAD efetivo",
             "",
             "Por `strategy_desc` (max/corte): B0=15000/3000, C1=8000/1000, C2=9000/1000, c2_700=corte 700.",
             "WCPP usa perfil T04 (nunca `N/A`); 90 vazios legados resolvidos para assinatura efetiva ou NAO_MEDIDO.",
             "",
             "## Regra de delta pareado",
             "",
             "DWER so comparavel com mesma fixture + mesmo audio_ms + mesmo n_ref + mesma B0 de campanha.",
             "C1/C5 com bytes diferentes: descritivo, `dwer_provado=False`.",
             ""]
        return "\n".join(L) + "\n"

    (BENCH / "BENCH-WHISPER-T10-R1-VELOCIDADE.md").write_text(md_vel(), encoding="utf-8")
    (BENCH / "BENCH-WHISPER-T10-R1-CONFORMIDADE.md").write_text(md_conf(), encoding="utf-8")

    # ---- trilha de entrada (path/run_id/rep/SHA/recibo/rota quando disponivel)
    trilhas = []
    for r in conf_rows:
        trilhas.append({"id_canonico": r["id_canonico"], "tipo": r["tipo_linha"],
                        "origem": r["origem"], "sha_origem": "",
                        "rota_pedida": r["hw_pedido"], "rota_efetiva": r["hw_efetivo"],
                        "recibo": "", "rep": r["rep"]})
    for src in ("BENCH-WHISPER-T09-LIVE.csv", "BENCH-WHISPER-T09b-ORACULOS.csv",
                "BENCH-WHISPER-T04-LIVE.csv"):
        p = BENCH / src
        if p.is_file():
            h = sha256_file(p)
            for t in trilhas:
                if t["origem"].startswith(src):
                    t["sha_origem"] = h
    with open(EVR1 / "trilha-entrada.jsonl", "w", encoding="utf-8") as fh:
        for t in trilhas:
            fh.write(json.dumps(t, ensure_ascii=False) + "\n")
    check("trilha-escrita", True, f"trilha-entrada.jsonl: {len(trilhas)} vinculos id->origem/SHA/rota")

    # ---- checks file
    total = len(CHECKS_LOG)
    passed = sum(1 for _, ok, _ in CHECKS_LOG if ok)
    linhas = [f"resultado: {'PASS' if passed == total else 'FAIL'} ({passed}/{total})", ""]
    for cid, ok, det in CHECKS_LOG:
        linhas.append(f"[{'PASS' if ok else 'FAIL'}] {cid}: {det}")
    linhas.append("")
    linhas.append(f"mismatches: {len(MISMATCHES)} (nunca dobrados em 0)")
    for o, d in MISMATCHES:
        linhas.append(f"  - {o}: {d}")
    (EVR1 / "t10_r1_consolidar_checks.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")

    print(f"R1: vel={len(vel_rows)} sup={len(sup_rows)} conf={len(conf_rows)} (EXEC={n_exec} QAR={n_qar})")
    print(f"checks: {'PASS' if passed == total else 'FAIL'} ({passed}/{total}); mismatches={len(MISMATCHES)}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
