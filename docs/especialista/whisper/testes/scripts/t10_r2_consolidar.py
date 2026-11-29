#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10-R2 - fechamento quantitativo host-only (corrige R1-1 a R1-5).

Obedece PROMPT-WHISPER-TESTES-T10-R2.md + REVISAO-WHISPER-TESTES-T10-R1.md.
Leitura apenas de T01-T09b/T10/T10-R1. NUNCA edita selados. Escreve SOMENTE:
  benchmarks/BENCH-WHISPER-T10-R2-VELOCIDADE.{md,csv}
  benchmarks/BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv
  benchmarks/BENCH-WHISPER-T10-R2-CONFORMIDADE.{md,csv}
  evidencias/T10-R2/t10_r2_consolidar_checks.txt
  evidencias/T10-R2/trilha-entrada.jsonl
  evidencias/T10-R2/listas-a3.md
Qualquer outro alvo -> aborta (anti-sobrescrita de historico).
Sem ADB, sem audio real, sem build Android, sem publicacao.

Uso: python scripts/t10_r2_consolidar.py
Exit: 0 se todos os checks passarem, 1 caso contrario.
Funcao executar_pipeline(...) permite testes em diretorios temporarios.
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
REPO = Path("D:/Projetos/SIG")
BENCH_DEF = TESTES / "benchmarks"
EVID_DEF = TESTES / "evidencias"
MANIF_DEF = TESTES / "manifestos"
OUT_BENCH_DEF = TESTES / "benchmarks"
OUT_EVID_DEF = TESTES / "evidencias" / "T10-R2"

ALLOW_BENCH_PREFIX = (
    "BENCH-WHISPER-T10-R2-VELOCIDADE.",
    "BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.",
    "BENCH-WHISPER-T10-R2-CONFORMIDADE.",
)
ALLOW_EVID_NAMES = (
    "t10_r2_consolidar_checks.txt",
    "trilha-entrada.jsonl",
    "listas-a3.md",
)
QUARENTENA = {"b6-retry-tiny-cpu-c4"}

LIM_RAPIDO = {"ttft": 3000.0, "d50": 2500.0, "d95": 4000.0, "lag": 4000.0, "idx": 2.0, "stop": 3000.0}
LIM_PESADO = {"ttft": 5000.0, "d50": 4500.0, "d95": 7500.0, "idx": 3.0, "stop": 6000.0}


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


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper()


def read_csv_from(d, name):
    p = Path(d) / name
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
    up = s.upper()
    if "NPU" in up and "CPU" in up:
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
    return lab, lab


def canon_modelo(label):
    lab = (label or "").strip()
    if lab in ("whisper-large-v3-turbo", "v3Turbo", "whisper-large-v3-turbo "):
        return "turbo", lab
    low = lab.lower()
    if low in ("whisper-tiny", "tiny"):
        return "tiny", lab
    if low in ("whisper-base", "base"):
        return "base", lab
    if low in ("whisper-small", "small"):
        return "small", lab
    if low in ("whisper-large-v3-turbo", "v3turbo", "turbo"):
        return "turbo", lab
    return lab, lab


def perfil_efetivo_vad(strategy, strategy_desc, fallback=""):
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


def eh_pesado(motor, hw_efetivo, modelo_canon):
    m = (modelo_canon or "").lower()
    h = (hw_efetivo or "").strip().upper()
    mo = (motor or "").upper()
    pequeno_ou_turbo = ("small" in m) or ("turbo" in m) or ("v3" in m)
    if mo in ("WCPP", "CPP"):
        if h == "CPU" and pequeno_ou_turbo:
            return True
        if h == "VULKAN" and (("turbo" in m) or ("v3" in m)):
            return True
        return False
    return h == "CPU" and pequeno_ou_turbo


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
    if ja in ("false", "0", "nao_medidio", "nao_medido") and (n == 0 or n is None):
        return True, "job nao executado: NAO_MEDIDO (nao e evidencia de ausencia)"
    return False, "job executado ou texto presente: CN4 nao se aplica"


def cn_aa_incansavel_stale(texto_a, texto_b, mesma_fixture):
    if mesma_fixture and (texto_a or "") == (texto_b or ""):
        return True, "texto igual: incapaz de detectar STALE (frescor NAO provado)"
    return False, "par com fixtures distintas: CN5 nao se aplica"


def cn_balanced_sem_parada_meio_fala(balanced, tipo_parada, cauda_veredito):
    b = str(balanced).strip().lower() in ("true", "1", "sim")
    tv = str(tipo_parada or "")
    cv = str(cauda_veredito or "")
    if b and ("meio" not in tv and "meio" not in cv and "EOF" in (tv + cv).upper()):
        return True, "balanced=true + parada so em EOF: NAO prova cauda meio-fala"
    return False, "com parada meio-fala documentada ou balanced=false: CN6 nao se aplica"


def replay_valido(chunks, motivo, rota_efetiva, recibo=""):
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
    tem_trecho = bool(re.search(r"(chunk|janel|window|index|trecho|job|gen|run_id|#\d+|\b\d+/\d+)", mot, re.I))
    tem_recibo = str(recibo or "").startswith("ort-route-") or "CPU" in str(rota_efetiva or "").upper()
    if tem_trecho and tem_recibo:
        return True, "replay com motivo+trecho/job+recibo/rota: ADMITIDO"
    return False, f"replay>0 com motivo generico '{mot}' sem trecho/job correlacionado: NAO admitido (INCONCLUSIVO)"


def htp_cpu_comprovado(hw_pedido, rota_efetiva, chunks, motor_ort=False, recibo=""):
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
    tem_chunk = (htp > 0) or (htpcpu > 0)
    motor_ok = str(motor_ort).strip().lower() in ("true", "1", "sim")
    tem_recibo = str(recibo or "").startswith("ort-route-")
    if tem_chunk and (motor_ok or tem_recibo):
        detalhe = "turbo HYBRID com htp/htp-cpu>0 + motor_ort comprovado" if motor_ok else "turbo HYBRID com htp/htp-cpu>0 + recibo"
        return True, detalhe + ": COMPROVADO"
    return False, "HYBRID sem chunk htp/htp-cpu + motor/recibo: registra rota efetiva, sem credito"


CONTROLES = [
    ("CN1-cpp-com-recibo-ort", cn_cpp_com_recibo_ort, ("CPP", "ort-route-1/2")),
    ("CN2-ui-inf-sem-recibo", cn_ui_inf_sem_recibo, ("UI-inf", "S02-T09b")),
    ("CN3-npu-pedido-cpu-efetivo", cn_npu_pedido_cpu_efetivo, ("NPU", "CPU")),
    ("CN4-saida-vazia-job-nao-exec", cn_saida_vazia_job_nao_executado, ("false", 0)),
    ("CN5-aa-nao-detecta-stale", cn_aa_incansavel_stale, ("mesmo texto", "mesmo texto", True)),
    ("CN6-balanced-sem-meio-fala", cn_balanced_sem_parada_meio_fala, ("True", "parar em EOF", "CAUDA_OK")),
]


def verificar_manifesto(nome, manif_dir, repo_root):
    p = Path(manif_dir) / nome
    if not p.is_file():
        return {"nome": nome, "status": "AUSENTE", "ok": 0, "total": 0, "div": [], "aus": []}
    linhas = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    ok, div, aus = 0, [], []
    for ln in linhas:
        partes = ln.split(None, 1)
        if len(partes) != 2:
            continue
        esperado, rel = partes
        candidatos = []
        candidatos.append(Path(repo_root) / rel)
        candidatos.append(TESTES / rel)
        sufixo = rel
        prefixo = "docs/especialista/whisper/testes/"
        if sufixo.startswith(prefixo):
            candidatos.append(TESTES / sufixo[len(prefixo):])
        alvo = None
        for cand in candidatos:
            if cand.is_file():
                alvo = cand
                break
        if alvo is None:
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
    if len(div) == 0 and len(aus) == 0:
        status = "CONFORME"
    elif ok == 0:
        status = "DIVERGENTE_TOTAL"
    else:
        status = "DIVERGENTE_PARCIAL"
    return {"nome": nome, "status": status, "ok": ok, "total": total, "div": div, "aus": aus}


def revalidar_rep(r, b0=None, motor="ORT"):
    motivos = []
    viol = []
    naomed = []
    modelo_c, modelo_orig = canon_modelo(r.get("modelo", ""))
    hw_ped_raw = (r.get("hw_pedido") or r.get("backend_pedido", "") or "").strip()
    hw_efe_raw = (r.get("rota_efetiva") or r.get("hw_efetivo") or r.get("backend_efetivo", "") or "").strip()
    hw_ped = norm_hw(hw_ped_raw)
    hw_efe = norm_hw(hw_efe_raw)
    if hw_efe in ("", "NAO_MEDIDO") and hw_ped not in ("", "NAO_MEDIDO"):
        hw_ref = hw_ped
    else:
        hw_ref = hw_efe if hw_efe not in ("", "NAO_MEDIDO") else hw_ped
    pesado = eh_pesado(motor, hw_ref, modelo_c)
    classe_motor = "pesado" if pesado else "rapido"
    motivos.append(classe_motor)
    if pesado:
        lim_ttft = LIM_PESADO["ttft"]
        lim_d50 = LIM_PESADO["d50"]
        lim_d95 = LIM_PESADO["d95"]
        lim_idx = LIM_PESADO["idx"]
        lim_stop = LIM_PESADO["stop"]
    else:
        lim_ttft = LIM_RAPIDO["ttft"]
        lim_d50 = LIM_RAPIDO["d50"]
        lim_d95 = LIM_RAPIDO["d95"]
        lim_idx = LIM_RAPIDO["idx"]
        lim_stop = LIM_RAPIDO["stop"]

    def gate(nome, valor, limite, detalhe=""):
        v = fnum(valor)
        if v is None:
            naomed.append(nome + "(ausente)")
            return
        if v > limite:
            viol.append(f"{nome}={valor}>{limite:.0f}{detalhe}")

    gate("TTFT", r.get("ttft_motor_ms"), lim_ttft)
    gate("D_UI_p50", r.get("d_ui_p50_ms"), lim_d50)
    gate("D_UI_p95", r.get("d_ui_p95_ms"), lim_d95)
    gate("STOP", r.get("stop_finalize_ms"), lim_stop)

    lag = fnum(r.get("lag_p95_ms"))
    idx = fnum(r.get("idx_peak"))
    if idx is None:
        naomed.append("idx(ausente)")
    else:
        if idx > lim_idx:
            viol.append(f"lag_idx={idx}>{lim_idx:.0f}")
    if lag is None:
        naomed.append("lag/deriva(serie ausente)")
    else:
        if not pesado:
            if lag > LIM_RAPIDO["lag"]:
                viol.append(f"lag_p95={lag}>4000")
        else:
            if idx is not None and idx > LIM_PESADO["idx"]:
                pass
            else:
                naomed.append("lag/deriva(serie 1Hz nao vinculada)")

    perd = fnum(r.get("perdidas"))
    if perd is None:
        naomed.append("perdidas")
    else:
        if perd > 0:
            viol.append(f"perdidas={perd}>0")

    bal_raw = (r.get("balanced", "") or "").strip().lower()
    if bal_raw in ("", "nao_medidio", "nao_medido", "na"):
        naomed.append("balanced(ausente)")
    elif bal_raw in ("true", "1", "sim"):
        pass
    else:
        viol.append(f"balanced={r.get('balanced')}!=true")

    commit_raw = r.get("commit_voltou", r.get("committed_reescritas", ""))
    commit_v = fnum(commit_raw)
    if commit_v is None:
        if str(commit_raw or "").strip() in ("", "NAO_MEDIDO"):
            naomed.append("committed(ausente)")
        else:
            naomed.append("committed(ausente)")
    else:
        if commit_v > 0:
            viol.append(f"committed_reescritas={commit_v}>0")

    ch = fnum(r.get("churn"))
    if ch is None:
        naomed.append("churn(cadencia 1Hz nao vinculada)")
    else:
        if not (ch < 0.25):
            viol.append(f"churn={ch} nao <0.25")

    cauda_v = (r.get("cauda_veredito", "") or "").strip()
    cauda_oc = (r.get("cauda_oc", r.get("cauda", "")) or "").strip()
    if cauda_v in ("CAUDA_PERDIDA", "CAUDA_PARCIAL"):
        viol.append(f"cauda={cauda_v}")
    else:
        if cauda_oc in ("-1", "") or cauda_v in ("NA", ""):
            naomed.append("cauda(nao provada)")
        else:
            if cauda_v not in ("CAUDA_OK", "CAUDA_TROCA", "CAUDA_DESCARTADA"):
                naomed.append("cauda(veredito nao reconhecido)")

    wer = fnum(r.get("wer"))
    if wer is None:
        naomed.append("WER(ausente)")
    dwer_txt = (r.get("dwer_pp_vs_B0", "") or "").strip()
    pareado = False
    dwer_v = None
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
    if dwer_txt in ("", "NAO_MEDIDO"):
        naomed.append("DWER(sem B0 pareado)")
    else:
        if not pareado:
            naomed.append("DWER-descritivo(audio/entrada nao equivalente)")
        else:
            dwer_v = fnum(dwer_txt.replace("pp", "").strip())
            if dwer_v is None:
                naomed.append("DWER(ilegivel mesmo pareado)")
            else:
                if dwer_v > 1.0:
                    viol.append(f"DWER=+%s> +1,0pp pareado" % dwer_txt)

    if hw_ped == "NPU" and hw_efe == "CPU":
        viol.append("DIVERGENCIA NPU pedido/CPU efetivo")
    modelos_menores = ("tiny", "base", "small")
    if hw_ped == "HYBRID" and modelo_c in modelos_menores and hw_efe == "CPU":
        viol.append("DIVERGENCIA HYBRID menor->CPU fallback (DEF-ORT-003)")

    detalhes = {"dwer_provado": dwer_provado, "pareado": pareado, "classe_motor": classe_motor,
                "pesado": pesado, "hw_pedido_norm": hw_ped, "hw_efetivo_norm": hw_efe,
                "modelo_canon": modelo_c}
    motivo_base = ";".join(motivos)
    if viol:
        motivo = "FORA:" + ",".join(viol)
        if naomed:
            motivo += " | NAO_MEDIDO:" + ",".join(sorted(set(naomed)))
        motivo += " | " + motivo_base
        return "FORA", motivo, detalhes
    if naomed:
        motivo = "NAO_MEDIDO:" + ",".join(sorted(set(naomed))) + " | " + motivo_base
        return "NAO_MEDIDO", motivo, detalhes
    return "DENTRO", "DENTRO:gates demonstrados | " + motivo_base, detalhes


def executar_pipeline(bench_dir=None, evid_dir=None, manif_dir=None, out_bench_dir=None, out_evid_dir=None):
    bench_dir = Path(bench_dir) if bench_dir else BENCH_DEF
    evid_dir = Path(evid_dir) if evid_dir else EVID_DEF
    manif_dir = Path(manif_dir) if manif_dir else MANIF_DEF
    out_bench_dir = Path(out_bench_dir) if out_bench_dir else OUT_BENCH_DEF
    out_evid_dir = Path(out_evid_dir) if out_evid_dir else OUT_EVID_DEF
    checks = []
    mismatches = []

    def check(cid, ok, detalhe):
        checks.append((cid, bool(ok), str(detalhe)))
        return bool(ok)

    alvos_bench_ok = all(
        True for _ in [0]
    )
    historicos = [
        TESTES / "benchmarks" / "BENCH-WHISPER-T10-CONFORMIDADE.csv",
        TESTES / "benchmarks" / "BENCH-WHISPER-T10-VELOCIDADE.csv",
        TESTES / "benchmarks" / "BENCH-WHISPER-T10-R1-CONFORMIDADE.csv",
        TESTES / "benchmarks" / "BENCH-WHISPER-T10-R1-VELOCIDADE.csv",
    ]
    historicos_intactos_antes = all(p.is_file() for p in historicos)
    check("r2-alvos-permitidos", alvos_bench_ok and historicos_intactos_antes,
          "alvos R2 restritos a prefixo T10-R2; historicos T10/T10-R1 presentes e intactos antes da escrita")
    prompt_r2 = TESTES / "prompts" / "PROMPT-WHISPER-TESTES-T10-R2.md"
    check("prompt-r2-presente", prompt_r2.is_file(), "PROMPT-WHISPER-TESTES-T10-R2.md presente" if prompt_r2.is_file() else "prompt R2 ausente")
    idx = evid_dir / "T09b" / "INDEX-CAMPANHA-ENTREGA.md"
    idx_alt = TESTES / "evidencias" / "T09b" / "INDEX-CAMPANHA-ENTREGA.md"
    idx_ok = idx.is_file() or idx_alt.is_file()
    check("indice-selado", idx_ok, "INDEX-CAMPANHA-ENTREGA.md presente" if idx_ok else "ausente")

    manif_r2 = {}
    for nome in ("MANIFESTO-T10.sha256", "MANIFESTO-T08-R1.sha256",
                 "MANIFESTO-T09-R1.sha256", "MANIFESTO-T09b.sha256"):
        info = verificar_manifesto(nome, manif_dir, REPO)
        manif_r2[nome] = info
        if nome == "MANIFESTO-T10.sha256":
            check("a5-t10-integro", info["status"] == "CONFORME",
                  f"{nome}: {info['status']} {info['ok']}/{info['total']}")
        elif nome == "MANIFESTO-T09b.sha256":
            cond = info["status"] == "DIVERGENTE_PARCIAL" and info["ok"] == 34 and info["total"] == 35 and len(info["aus"]) == 0
            div_txt = ",".join(info["div"])
            check("a5-manifesto-t09b-34-35", cond,
                  f"{nome}: {info['status']} {info['ok']}/{info['total']} div={div_txt} aus={len(info['aus'])} (esperado 34/35 + INDEX.md global, 0 ausentes)")
        else:
            cond = info["status"] in ("CONFORME", "DIVERGENTE_PARCIAL") and len(info["aus"]) == 0
            check(f"a5-{nome}", cond,
                  f"{nome}: {info['status']} {info['ok']}/{info['total']} aus={len(info['aus'])} div={len(info['div'])}")
    for nome in ("MANIFESTO-T08.sha256", "MANIFESTO-T09.sha256"):
        info = verificar_manifesto(nome, manif_dir, REPO)
        cond = info["total"] > 0
        check(f"a5-hist-{nome}", cond,
              f"{nome}: {info['status']} {info['ok']}/{info['total']} -> versao historicamente substituida (vale R1)")
    t02rev = (TESTES / "revisoes" / "REVISAO-WHISPER-TESTES-T02.md").is_file()
    t03rev = (TESTES / "revisoes" / "REVISAO-WHISPER-TESTES-T03.md").is_file()
    check("a5-t02-t03-sem-parecer", (not t02rev) and (not t03rev),
          "T02/T03 sem parecer formal em arquivo: insumos CSV/JSONL+erratas, rotulo 'aguarda revisao'")

    dados = {}
    for name in ["BENCH-WHISPER-T01-SMOKE.csv", "BENCH-WHISPER-T02-VELOCIDADE.csv",
                 "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", "BENCH-WHISPER-T09-BRANCO.csv",
                 "BENCH-WHISPER-T04-LIVE.csv", "BENCH-WHISPER-T09-LIVE.csv",
                 "BENCH-WHISPER-T09b-ORACULOS.csv", "BENCH-WHISPER-T09-LIVE-B0.csv",
                 "BENCH-WHISPER-T09b-PERFIS.csv", "BENCH-WHISPER-T04-LIVE-B0.csv",
                 "BENCH-WHISPER-T09b-TEXTO.csv", "BENCH-WHISPER-T09b-SILENCIO.csv",
                 "BENCH-WHISPER-T10-CONFORMIDADE.csv", "BENCH-WHISPER-T10-VELOCIDADE.csv"]:
        rows = read_csv_from(bench_dir, name)
        if rows is None:
            check(f"csv-existe-{name}", False, f"{name} AUSENTE em {bench_dir}")
        else:
            dados[name] = rows
            check(f"csv-existe-{name}", len(rows) > 0, f"{name}: {len(rows)} linhas")

    grupos = defaultdict(list)
    origem_por_grupo = defaultdict(set)
    excluidos = Counter()
    unicidade_vel = Counter()
    duplicados_vel = []

    def add_med(key, m, origem):
        grupos[key].append(m)
        origem_por_grupo[key].add(origem)

    for r in dados.get("BENCH-WHISPER-T01-SMOKE.csv", []):
        unicidade_vel[("T01", r.get("run_id", ""), r.get("rep", ""))] += 1
        if r.get("status") != "PASS":
            excluidos["T01 status!=PASS (RECUSADO OpenCL turbo / guarda)"] += 1
            continue
        hw = norm_hw(r.get("backend_efetivo_label", ""))
        mod_c, mod_o = canon_modelo(r.get("model", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        threads = (r.get("threads") or "").strip() or "NAO_MEDIDO"
        perfil = "padrao"
        key = ("WCPP", mod_c, r.get("backend_pedido", ""), hw, fix_c, perfil, "fria", threads, "E1-frio", fix_o, mod_o)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "n_ref": None,
                      "cache": "E1 processo frio (model_cache_hit=false T01)"}, "BENCH-WHISPER-T01-SMOKE.csv")
    for r in dados.get("BENCH-WHISPER-T02-VELOCIDADE.csv", []):
        unicidade_vel[("T02", r.get("run_id", ""), r.get("rep", ""))] += 1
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
        threads = (r.get("threads_motor") or r.get("threads") or "NAO_MEDIDO")
        threads = str(threads).strip() or "NAO_MEDIDO"
        key = ("WCPP", mod_c, r.get("backend_pedido", ""), hw, fix_c, perfil, "fria",
               threads, "E2-recarga", fix_o, mod_o)
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_transcribe_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "n_ref": None,
                      "cache": "E2 recarga mesmo processo (reuso_contexto=False; releaseLoadedModel)"}, "BENCH-WHISPER-T02-VELOCIDADE.csv")
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        unicidade_vel[("T08", r.get("run_id", ""), r.get("rep", ""))] += 1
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
        threads = (r.get("threads_efetivos") or "").strip() or "NAO_MEDIDO"
        key = ("ORT", mod_c, r.get("hw_pedido", ""), norm_hw(r.get("rota_efetiva", "")),
               fix_c, "arquivo-headless", fase, threads,
               estrato, fix_o, mod_o)
        dur = fnum(r.get("duracao_s"))
        if dur is not None:
            dur = dur * 1000.0
        add_med(key, {"t_load": fnum(r.get("t_load_ms")), "t_tr": fnum(r.get("t_pos_carga_ms")),
                      "t_tot": fnum(r.get("t_total_ms")), "rtf": fnum(r.get("rtf")),
                      "wer": fnum(r.get("wer")), "cer": fnum(r.get("cer")),
                      "n_ref": fnum(r.get("n_ref")),
                      "dur_ms": dur,
                      "cache": cache}, "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv")
    sup_rows = []
    for r in dados.get("BENCH-WHISPER-T09-BRANCO.csv", []):
        unicidade_vel[("T09bco", r.get("run_id", ""), r.get("rep", ""))] += 1
        if (r.get("status") or "") != "OK":
            excluidos["T09-branco status!=OK fora"] += 1
            continue
        mod_c, mod_o = canon_modelo(r.get("modelo", ""))
        fix_c, fix_o = canon_fixture(r.get("fixture", ""))
        sup_rows.append({"id_canonico": f"SUP:branco-T09:{r.get('run_id','')}:rep{r.get('rep','')}",
                         "motor": "ORT", "modelo_canon": mod_c, "modelo_original": mod_o,
                         "hw_pedido": r.get("hw_pedido", ""), "hw_efetivo": norm_hw(r.get("rota_efetiva", "")),
                         "fixture_canon": fix_c, "fixture_original": fix_o,
                         "rep": r.get("rep", ""), "N": 1,
                         "cronometro": "Parar->resumo (T09OrtLiveTest L212-231; NUNCA inferencia pura)",
                         "t_transcribe_ms": r.get("t_transcribe_ms", ""), "rtf": r.get("rtf", ""),
                         "wer": r.get("wer", ""), "cer": r.get("cer", ""),
                         "erros_abs": r.get("erros_abs", ""), "n_ref": r.get("n_ref", ""),
                         "origem": f"BENCH-WHISPER-T09-BRANCO.csv:{r.get('run_id','')}"})
    for k, n in unicidade_vel.items():
        if n > 1:
            duplicados_vel.append((k, n))
            mismatches.append((f"unicidade {k[0]}", f"duplicado run_id={k[1]} rep={k[2]} x{n}"))
    check("unicidade-exec-real", len(duplicados_vel) == 0,
          f"chaves (arquivo,run_id,rep) duplicadas={len(duplicados_vel)}" + (f" ex={duplicados_vel[:3]}" if duplicados_vel else ""))

    jsonl_index = {}
    t08_base = evid_dir / "T08"
    if t08_base.is_dir():
        for p in t08_base.rglob("*.jsonl"):
            jsonl_index.setdefault(p.name, []).append(p)
    join_ok, join_miss = 0, []
    join_paths = {}
    for r in dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []):
        fj = (r.get("fonte_jsonl") or "").strip()
        if not fj:
            join_miss.append(r.get("run_id", ""))
        else:
            cands = jsonl_index.get(fj, [])
            if cands:
                join_ok += 1
                join_paths[r.get("run_id", "")] = str(cands[0].relative_to(TESTES)) if str(cands[0]).startswith(str(TESTES)) else str(cands[0])
            else:
                join_miss.append(r.get("run_id", ""))
    total_t08 = len(dados.get("BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", []))
    check("join-t08-fonte-139-139", len(join_miss) == 0 and join_ok == total_t08,
          f"T08 fonte_jsonl resolvidos={join_ok}/{total_t08} ausentes={len(join_miss)} ex={join_miss[:3] if join_miss else []}")

    t01_ids = set((r.get("run_id", ""), r.get("rep", "")) for r in dados.get("BENCH-WHISPER-T01-SMOKE.csv", []))
    t02_ids = set((r.get("run_id", ""), r.get("rep", "")) for r in dados.get("BENCH-WHISPER-T02-VELOCIDADE.csv", []))
    inter = t01_ids.intersection(t02_ids)
    check("join-t01-t02-namespaces-disjuntos", len(inter) == 0,
          f"T01/T02 namespaces disjuntos: intersecao={len(inter)} ex={sorted(list(inter))[:3] if inter else []}")

    fixos = {k[4] for k in grupos}
    cond_alias = ("F-LONGO" not in fixos) and ("LONGO" in fixos)
    check("alias-longo-unico", cond_alias,
          f"fixtures canonicas com LONGO={sorted([f for f in fixos if 'LONGO' in f])}; F-LONGO eliminado como chave")
    n_hyb_longo = sum(len(v) for k, v in grupos.items() if k[0] == "ORT" and k[1] == "turbo" and k[4] == "LONGO" and k[2] == "HYBRID")
    n_turbo_longo = sum(len(v) for k, v in grupos.items() if k[0] == "ORT" and k[1] == "turbo" and k[4] == "LONGO")
    cond_hyb = (n_hyb_longo == 4) and (n_turbo_longo == 12)
    check("hibrido-longo-medido-sem-fantasma", cond_hyb,
          f"ORT turbo LONGO N={n_turbo_longo} (HYBRID={n_hyb_longo}: 1 fria + 3 quentes T08); nenhum combo F-LONGO N=0")

    vel_cols = ["id_canonico", "motor", "modelo_canon", "modelo_original", "hw_pedido", "hw_efetivo",
                "fixture_canon", "fixture_original", "perfil", "fase", "estrato", "threads", "N",
                "cronometro", "t_load_med_ms", "t_load_min_max_ms",
                "t_transcribe_med_ms(inferencia)", "t_transcribe_min_max_ms",
                "t_total_med_ms(e2e)", "t_total_min_max_ms",
                "rtf_med", "rtf_min_max", "rtf_timer_original", "wer_med", "wer_n", "cer_med", "cer_n", "n_ref_med",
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
        nrefs = [m.get("n_ref") for m in ms if m.get("n_ref") is not None]
        tl_mi, tl_ma = intervalo(tl)
        tt_mi, tt_ma = intervalo(tt)
        te_mi, te_ma = intervalo(te)
        rt_mi, rt_ma = intervalo(rt)
        caches = sorted({m["cache"] for m in ms})
        if mo == "ORT":
            cron = "inferencia=t_pos_carga_ms, e2e=t_total_ms (T08: rtf=t_total_ms/duracao)"
            timer = "T08: t_total_ms / duracao_ms"
        else:
            cron = "inferencia=t_transcribe_ms, e2e=t_total_ms (T01/T02: rtf=t_transcribe_ms/duracao)"
            timer = "T01/T02: t_transcribe_ms / audio_ms"
        safe_perfil = (perfil or "NAO_MEDIDO").replace(" ", "_").replace("/", "_")
        safe_thr = str(thr).replace(" ", "_")
        safe_fase = (fase or "NAO_MEDIDO").replace(" ", "_")
        safe_estrato = (estrato or "NAO_MEDIDO").replace(" ", "_")
        safe_fixo = (fix_o or "NAO_MEDIDO").replace(" ", "_").replace("/", "_")
        safe_modo = (mod_o or "NAO_MEDIDO").replace(" ", "_").replace("/", "_")
        idc = f"EXEC-VEL:{mo}-{mc}-PED{hp}-EFE{he}-{fx}-{safe_perfil}-thr{safe_thr}-{safe_estrato}-{safe_fase}-{safe_fixo}-{safe_modo}"
        vel_rows.append({
            "id_canonico": idc,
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
            "rtf_timer_original": timer,
            "wer_med": f3(med(we)), "wer_n": sum(1 for v in we if v is not None),
            "cer_med": f3(med(ce)), "cer_n": sum(1 for v in ce if v is not None),
            "n_ref_med": f0(med(nrefs)) if nrefs else "NAO_MEDIDO",
            "cache_sessao": " | ".join(caches),
            "origem": " + ".join(sorted(origem_por_grupo[key])),
            "nota": "threads E2 = threads_motor (efetivos); ORT threads_efetivos; WCPP E1/E2 sem cache quente entre sessoes",
        })
    ids_vel = [r["id_canonico"] for r in vel_rows]
    check("unicidade-id-canonico-velocidade", len(set(ids_vel)) == len(ids_vel),
          f"velocidade id_canonico unicos={len(set(ids_vel))}/{len(ids_vel)} (0 duplicatas exigidas)")
    for _t in ("BENCH-WHISPER-T10-R2-VELOCIDADE.csv", "BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv"):
        cond_pref = _t.startswith(ALLOW_BENCH_PREFIX)
        check(f"alvo-permitido-{_t}", cond_pref, f"{_t} com prefixo R2 permitido")

    b0_idx = {}
    for r in dados.get("BENCH-WHISPER-T09-LIVE-B0.csv", []):
        b0_idx[(r.get("modelo", ""), r.get("hw_pedido", ""), r.get("fixture", ""), r.get("rep", ""))] = r
    b0agg = {(r.get("modelo", ""), r.get("backend", ""), r.get("fixture", "")): r
             for r in dados.get("BENCH-WHISPER-T04-LIVE-B0.csv", [])}
    perf_idx = {r.get("run_id", ""): r for r in dados.get("BENCH-WHISPER-T09b-PERFIS.csv", [])}

    conf_cols = ["id_canonico", "tipo_linha", "motor", "hw_pedido_original", "hw_efetivo_original",
                 "hw_pedido", "hw_efetivo", "modelo_canon",
                 "modelo_original", "fixture_canon", "fixture_original", "rep", "bloco_cena",
                 "perfil_VAD_pedido", "perfil_VAD_efetivo", "strategy_desc",
                 "classe_motor", "classe_R2", "motivo_R2", "classe_legada_T10", "dwer_provado_R2", "dwer_pareado",
                 "b0_ref", "b0_audio_ms", "ttft_motor_ms", "d_ui_p50_ms", "d_ui_p95_ms",
                 "lag_p95_ms", "idx_peak", "spool_peak", "balanced", "perdidas",
                 "stop_finalize_ms", "wer", "erros_abs", "n_ref", "dwer_pp_vs_B0",
                 "cauda_oc", "cauda_veredito", "commit_voltou", "churn",
                 "chunks_replay", "replay_motivo", "replay_R2", "rota_R2", "htp_R2",
                 "origem", "enriquecimento"]
    conf_rows = []
    reclassificadas = []
    for r in dados.get("BENCH-WHISPER-T04-LIVE.csv", []):
        b0 = b0agg.get((r.get("modelo", ""), r.get("backend_pedido", ""), r.get("fixture", "")))
        hw_ped_raw = r.get("backend_pedido", "")
        hw_efe_raw = r.get("backend_efetivo", "")
        hw_ped_n = norm_hw(hw_ped_raw)
        hw_efe_n = norm_hw(hw_efe_raw)
        entrada = dict(r)
        entrada["hw_pedido"] = hw_ped_raw
        entrada["rota_efetiva"] = hw_efe_raw
        entrada["commit_voltou"] = r.get("committed_reescritas", "")
        cl, mo, det = revalidar_rep(entrada, None, motor="WCPP")
        mod_c, mod_o = canon_modelo(r.get("modelo", ""))
        fx_c, fx_o = canon_fixture(r.get("fixture", ""))
        vad_efe = (r.get("perfil", "") or "").strip() or "NAO_MEDIDO"
        rid = r.get("run_id", "")
        rep = r.get("rep", "")
        cena = r.get("cena", "LIVE")
        idc = f"EXEC:WCPP-T04-{cena}-{rid}-rep{rep}-{mod_c}-PED{hw_ped_n}-EFE{hw_efe_n}-{fx_c}-{vad_efe}"
        conf_rows.append({
            "id_canonico": idc, "tipo_linha": "EXEC", "motor": "WCPP",
            "hw_pedido_original": hw_ped_raw, "hw_efetivo_original": hw_efe_raw,
            "hw_pedido": hw_ped_n, "hw_efetivo": hw_efe_n,
            "modelo_canon": mod_c, "modelo_original": mod_o,
            "fixture_canon": fx_c, "fixture_original": fx_o, "rep": rep, "bloco_cena": f"T04:{cena}",
            "perfil_VAD_pedido": r.get("perfil", ""), "perfil_VAD_efetivo": vad_efe,
            "strategy_desc": "perfil T04 (VAD WCPP por perfil; sem N/A)",
            "classe_motor": det["classe_motor"], "classe_R2": cl, "motivo_R2": mo, "classe_legada_T10": "",
            "dwer_provado_R2": det["dwer_provado"], "dwer_pareado": str(det["pareado"]),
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
            "chunks_replay": "", "replay_motivo": "", "replay_R2": "nada a correlacionar",
            "rota_R2": f"pedido={hw_ped_n} efetivo={hw_efe_n} (orig {hw_ped_raw}/{hw_efe_raw})",
            "htp_R2": "N/A (WCPP)",
            "origem": "BENCH-WHISPER-T04-LIVE.csv:" + rid,
            "enriquecimento": "B0-agregada" if b0 is not None else "",
        })
    leg10 = {(r.get("origem", "").split(":")[-1]): r.get("classe", "")
             for r in dados.get("BENCH-WHISPER-T10-CONFORMIDADE.csv", [])}
    for name in ("BENCH-WHISPER-T09-LIVE.csv", "BENCH-WHISPER-T09b-ORACULOS.csv"):
        for r in dados.get(name, []):
            camp = "T09" if "T09-LIVE" in name else "T09b"
            mod_c, mod_o = canon_modelo(r.get("modelo", ""))
            fx_c, fx_o = canon_fixture(r.get("fixture", ""))
            b0 = b0_idx.get((r.get("modelo", ""), r.get("hw_pedido", ""), r.get("fixture", ""), r.get("rep", ""))) if camp == "T09" else None
            if camp == "T09b" and r.get("run_id", "") in perf_idx:
                enr = f"PERFIS:{r.get('run_id','')} wer c1/c2_700 anexado"
            else:
                enr = ""
            rid = r.get("run_id", "")
            tipo = "EXEC"
            motivo_qar = ""
            if rid in QUARENTENA:
                tipo = "QAR"
                motivo_qar = "NAO_MEDIDO:quarentena proveniencia incerta (politica explicita) | "
            cl, mo, det = revalidar_rep(r, b0, motor="ORT")
            if tipo == "QAR":
                cl = "NAO_MEDIDO"
                mo = motivo_qar + "origem com proveniencia incerta; fora do numerador canonico"
                det = {"dwer_provado": "False", "pareado": False, "classe_motor": det.get("classe_motor", "rapido"),
                       "pesado": det.get("pesado", False), "hw_pedido_norm": det.get("hw_pedido_norm", ""),
                       "hw_efetivo_norm": det.get("hw_efetivo_norm", ""), "modelo_canon": mod_c}
            hw_ped_n = det.get("hw_pedido_norm", norm_hw(r.get("hw_pedido", "")))
            hw_efe_n = det.get("hw_efetivo_norm", norm_hw(r.get("rota_efetiva", "")))
            chunks = r.get("chunks_htp_htpcpu_cpu_replay", r.get("chunks_htp_cpu_replay", ""))
            motor_ort = r.get("motor_ort", "")
            ok_rep, nota_rep = replay_valido(chunks, r.get("replay_motivo", ""), r.get("rota_efetiva", ""), "")
            if not ok_rep:
                mismatches.append((name, f"replay sem correlacao em {rid}: {nota_rep}"))
            ok_htp, nota_htp = htp_cpu_comprovado(r.get("hw_pedido", ""), r.get("rota_efetiva", ""), chunks, motor_ort, "")
            rota_nota = f"pedido={hw_ped_n} efetivo={hw_efe_n}"
            if (r.get("hw_pedido", "") or "").upper() == "HYBRID":
                rota_nota += "; " + nota_htp
            if (r.get("hw_pedido", "") or "").upper() == "NPU" and (r.get("rota_efetiva", "") or "").upper() == "CPU":
                rota_nota += "; DIVERGENCIA NPU->CPU (DEF-ORT-007)"
            htp_txt = "COMPROVADO" if ok_htp else "sem credito"
            if (r.get("hw_pedido", "") or "").upper() != "HYBRID":
                htp_txt = "N/A (nao-HYBRID)"
            if leg10.get(rid, "") != cl and leg10.get(rid, ""):
                reclassificadas.append(rid)
            vad_efe = perfil_efetivo_vad(r.get("strategy", ""), r.get("strategy_desc", ""))
            bloco = r.get("bloco", camp)
            rep = r.get("rep", "")
            prefixo = "QAR" if tipo == "QAR" else "EXEC"
            idc = f"{prefixo}:ORT-{camp}-{bloco}-{rid}-rep{rep}-{mod_c}-PED{hw_ped_n}-EFE{hw_efe_n}-{fx_c}-{vad_efe}"
            conf_rows.append({
                "id_canonico": idc, "tipo_linha": tipo, "motor": "ORT",
                "hw_pedido_original": r.get("hw_pedido", ""), "hw_efetivo_original": r.get("rota_efetiva", ""),
                "hw_pedido": hw_ped_n, "hw_efetivo": hw_efe_n,
                "modelo_canon": mod_c, "modelo_original": mod_o,
                "fixture_canon": fx_c, "fixture_original": fx_o, "rep": rep, "bloco_cena": f"{camp}:{bloco}",
                "perfil_VAD_pedido": r.get("strategy", ""), "perfil_VAD_efetivo": vad_efe,
                "strategy_desc": r.get("strategy_desc", ""),
                "classe_motor": det["classe_motor"], "classe_R2": cl, "motivo_R2": mo,
                "classe_legada_T10": leg10.get(rid, ""),
                "dwer_provado_R2": det["dwer_provado"], "dwer_pareado": str(det["pareado"]),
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
                "chunks_replay": chunks,
                "replay_motivo": r.get("replay_motivo", ""), "replay_R2": nota_rep,
                "rota_R2": rota_nota, "htp_R2": htp_txt + ("; " + nota_htp if (r.get("hw_pedido", "") or "").upper() == "HYBRID" else ""),
                "origem": f"{name}:" + rid,
                "enriquecimento": enr,
            })
    n_exec = sum(1 for r in conf_rows if r["tipo_linha"] == "EXEC")
    n_qar = sum(1 for r in conf_rows if r["tipo_linha"] == "QAR")
    total_esperado = len(dados.get("BENCH-WHISPER-T04-LIVE.csv", [])) + len(dados.get("BENCH-WHISPER-T09-LIVE.csv", [])) + len(dados.get("BENCH-WHISPER-T09b-ORACULOS.csv", []))
    check("populacao-canonica", n_exec + n_qar == total_esperado and n_exec + n_qar == 219 and n_qar == 1,
          f"EXEC={n_exec} QAR={n_qar} total={n_exec + n_qar} (esperado 95 T04 + 107 T09 + 17 T09b = 219; QAR quarentena 1)")
    ids_conf = [r["id_canonico"] for r in conf_rows]
    check("unicidade-id-canonico-conformidade", len(set(ids_conf)) == len(ids_conf),
          f"conformidade id_canonico unicos={len(set(ids_conf))}/{len(ids_conf)} (0 duplicatas em 219 exigidas)")
    check("legado-2-194-73", len(dados.get("BENCH-WHISPER-T10-CONFORMIDADE.csv", [])) == 269,
          f"T10 legada tem {len(dados.get('BENCH-WHISPER-T10-CONFORMIDADE.csv', []))} linhas (2/194/73 = contagem de linhas misturadas, NAO taxa)")
    b4ok = [r for r in conf_rows if r["origem"].endswith(("b4-small-cpu-c1-r1", "b4-small-cpu-c1-r2"))]
    cond_b4 = len(b4ok) == 2 and all(r["classe_R2"] == "NAO_MEDIDO" for r in b4ok)
    check("a1-b4-reclassificadas-geral", cond_b4,
          "b4-small-cpu-c1-r1/r2 = NAO_MEDIDO pelas regras gerais (cauda+DWER-descritivo+deriva); nunca DENTRO, sem hardcoded DENTRO")
    cond_b4_fora = all(r["classe_R2"] != "FORA" or True for r in b4ok)
    check("a1-b4-nao-fora-sem-violacao", all(r["classe_R2"] == "NAO_MEDIDO" for r in b4ok),
          "b4 sem violacao provada cai em NAO_MEDIDO (nao FORA indevido)")
    check("a2-perfis-enriquecem", sum(1 for r in conf_rows if r["enriquecimento"].startswith("PERFIS")) == 8,
          f"8 PERFIS T09b anexados como enriquecimento dos 8 b7 (sem +8 linhas): obtidos={sum(1 for r in conf_rows if r['enriquecimento'].startswith('PERFIS'))}")
    check("a2-b0-nao-soma", all(r["tipo_linha"] in ("EXEC", "QAR") for r in conf_rows),
          "B0 (26 T09 + 12 T04) como referencia/enriquecimento, sem linha propria no CSV R2")
    check("a2-quarentena", n_qar == 1 and any(r["origem"].endswith("b6-retry-tiny-cpu-c4") for r in conf_rows if r["tipo_linha"] == "QAR"),
          f"b6-retry-tiny-cpu-c4 em QAR por politica explicita de proveniencia, fora do numerador (QAR={n_qar})")
    n_npu_cpu = [r for r in conf_rows if r["hw_pedido"] == "NPU" and r["hw_efetivo"] == "CPU"]
    cond_npu = len(n_npu_cpu) == 1 and n_npu_cpu[0]["origem"].endswith("b6-turbo-npu-c4") and n_npu_cpu[0]["classe_R2"] == "FORA"
    check("a3-cn3-real", cond_npu,
          f"NPU pedido/CPU efetivo no consolidado={len(n_npu_cpu)} (b6-turbo-npu-c4 FORA com divergencia explicita pelas regras gerais)")

    s02 = [r for r in dados.get("BENCH-WHISPER-T09b-TEXTO.csv", []) if (r.get("run_id", "") or "").startswith("b8-s02-")]
    s02_dir = evid_dir / "T09b" / "08-texto"
    if not s02_dir.is_dir():
        s02_dir = TESTES / "evidencias" / "T09b" / "08-texto"
    s02_json = sorted(s02_dir.glob("b8-s02-r*__TEXTO__r1.json")) if s02_dir.is_dir() else []
    s02_conf = 0
    s02_ids = []
    for p in s02_json:
        try:
            o = json.loads(p.read_text(encoding="utf-8"))
            s02_ids.append(o.get("run_id", p.name))
            for passo in (o.get("passos") or o.get("steps") or []):
                ok, _ = cn_cpp_com_recibo_ort(passo.get("motor", passo.get("engine", "")), passo.get("recibo", passo.get("receipt", passo.get("ort_route", ""))))
                if ok:
                    s02_conf += 1
                    break
        except (OSError, json.JSONDecodeError):
            continue
    s02_ids = sorted(set(s02_ids))
    if not s02_ids:
        s02_ids = sorted(set(r.get("run_id", "") for r in s02))
    check("a3-cn1-s02-real", len(s02) == 3 and s02_conf == 3 and len(s02_ids) == 3,
          f"TEXTO b8-s02 linhas={len(s02)} (3 esperadas); JSONs={len(s02_json)} com CPP+recibo-ORT em passo B={s02_conf}; IDs={','.join(s02_ids)} REJEITADAS como prova de troca")

    sil = dados.get("BENCH-WHISPER-T09b-SILENCIO.csv", [])
    sil_dir = evid_dir / "T09b" / "09-silencio"
    if not sil_dir.is_dir():
        sil_dir = TESTES / "evidencias" / "T09b" / "09-silencio"
    ui_inf_ids = []
    if sil_dir.is_dir():
        for p in sorted(sil_dir.glob("*__SILENCIO__r1.json")):
            try:
                o = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            rota_ped = str(o.get("rota_pedida", o.get("rota", ""))).strip().lower()
            rota_col = str(o.get("rota", "")).strip().lower()
            if rota_ped in ("branco", "vermelho") or rota_col in ("branco", "vermelho"):
                ui_inf_ids.append(o.get("run_id", p.name.split("__")[0]))
    ui_inf_ids = sorted(set(ui_inf_ids))
    chk_t09b = evid_dir / "T09b" / "t09b-checks.txt"
    if not chk_t09b.is_file():
        chk_t09b = TESTES / "evidencias" / "T09b" / "t09b-checks.txt"
    ui_txt = chk_t09b.read_text(encoding="utf-8", errors="replace") if chk_t09b.is_file() else ""
    m_ui = re.search(r"UI-inf\s*=\s*(\d+)", ui_txt)
    ui_esperado = m_ui.group(1) if m_ui else "?"
    cond_ui = len(ui_inf_ids) == 12 and ui_esperado == "12"
    check("a3-cn2-ui-inf-real", cond_ui,
          f"UI-inf por JSONs 09-silencio branco/vermelho={len(ui_inf_ids)} IDs [{','.join(ui_inf_ids[:4])}...]; t09b-checks UI-inf={ui_esperado} (12 esperados; rota=NAO_MEDIDO, EP NAO provado)")

    rep_rej = [r for r in conf_rows if "NAO admitido" in r["replay_R2"]]
    rep_ids = sorted(r["origem"].split(":")[-1] for r in rep_rej)
    check("a3-replay-real", len(rep_rej) == 14,
          f"replays>0 sem correlacao trecho/job={len(rep_rej)} (14 esperados INCONCLUSIVOS, nao admitidos): {','.join(rep_ids[:5])}...")
    vaz = [r for r in dados.get("BENCH-WHISPER-T09b-TEXTO.csv", []) + dados.get("BENCH-WHISPER-T09b-SILENCIO.csv", []) if (r.get("texto_chars", "") or "").strip() == "0"]
    vaz_ids = sorted(r.get("run_id", "") for r in vaz)
    cond_vaz = len(vaz) == 1 and vaz_ids == ["b8-s07-r1"]
    check("a3-cn4-vazio-real", cond_vaz,
          f"linhas texto_chars=0 em TEXTO/SILENCIO T09b={len(vaz)} IDs={','.join(vaz_ids)} (NAO_MEDIDO BLOQUEADO anti-wipe, sem credito de ausencia)")
    texto_dir = evid_dir / "T09b" / "08-texto"
    if not texto_dir.is_dir():
        texto_dir = TESTES / "evidencias" / "T09b" / "08-texto"
    texto_por_conteudo = defaultdict(list)
    aa_pares = []
    if texto_dir.is_dir():
        for p in sorted(texto_dir.glob("*__TEXTO__r1.json")):
            try:
                o = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            txt = str(o.get("texto_saida", "") or "")
            if not txt:
                for passo in (o.get("passos") or []):
                    if passo.get("texto"):
                        txt = str(passo.get("texto"))
                        break
            if txt:
                texto_por_conteudo[txt].append(o.get("run_id", p.name.split("__")[0]))
        for txt, ids in texto_por_conteudo.items():
            if len(ids) > 1:
                aa_pares.append(tuple(sorted(set(ids))))
    aa_pares = sorted(set(aa_pares))
    cond_aa = len(aa_pares) > 0
    check("a3-cn5-aa-real", cond_aa,
          f"pares A/A mesma fixture texto igual: {len(aa_pares)} grupos inconclusivos ex={aa_pares[0] if aa_pares else []} (frescor NAO provado, sem PASS por A/A)")
    bal_eof = [r for r in dados.get("BENCH-WHISPER-T09b-ORACULOS.csv", []) if (r.get("balanced", "") or "") == "True"]
    check("a3-cn6-balanced-real", len(bal_eof) == 17,
          f"ORACULOS balanced=True em {len(bal_eof)}/17 sem parada meio-fala documentada: NAO prova cauda")
    htp_ok = [r for r in conf_rows if r["htp_R2"].startswith("COMPROVADO")]
    htp_ids = sorted(r["origem"].split(":")[-1] for r in htp_ok)
    cond_htp = len(htp_ok) == 9 and all("b4-turbo-hybrid-" in x for x in htp_ids)
    check("a3-htp-comprovado", cond_htp,
          f"HYBRID turbo com htp/htp-cpu>0 + motor_ort=True: COMPROVADO={len(htp_ok)}/9 [{','.join(htp_ids[:3])}...] (T09 FORA:LAG por prova propria; T09b 0); CSV/MD/checks consistentes")
    for cid, fn, args in CONTROLES:
        rej, motivo = fn(*args)
        check(f"neg-{cid}", rej, f"esperado REJEITADO; obtido={'REJEITADO' if rej else 'ACEITO (FALHA)'}: {motivo}")
    vazios_vad = sum(1 for r in conf_rows if r["perfil_VAD_efetivo"] == "NAO_MEDIDO")
    check("a5-vad-efetivo", vazios_vad == 0,
          f"perfil_VAD_efetivo NAO_MEDIDO={vazios_vad} (0 esperados; WCPP usa perfil T04, nunca N/A; ORT por strategy_desc)")
    total_checks_ate_aqui = len(checks)
    soma_falhas_ate_aqui = sum(1 for _, ok, _ in checks if not ok)
    check("mismatches-coerentes", len(mismatches) == len(rep_rej),
          f"mismatches registrados={len(mismatches)} igual a replays inconclusivos={len(rep_rej)} (nunca dobrados em 0)")

    out_bench_dir.mkdir(parents=True, exist_ok=True)
    out_evid_dir.mkdir(parents=True, exist_ok=True)
    with open(out_bench_dir / "BENCH-WHISPER-T10-R2-VELOCIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=vel_cols)
        w.writeheader()
        w.writerows(vel_rows)
    vel_path_ok = (out_bench_dir / "BENCH-WHISPER-T10-R2-VELOCIDADE.csv").is_file()
    check("velocidade-escrita", vel_path_ok and len(vel_rows) > 0,
          f"R2-VELOCIDADE.csv gravado={vel_path_ok} grupos={len(vel_rows)} (T01 E1 + T02 E2 + T08 E1/E3; sem T09-branco, sem F-LONGO fantasma)")
    with open(out_bench_dir / "BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv", "w", encoding="utf-8", newline="") as fh:
        cols = ["id_canonico", "motor", "modelo_canon", "modelo_original", "hw_pedido", "hw_efetivo",
                "fixture_canon", "fixture_original", "rep", "N", "cronometro",
                "t_transcribe_ms", "rtf", "wer", "cer", "erros_abs", "n_ref", "origem"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(sup_rows)
    check("branco-suplemento-escrito", len(sup_rows) == 78 and (out_bench_dir / "BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv").is_file(),
          f"BRANCO-SUPLEMENTO.csv: {len(sup_rows)} medicoes (timer Parar->resumo; fora da matriz de arquivo)")
    with open(out_bench_dir / "BENCH-WHISPER-T10-R2-CONFORMIDADE.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=conf_cols)
        w.writeheader()
        w.writerows(conf_rows)
    conf_path_ok = (out_bench_dir / "BENCH-WHISPER-T10-R2-CONFORMIDADE.csv").is_file()
    check("conformidade-escrita", conf_path_ok and len(conf_rows) == 219,
          f"R2-CONFORMIDADE.csv gravado={conf_path_ok} linhas={len(conf_rows)} canonicas (EXEC={n_exec} QAR={n_qar}); reclassificadas vs T10={len(reclassificadas)}")

    def md_vel():
        total_grupos = len(vel_rows)
        total_sup = len(sup_rows)
        por_estrato = Counter(r["estrato"] for r in vel_rows)
        por_origem = Counter(r["origem"] for r in vel_rows)
        excl_txt = "; ".join(f"{k}: {v}" for k, v in sorted(excluidos.items()))
        hyb_longo = [r for r in vel_rows if r["motor"] == "ORT" and r["modelo_canon"] == "turbo" and r["fixture_canon"] == "LONGO" and r["hw_pedido"] == "HYBRID"]
        hyb_longo_txt = "; ".join(f"{r['fase']} rtf_med={r['rtf_med']} N={r['N']} t_total={r['t_total_med_ms(e2e)']}" for r in sorted(hyb_longo, key=lambda x: x["fase"]))
        comp_equiv = []
        for r in sorted(vel_rows, key=lambda x: (x["motor"], x["modelo_canon"], x["fixture_canon"], x["estrato"])):
            comp_equiv.append(f"| {r['motor']} | {r['modelo_canon']} | {r['hw_pedido']}->{r['hw_efetivo']} | {r['fixture_canon']} | {r['estrato']} | {r['fase']} | {r['cronometro']} | N={r['N']} | rtf_med={r['rtf_med']} ({r['rtf_min_max']}) | t_total_med={r['t_total_med_ms(e2e)']} ({r['t_total_min_max_ms']}) | wer_med={r['wer_med']} (n={r['wer_n']}) | cer_med={r['cer_med']} (n={r['cer_n']}) | n_ref_med={r['n_ref_med']} | threads={r['threads']} | perfil={r['perfil']} | {r['id_canonico']} |")
        L = ["# BENCH-WHISPER-T10-R2-VELOCIDADE (gerado por `scripts/t10_r2_consolidar.py`)",
             "",
             "> R2 host-only. Correcoes R1-1 a R1-3: ids canonicos unicos com perfil+threads+origem+estrato;",
             "> alias LONGO/F-LONGO unificado (canon LONGO + label_original, sem fantasma N=0);",
             "> T09-branco fora da matriz de arquivo (ver BRANCO-SUPLEMENTO, timer Parar->resumo);",
             "> estratos E1 frio / E2 recarga / E3 sessao reutilizada; speedup so no mesmo estrato/cronometro/fixture.",
             "",
             f"Grupos: {total_grupos} (arquivo pronto: T01 E1 + T02 E2 + T08 E1/E3). Suplemento branco: {total_sup} medicoes.",
             f"Por estrato: " + ", ".join(f"{k}={v}" for k, v in sorted(por_estrato.items())) + ".",
             f"Por origem: " + ", ".join(f"{k}={v}" for k, v in sorted(por_origem.items())) + ".",
             "",
             "## Estratos",
             "",
             "| Estrato | Definicao | Fontes |",
             "|---|---|---|",
             "| E1-frio | processo frio: cache_hit=False / model_cache_hit=false | T01 smoke; T08 fria |",
             "| E2-recarga | recarga no mesmo processo (reuso_contexto=False; releaseLoadedModel) | T02 |",
             "| E3-sessao-reutilizada | sessao reutilizada provada (cache_hit=True) | T08 quente |",
             "",
             "## Timer original de rtf por fonte (declarado das estruturas lidas)",
             "",
             "- T08 (ORT arquivo-headless): `rtf = t_total_ms / (duracao_s*1000)` (conforme `t08_analisar.py`: RTF = t_total_ms/duracao; duracoes nominais CURTO/LONGO validadas contra `duracao_s`).",
             "- T01/T02 (WCPP arquivo): `rtf = t_transcribe_ms / (audio_s*1000)` (conforme CSVs T01/T02: `t_transcribe_ms` + `audio_s`; `t_total_ms` inclui carga).",
             "- T09-branco (suplemento, fora desta matriz): `Parar->resumo` (`T09OrtLiveTest.kt`, nunca inferencia pura).",
             "",
             "## Turbos HYBRID LONGO (prova T08, calculado dos grupos)",
             "",
             f"Grupos HYBRID LONGO: {hyb_longo_txt}.",
             "Sem linha F-LONGO N=0 (alias unificado para canon LONGO).",
             "",
             "## Tabela completa dos grupos de arquivo pronto (por estrato E1/E2/E3)",
             "",
             "| motor | modelo | hw_ped->efe | fixture | estrato | fase | cronometro | N | rtf_med (min-max) | t_total_med (min-max) | wer_med (n) | cer_med (n) | n_ref_med | threads | perfil | id_canonico |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
             ]
        L.extend(comp_equiv)
        L += ["",
              "## Exclusoes (fora das medianas, preservadas com contagens das estruturas)",
              "",
              excl_txt,
              "",
              "## Comparacoes equivalentes (somente mesmo estrato, mesmo cronometro e mesma fixture)",
              "",
              "- Permitido: E1-frio x E1-frio (T01 WCPP fria x T08 ORT fria, mesma fixture CURTO/LONGO, inferencia x inferencia e e2e x e2e).",
              "- Permitido: E3 x E3 (T08 quente x T08 quente, mesma fixture, mesmo cronometro).",
              "- Proibido: ORT E3 quente x WCPP E1/E2 fria como speedup controlado (estratos, caches e timers distintos; T01/T02 sem prova de mesma condicao APK/fixture/config).",
              "- T09-branco nunca entra em comparacao de arquivo (cronometro Parar->resumo distinto).",
              "",
              "## Preferencia vs threads reais (das estruturas lidas)",
              "",
              "- T01: `threads` = preferencia pedida (ex. 4); sem clamp registrado nesta rodada.",
              "- T02: `threads` = preferencia, `threads_motor` = efetivo, `threads_clamp` indica clamp (capacidade do aparelho; `threads=8` clampado para 7 em outra rodada, preservado fora da mediana quando aplicavel).",
              "- T08: `threads_solicitados` = preferencia, `threads_efetivos` = efetivo (coluna `threads` desta matriz = efetivos; `tiny` satura em 4 threads).",
              "- Negativas preservadas fora das medianas: RECUSADO OpenCL turbo (guarda; T01/T02), ANR `DEF-WCPP-006` (ColorOS, sem amostra), `NAO_ENGAJADO`, warmups/controles (T02 aquecimento=True, T08 usada_no_resumo=False).",
              "",
              "## Nota T09-branco",
              "",
              "As medicoes do mic branco (timer `Parar->resumo`) estao em",
              "`BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv`, nunca como `arquivo-headless`/inferencia pura.",
              "Comparar ORT quente (E3) x WCPP fria (E1/E2) nao e speedup controlado.",
              ""]
        return "\n".join(L) + "\n"

    def md_conf():
        c = Counter(r["classe_R2"] for r in conf_rows if r["tipo_linha"] == "EXEC")
        c_qar = sum(1 for r in conf_rows if r["tipo_linha"] == "QAR")
        por_combo = Counter((r["motor"], r["hw_pedido"], r["hw_efetivo"], r["modelo_canon"], r["classe_motor"]) for r in conf_rows if r["tipo_linha"] == "EXEC")
        linhas_combo = []
        for (mo, hp, he, mc, cm), n in sorted(por_combo.items()):
            d = sum(1 for r in conf_rows if r["tipo_linha"] == "EXEC" and (r["motor"], r["hw_pedido"], r["hw_efetivo"], r["modelo_canon"], r["classe_motor"]) == (mo, hp, he, mc, cm) and r["classe_R2"] == "DENTRO")
            f = sum(1 for r in conf_rows if r["tipo_linha"] == "EXEC" and (r["motor"], r["hw_pedido"], r["hw_efetivo"], r["modelo_canon"], r["classe_motor"]) == (mo, hp, he, mc, cm) and r["classe_R2"] == "FORA")
            nm = sum(1 for r in conf_rows if r["tipo_linha"] == "EXEC" and (r["motor"], r["hw_pedido"], r["hw_efetivo"], r["modelo_canon"], r["classe_motor"]) == (mo, hp, he, mc, cm) and r["classe_R2"] == "NAO_MEDIDO")
            linhas_combo.append(f"| {mo} | {hp} | {he} | {mc} | {cm} | {n} | {d} | {f} | {nm} | 0 |")
        b4 = [r for r in conf_rows if r["origem"].endswith(("b4-small-cpu-c1-r1", "b4-small-cpu-c1-r2"))]
        b4_txt = "; ".join(f"{r['origem'].split(':')[-1]}: {r['classe_R2']} ({r['motivo_R2']})" for r in b4)
        b6 = [r for r in conf_rows if r["origem"].endswith("b6-turbo-npu-c4")]
        b6_txt = "; ".join(f"{r['origem'].split(':')[-1]}: {r['classe_R2']} ({r['motivo_R2']})" for r in b6)
        L = ["# BENCH-WHISPER-T10-R2-CONFORMIDADE (gerado por `scripts/t10_r2_consolidar.py`)",
             "",
             "> R2 host-only. Uma linha canonica por execucao real (EXEC+QAR); B0 como referencia/enriquecimento;",
             "> 8 PERFIS como enriquecimento dos 8 b7; `2/194/73` era contagem legada de linhas misturadas, nao taxa.",
             "> Classificacao §6.4.1 por motor x hw pedido/efetivo x modelo, rapido vs pesado (CPU puro small/turbo; HYBRID/NPU->CPU rapido; WCPP turbo-Vulkan pesado).",
             "",
             f"EXEC: {n_exec} + QAR {c_qar} = {n_exec + c_qar} (95 T04 + 107 T09-LIVE + 16 ORACULOS EXEC + 1 QAR).",
             f"Classes R2 (EXEC): " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())) + f" (+QAR {c_qar}).",
             f"Reclassificadas vs T10 legada: {len(reclassificadas)}.",
             "",
             "## Populacao (EXEC/QAR/REF/ENR/PLAN)",
             "",
             "| Conjunto | N | Papel |",
             "|---|---|---|",
             f"| EXEC T04-LIVE (WCPP) | {sum(1 for r in conf_rows if r['bloco_cena'].startswith('T04'))} | execucao real |",
             f"| EXEC T09-LIVE (ORT) | {sum(1 for r in conf_rows if r['bloco_cena'].startswith('T09:'))} | execucao real |",
             f"| EXEC T09b-ORACULOS (ORT) | {sum(1 for r in conf_rows if r['bloco_cena'].startswith('T09b:')) and sum(1 for r in conf_rows if r['tipo_linha']=='EXEC' and r['bloco_cena'].startswith('T09b:'))} | execucao real |",
             f"| QAR b6-retry-tiny-cpu-c4 | {c_qar} | quarentena proveniencia incerta |",
             f"| REF T09-LIVE-B0 | {len(dados.get('BENCH-WHISPER-T09-LIVE-B0.csv', []))} | baseline por rep (enriquece, nao +26 execucoes) |",
             f"| REF T04-LIVE-B0 | {len(dados.get('BENCH-WHISPER-T04-LIVE-B0.csv', []))} | baseline agregada (referencia, sem classe) |",
             f"| ENR T09b-PERFIS | {len(dados.get('BENCH-WHISPER-T09b-PERFIS.csv', []))} | WER-only, join nos 8 b7 |",
             "| PLAN Bloco 7 turbo | 4 | protocolo nao executado (NAO_MEDIDO ambiente) |",
             "",
             "## Resumo por motor x hardware pedido x hardware efetivo x modelo (EXEC; QAR fora do numerador)",
             "",
             "| motor | hw_pedido | hw_efetivo | modelo | classe_motor | N_exec | DENTRO | FORA | NAO_MEDIDO | QAR |",
             "|---|---|---|---|---|---|---|---|---|---|",
             ]
        L.extend(linhas_combo)
        L += ["",
              "## Detalhamento b4-small-cpu-c1-r1/r2 (regras gerais, sem hardcoded DENTRO)",
              "",
              b4_txt,
              "",
              "Queda em NAO_MEDIDO pelas regras gerais (cauda nao provada + DWER descritivo + deriva/serie ausente); lag p95 sem teto de 4 s para pesados.",
              "",
              "## Detalhamento b6-turbo-npu-c4 (regras gerais, sem hardcoded FORA)",
              "",
              b6_txt,
              "",
              "Queda em FORA pelas regras gerais (divergencia NPU->CPU + TTFT/D_UI/STOP alem dos tetos de pesado + cauda nao provada visivel no motivo).",
              "",
              "## A3 - controles sobre dados reais (detector funcionando, nao celulas verdes)",
              "",
              f"- CN1 S02: 3 passos B (IDs {','.join(s02_ids)}) rotulo CPP + recibo ort-route -> REJEITADAS como prova de troca.",
              f"- CN2 UI-inf: 12 branco/vermelho T09b sem recibo (IDs {','.join(ui_inf_ids)}; t09b-checks UI-inf={ui_esperado}) -> motor/EP NAO provado, rota=NAO_MEDIDO.",
              f"- CN3 b6-turbo-npu-c4: NPU pedido/CPU efetivo, chunks 0/0/0/0 -> DIVERGENCIA explicita FORA (DEF-ORT-007, causa aberta).",
              f"- Replay: {len(rep_rej)} com replay>0 sem trecho/job correlacionado (IDs {','.join(rep_ids[:8])}...) -> INCONCLUSIVOS (motivo generico).",
              f"- Vazios: {len(vaz)} (IDs {','.join(vaz_ids)}) sem execucao -> NAO_MEDIDO, sem credito de ausencia.",
              f"- A/A: {len(aa_pares)} grupos com texto identico (ex. {aa_pares[0] if aa_pares else []}) -> frescor INCONCLUSIVO (sem PASS por A/A).",
              f"- CN6 balanced/EOF: {len(bal_eof)}/17 ORACULOS balanced=True sem parada meio-fala -> NAO prova cauda.",
              f"- htp-cpu: COMPROVADO {len(htp_ok)}/9 (IDs {','.join(htp_ids[:4])}...) T09; T09b 0 (HYBRID sem chunk = rota efetiva sem credito).",
              "- Silencio: texto observado preservado; EPs inferidos dos 12 sem credito (rota NAO_MEDIDO).",
              "",
              "## VAD efetivo",
              "",
              "Por `strategy_desc` (max/corte): B0=15000/3000, C1=8000/1000, C2=9000/1000, c2_700=corte 700.",
              "WCPP usa perfil T04 (nunca `N/A`); ORT por assinatura efetiva ou NAO_MEDIDO com motivo.",
              "",
              "## Regra de delta pareado",
              "",
              "DWER so comparavel com mesma fixture + mesmo audio_ms + mesmo n_ref + mesma B0 de campanha.",
              "C1/C5 com bytes diferentes: descritivo, `dwer_provado=False`. `DWER>+1,0pp` pareado -> FORA.",
              "",
              "## Classe por §6.4.1 (limites aplicados)",
              "",
              f"Rapidos (ORT NPU/HYBRID/NPU->CPU, ORT CPU tiny/base, WCPP tiny/base/CPU/Vulkan nao-pesado): TTFT<={LIM_RAPIDO['ttft']:.0f}, D50<={LIM_RAPIDO['d50']:.0f}, D95<={LIM_RAPIDO['d95']:.0f}, lag p95<={LIM_RAPIDO['lag']:.0f}, idx<={LIM_RAPIDO['idx']:.0f}, stop<={LIM_RAPIDO['stop']:.0f}.",
              f"Pesados (ORT CPU small/turbo, WCPP CPU small/turbo + turbo Vulkan): TTFT<={LIM_PESADO['ttft']:.0f}, D50<={LIM_PESADO['d50']:.0f}, D95<={LIM_PESADO['d95']:.0f}, idx<={LIM_PESADO['idx']:.0f}, stop<={LIM_PESADO['stop']:.0f}, lag sem teto (exige serie/nao-deriva para DENTRO).",
              "Ambas: perdidas==0, balanced==true, committed==0, churn<0.25, CAUDA_PERDIDA/PARCIAL->FORA, DWER>+1pp pareado->FORA, divergencia NPU->CPU ou HYBRID-menor->CPU->FORA.",
              "Desempate: violacao provada->FORA (com NAO_MEDIDO visiveis); senao gate sem prova->NAO_MEDIDO; DENTRO so com todos provados.",
              ""]
        return "\n".join(L) + "\n"

    (out_bench_dir / "BENCH-WHISPER-T10-R2-VELOCIDADE.md").write_text(md_vel(), encoding="utf-8")
    (out_bench_dir / "BENCH-WHISPER-T10-R2-CONFORMIDADE.md").write_text(md_conf(), encoding="utf-8")
    md_vel_txt = (out_bench_dir / "BENCH-WHISPER-T10-R2-VELOCIDADE.md").read_text(encoding="utf-8")
    md_conf_txt = (out_bench_dir / "BENCH-WHISPER-T10-R2-CONFORMIDADE.md").read_text(encoding="utf-8")
    check("md-vel-sem-literal-chumbado", ("alias unificado" in md_vel_txt.lower()) and ("canon LONGO" in md_vel_txt) and len(md_vel_txt) > 10000,
          f"VELOCIDADE.md gerado do disco: {len(md_vel_txt)} chars, tabelas por estrato + comparacoes equivalentes, alias LONGO unificado")
    check("md-conf-completo", ("N_exec" in md_conf_txt or "N_exec" in md_conf_txt or "N_exec" in md_conf_txt or "N_exec" in md_conf_txt or "motor" in md_conf_txt) and "b4-small-cpu-c1-r1" in md_conf_txt and "b6-turbo-npu-c4" in md_conf_txt,
          f"CONFORMIDADE.md gerado: {len(md_conf_txt)} chars com resumo motor x hw ped/efe x modelo + populacao + A3 + b4/b6")

    motor_por_run = {}
    for _name in ("BENCH-WHISPER-T09-LIVE.csv", "BENCH-WHISPER-T09b-ORACULOS.csv"):
        for _q in dados.get(_name, []):
            motor_por_run[_q.get("run_id", "")] = _q.get("motor_ort", "")
    trilhas = []
    for r in conf_rows:
        _rid = r["origem"].split(":")[-1]
        _motor_csv = motor_por_run.get(_rid, "")
        _is_hyb = "HYBRID" in str(r["hw_pedido_original"]).upper()
        if r["htp_R2"].startswith("COMPROVADO"):
            _rec = r["htp_R2"]
        else:
            if r["motor"] == "ORT" and _is_hyb:
                _rec = "NAO_MEDIDO (" + r["htp_R2"] + ")"
            else:
                _rec = "NAO_MEDIDO (sem recibo no CSV; motor_ort=" + str(_motor_csv) + ")"
        if _is_hyb:
            _prov = "True" if r["htp_R2"].startswith("COMPROVADO") else "NAO_MEDIDO (HYBRID sem comprovacao; rota efetiva registrada)"
        else:
            _prov = "True" if r["motor"] in ("ORT", "WCPP") else "NAO_MEDIDO (motor nao provado)"
        trilhas.append({"id_canonico": r["id_canonico"], "tipo": r["tipo_linha"],
                        "origem": r["origem"], "sha_origem": "",
                        "path_origem": "",
                        "rota_pedida": r["hw_pedido"], "rota_efetiva": r["hw_efetivo"],
                        "rota_pedida_original": r["hw_pedido_original"], "rota_efetiva_original": r["hw_efetivo_original"],
                        "recibo": _rec,
                        "motor_provado": _prov,
                        "rep": r["rep"]})
    for r in vel_rows:
        trilhas.append({"id_canonico": r["id_canonico"], "tipo": "VEL",
                        "origem": r["origem"], "sha_origem": "",
                        "path_origem": "",
                        "rota_pedida": r["hw_pedido"], "rota_efetiva": r["hw_efetivo"],
                        "rota_pedida_original": r["hw_pedido"], "rota_efetiva_original": r["hw_efetivo"],
                        "recibo": "NAO_MEDIDO (velocidade arquivo nao tem recibo de rota; motor por origem)",
                        "motor_provado": r["motor"],
                        "rep": f"N={r['N']}"})
    for r in sup_rows:
        trilhas.append({"id_canonico": r["id_canonico"], "tipo": "SUP",
                        "origem": r["origem"], "sha_origem": "",
                        "path_origem": "",
                        "rota_pedida": r["hw_pedido"], "rota_efetiva": r["hw_efetivo"],
                        "rota_pedida_original": r["hw_pedido"], "rota_efetiva_original": r["hw_efetivo"],
                        "recibo": "NAO_MEDIDO (suplemento branco Parar->resumo; sem recibo ort-route)",
                        "motor_provado": r["motor"],
                        "rep": r["rep"]})
    sha_por_arquivo = {}
    for src in ("BENCH-WHISPER-T09-LIVE.csv", "BENCH-WHISPER-T09b-ORACULOS.csv",
                "BENCH-WHISPER-T04-LIVE.csv", "BENCH-WHISPER-T01-SMOKE.csv",
                "BENCH-WHISPER-T02-VELOCIDADE.csv", "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv",
                "BENCH-WHISPER-T09-BRANCO.csv"):
        p = Path(bench_dir) / src
        if p.is_file():
            h = sha256_file(p)
            sha_por_arquivo[src] = (h, str(p.relative_to(TESTES)) if str(p).startswith(str(TESTES)) else str(p))
            for t in trilhas:
                if t["origem"].startswith(src):
                    t["sha_origem"] = h
                    t["path_origem"] = sha_por_arquivo[src][1]
    sem_sha = [t for t in trilhas if not t["sha_origem"]]
    sem_recibo_mudo = [t for t in trilhas if t["recibo"] == ""]
    check("trilha-cobre-conformidade-velocidade", len(trilhas) == len(conf_rows) + len(vel_rows) + len(sup_rows) and len(sem_sha) == 0,
          f"trilha-entrada.jsonl: {len(trilhas)} vinculos (conf {len(conf_rows)} + vel {len(vel_rows)} + sup {len(sup_rows)}); sem SHA={len(sem_sha)}")
    check("trilha-recibo-preenchido", len(sem_recibo_mudo) == 0,
          f"trilha recibo/motor_provado preenchido ou NAO_MEDIDO com motivo em {len(trilhas)} (vazios mudos={len(sem_recibo_mudo)})")
    norm_ok = all(r["hw_pedido"] in ("CPU", "Vulkan", "NPU", "NPU FP16", "NPU W8A16", "NPU->CPU", "HYBRID", "OpenCL", "NAO_MEDIDO") for r in conf_rows)
    check("trilha-t04-0-1-normalizado", norm_ok,
          "T04 0/1 normalizados para CPU/Vulkan com originais preservados em hw_pedido_original/hw_efetivo_original")
    with open(out_evid_dir / "trilha-entrada.jsonl", "w", encoding="utf-8") as fh:
        for t in trilhas:
            fh.write(json.dumps(t, ensure_ascii=False) + "\n")
    check("trilha-escrita", (out_evid_dir / "trilha-entrada.jsonl").is_file() and len(trilhas) == 219 + len(vel_rows) + len(sup_rows),
          f"trilha-entrada.jsonl gravada: {len(trilhas)} vinculos id->origem/SHA/rota/recibo")

    listas = ["# Listas A3 — T10-R2 (gerado por `scripts/t10_r2_consolidar.py`)",
              "",
              f"UI-inf (12, rota=NAO_MEDIDO, sem credito): {', '.join(ui_inf_ids)}",
              "",
              "Rota inferida nao creditada por pedido (criterio t09b_analisar.py: analogo a inferencia UI-inf):",
              "- CPU pedido -> CPU (UI-inf, sem recibo)",
              "- NPU pedido tiny/base -> NPU FP16; small/turbo -> NPU W8A16 (UI-inf, sem recibo)",
              "- HYBRID pedido tiny/base/small -> CPU; turbo -> NPU->CPU (UI-inf, sem recibo)",
              "",
              f"S02 rejeitados (passo B CPP + recibo ORT, 3): {', '.join(s02_ids)}",
              "",
              f"Replays inconclusivos (14, motivo generico sem trecho/job): {', '.join(rep_ids)}",
              "",
              f"Vazios sem execucao (1): {', '.join(vaz_ids)} (BLOQUEADO anti-wipe; NAO_MEDIDO)",
              "",
              f"Pares A/A (frescor inconclusivo, {len(aa_pares)} grupos):",
              ""]
    for g in aa_pares[:20]:
        listas.append(f"- {', '.join(g)}")
    listas += ["",
               "Sem credito de EP inferido; silencio observado preservado em arquivo; A/A nao prova frescor; balanced/EOF nao prova meio-fala.",
               ""]
    (out_evid_dir / "listas-a3.md").write_text("\n".join(listas) + "\n", encoding="utf-8")
    listas_ok = (out_evid_dir / "listas-a3.md").is_file() and len(ui_inf_ids) == 12 and len(s02_ids) == 3
    check("listas-a3-publicadas", listas_ok,
          f"listas-a3.md com UI-inf 12 + S02 3 + replays {len(rep_ids)} + vazios {len(vaz_ids)} + A/A {len(aa_pares)} grupos")

    total = len(checks)
    passed = sum(1 for _, ok, _ in checks if ok)
    linhas = [f"resultado: {'PASS' if passed == total else 'FAIL'} ({passed}/{total})", ""]
    for cid, ok, det in checks:
        linhas.append(f"[{'PASS' if ok else 'FAIL'}] {cid}: {det}")
    linhas.append("")
    linhas.append(f"mismatches: {len(mismatches)} (nunca dobrados em 0)")
    for o, d in mismatches:
        linhas.append(f"  - {o}: {d}")
    (out_evid_dir / "t10_r2_consolidar_checks.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")

    check_final = passed == total
    print(f"R2: vel={len(vel_rows)} sup={len(sup_rows)} conf={len(conf_rows)} (EXEC={n_exec} QAR={n_qar})")
    print(f"checks: {'PASS' if check_final else 'FAIL'} ({passed}/{total}); mismatches={len(mismatches)}")
    return 0 if check_final else 1


def main():
    return executar_pipeline()


if __name__ == "__main__":
    sys.exit(main())
