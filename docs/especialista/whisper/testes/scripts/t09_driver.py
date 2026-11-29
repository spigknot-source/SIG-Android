#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T09 — DRIVER DE HOST (branco/vermelho/B0/paridade no Onnx RT).

Cobre A.2 + Blocos 1-5 (P0) e 6-10 (P1/P2) no PJA110 via ADB, com retomada por
ledger. Estilo t08_driver.py: stdlib puro, subprocess com lista de args.

Serie / pacotes / classes (fixos):
  SERIAL   = 100.114.88.45:5555
  PKG_TEST = br.gov.sp.pcsp.whisperlab.test
  RUNNER   = androidx.test.runner.AndroidJUnitRunner
  CLASSE_LIVE = br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09
  CLASSE_FLUX = br.gov.sp.pcsp.launcher.T09OrtFluxosTest#celulaT09
  PKG_LAB  = br.gov.sp.pcsp.whisperlab (unico que o driver pode derrubar)

Por celula:
  (a) gate termico (bateria>=50 ou carregando; skin HAL<38; thermal_status<3),
      com espera+retry; (b) active antes (run-as); (c) `adb logcat -c`;
  (d) `am instrument -w -e class ...` (extras vazios OMITIDOS — `am` quebra);
  (e) apos: active depois, pull do JSON + amostras + JSONL do Drive via
      `exec-out run-as ... cat` (validado contra prefixos cat:/ls:/run-as:);
      `logcat -d` filtrado salvo; (f) append no ledger t09-ledger.jsonl.
Em TIMEOUT: preserva parcial, `force-stop` SO no lab, marca censurado e segue.

Specs: scripts/spec-t09-*.json. Uso:
  python t09_driver.py [--resume] [--dry-run] [--only SUB] [--bloco N,...]
      [--ledger PATH] [--stop-apos N] (para apos N celulas, p/ orcamento)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SERIAL_PADRAO = "100.114.88.45:5555"
PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
CLASSE_LIVE = "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09"
CLASSE_FLUX = "br.gov.sp.pcsp.launcher.T09OrtFluxosTest#celulaT09"

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
EVID_T09 = CAMPANHA / "evidencias" / "T09"
SCRIPTS = CAMPANHA / "scripts"
LEDGER_PADRAO = EVID_T09 / "t09-ledger.jsonl"

PROIBIDOS = ("uninstall", "pm clear", "connectedAndroidTest",
             "connectedDebugAndroidTest", "force-stop " + PKG_PROD)

# teto por cena (s) — prompt §F: 45 min por tentativa no ao vivo
TETO = {"PERFIL": 12 * 60, "BRANCO": 18 * 60, "LIVE_C1": 25 * 60,
        "LIVE_C5": 50 * 60, "LIVE_OUTRO": 30 * 60, "TELA": 20 * 60,
        "TEXTO": 25 * 60, "SILENCIO": 15 * 60, "SONDA": 10 * 60}


def agora_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def checar_seguranca(cmd_str: str) -> None:
    for p in PROIBIDOS:
        if p in cmd_str:
            raise RuntimeError("comando proibido na T09: %r" % p)
    if PKG_PROD in cmd_str and "force-stop" in cmd_str:
        raise RuntimeError("nunca derrubar o launcher")


BAD_PREFIX = re.compile(r"^(cat:|ls:|run-as:|No such file)", re.MULTILINE)


def valida_exec_out(texto: str, o_que: str) -> str:
    if BAD_PREFIX.search(texto.strip()):
        primeira = texto.strip().splitlines()[0] if texto.strip() else "(vazio)"
        raise RuntimeError("leitura %s invalida: %s" % (o_que, primeira))
    return texto


def run_adb(serial: str, *args: str, timeout_s: int = 120) -> subprocess.CompletedProcess:
    checar_seguranca(" ".join(args))
    return subprocess.run(["adb", "-s", serial, *args],
                          capture_output=True, timeout=timeout_s)


def exec_out(serial: str, *cmd: str, timeout_s: int = 120) -> str:
    pr = run_adb(serial, "exec-out", *cmd, timeout_s=timeout_s)
    return valida_exec_out((pr.stdout or b"").decode("utf-8", "replace"), " ".join(cmd))


def shell(serial: str, cmd: str, timeout_s: int = 120) -> subprocess.CompletedProcess:
    return run_adb(serial, "shell", cmd, timeout_s=timeout_s)


def cat_lab(serial: str, rel: str, timeout_s: int = 180) -> str:
    """Le arquivo do sandbox do lab com validacao (vacina exec-out)."""
    return exec_out(serial, "run-as", PKG_LAB, "cat", rel, timeout_s=timeout_s)


def gate_termico(serial: str, tentativas: int = 10, espera_s: int = 60) -> dict:
    """Bateria + skin HAL + thermal_status. Retorna dict ou lanca."""
    for t in range(tentativas):
        bat = shell(serial, "dumpsys battery", timeout_s=60).stdout.decode("utf-8", "replace")
        nivel = int((re.search(r"level:\s*(\d+)", bat) or [0, 0])[1])
        ac = "AC powered: true" in bat
        temp_c = int((re.search(r"temperature:\s*(\d+)", bat) or [0, 0])[1]) / 10.0
        th = shell(serial, "dumpsys thermalservice", timeout_s=60).stdout.decode("utf-8", "replace")
        st = re.search(r"Thermal Status:\s*(\d+)", th)
        status = int(st.group(1)) if st else -1
        # Pele HAL: SOMENTE a secao apos "Current temperatures from HAL"
        # (mType=3/mName=skin). A secao "Cached" (obsoleta, ~41,5 C) e ignorada.
        hal = th.split("Current temperatures from HAL")[-1]
        m = re.search(r"Temperature\{mValue=([0-9.]+), mType=3, mName=skin", hal)
        skin = float(m.group(1)) if m else -1.0
        info = {"bateria": nivel, "carregando": ac, "temp_bat_c": temp_c,
                "skin_hal_c": skin, "thermal_status": status}
        if (nivel >= 50 or ac) and (skin < 0 or skin < 38.0) and status < 3:
            return info
        time.sleep(espera_s)
    raise RuntimeError("gate termico nao abriu apos %d tentativas: %r" % (tentativas, info))


def ledger_append(ledger: Path, linha: dict) -> None:
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def concluidos(ledger: Path) -> set:
    done = set()
    if ledger.is_file():
        for l in ledger.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("resultado") == "OK" and int(r.get("n_linhas", 0) or 0) > 0:
                done.add(r.get("run_id"))
    return done


def teto_para(cena: str, pcm: str) -> int:
    if cena in ("TELA", "TEXTO", "SILENCIO", "SONDA", "BRANCO", "PERFIL"):
        return TETO[cena]
    if "C5" in pcm or "LONGO" in pcm:
        return TETO["LIVE_C5"]
    if "c1" in pcm or "C1" in pcm or "C2" in pcm or "C3" in pcm or "C4" in pcm:
        return TETO["LIVE_C1"]
    return TETO["LIVE_OUTRO"]


def run_celula(serial: str, ledger: Path, classe: str, extras: dict,
               run_id: str, outdir_rel: str, pcm: str, dry: bool = False) -> dict:
    """Uma celula: gate + instrument + coleta. Retorna linha do ledger."""
    outdir = EVID_T09 / outdir_rel
    outdir.mkdir(parents=True, exist_ok=True)
    teto = teto_para(extras.get("cena", "LIVE"), pcm)
    cmd = ["shell", "am", "instrument", "-w", "-e", "class", classe]
    for k, v in extras.items():
        if v is None or (isinstance(v, str) and not v.strip()):
            continue
        cmd += ["-e", k, str(v)]
    cmd += [PKG_TEST + "/" + RUNNER]
    gate = gate_termico(serial)
    active_antes = ""
    try:
        active_antes = cat_lab(serial, "files/ort-model/active", timeout_s=30).strip()
    except Exception as e:
        active_antes = "NAO_MEDIDO (%s)" % str(e)[:80]
    run_adb(serial, "logcat", "-c", timeout_s=30)
    ts = agora_iso()
    if dry:
        print("DRY", run_id, " ".join(cmd))
        return {"run_id": run_id, "resultado": "DRY", "rc": -1, "ts": ts}
    try:
        pr = run_adb(serial, *cmd, timeout_s=teto)
        rc = pr.returncode
        saidas = (pr.stdout or b"").decode("utf-8", "replace")[-4000:]
        timeout = False
    except subprocess.TimeoutExpired as e:
        rc = 124
        saidas = "TIMEOUT host apos %ds (parcial preservada)" % teto
        timeout = True
    # coleta imediata: JSON/JSONL do device PRIMEIRO (o logcat pode estourar o
    # timeout de dump com buffer de 32 MiB e antes deixava a celula sem JSON —
    # vacina 2026-11-27, custou 2 celulas do Bloco 9).
    n_linhas = 0
    pids: list = []
    base = extras.get("t09_outdir", "art-lab/t09")
    tagbase = run_id + "__" + (extras.get("t09_cena") or "?").upper() + "__r1"
    arqs = [
        ("files/%s/%s.json" % (base, tagbase), "%s.json" % run_id),
        ("files/art-lab/%s.jsonl" % tagbase, "%s.jsonl" % run_id),
        ("files/%s/%s__amostras.jsonl" % (base, tagbase), "%s__amostras.jsonl" % run_id),
    ]
    for remoto, local in arqs:
        try:
            txt = cat_lab(serial, remoto, timeout_s=300)
            (outdir / local).write_text(txt, encoding="utf-8")
            # n_linhas = SOMENTE o JSONL do Drive (eventos); o __amostras.jsonl
            # e vazio por desenho nas cenas sem amostragem (PERFIL/BRANCO) e
            # jamais pode zerar a contagem (T09R1: overwrite zerava tudo).
            if local == "%s.jsonl" % run_id:
                n_linhas = sum(1 for l in txt.splitlines() if l.strip())
        except Exception as e:
            (outdir / (local + ".FALTA")).write_text("pull falhou: %s" % str(e)[:200], encoding="utf-8")
    try:
        lg = run_adb(serial, "logcat", "-d", "-v", "threadtime", "-t", "60000", timeout_s=300)
        (outdir / ("logcat-%s.txt" % run_id)).write_bytes(lg.stdout or b"")
    except Exception as e:
        (outdir / ("logcat-%s.txt" % run_id)).write_text("FALHA logcat: %s" % e, encoding="utf-8")
    try:
        active_depois = cat_lab(serial, "files/ort-model/active", timeout_s=30).strip()
    except Exception:
        active_depois = "NAO_MEDIDO"
    if timeout:
        try:
            shell(serial, "am force-stop %s" % PKG_LAB, timeout_s=60)
        except Exception:
            pass
    linha = {"run_id": run_id, "celula": "%s/%s" % (extras.get("t09_cena"), extras.get("t09_pcm")),
             "classe": classe, "rc": rc,
             "resultado": "TIMEOUT-CENSURADO" if timeout else ("OK" if rc == 0 else "RC%d" % rc),
             "n_linhas": n_linhas, "pids": pids, "ts": ts,
             "active_antes": active_antes, "active_depois": active_depois,
             "gate": gate, "saida_tail": saidas[-500:]}
    ledger_append(ledger, linha)
    print("%s %s rc=%s n=%d" % (linha["resultado"], run_id, rc, n_linhas), flush=True)
    return linha


def montar_celulas() -> list:
    """Le as specs e devolve [(bloco_dir, classe, extras, run_id, outdir_rel, pcm)]."""
    cells = []
    b2 = json.loads((SCRIPTS / "spec-t09-b2-branco.json").read_text(encoding="utf-8"))
    for c in b2["combos"]:
        for fx in b2["fixtures"]:
            reps = c.get("reps", b2["reps_default"])
            for r in range(1, reps + 1):
                rid = "b2-%s-%s-%s-r%d" % (c["model"], c["hw"].lower(),
                                           fx.replace(".pcm", "").lower().replace("f-", ""), r)
                cells.append((b2["outdir"],
                              "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09",
                              {"t09_run_id": rid, "t09_cena": "BRANCO",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_pcm": fx, "t09_outdir": "art-lab/" + b2["outdir"],
                               "t09_reps": 1},
                              rid, b2["outdir"], fx))
    b3 = json.loads((SCRIPTS / "spec-t09-b3-b0.json").read_text(encoding="utf-8"))
    for c in b3["combos"]:
        reps = b3["reps_pesado"] if c.get("pesado") else b3["reps_rapido"]
        for fx in b3["fixtures"]:
            for r in range(1, reps + 1):
                rid = "b3-b0-%s-%s-%s-r%d" % (c["model"], c["hw"].lower(),
                                              fx.replace(".pcm", "").lower().replace("c1_75s", "c1").replace("f-live-", ""), r)
                cells.append((b3["outdir"],
                              "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09",
                              {"t09_run_id": rid, "t09_cena": "LIVE",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_pcm": fx, "t09_strategy": b3["strategy"],
                               "t09_stop": "parar", "t09_outdir": "art-lab/" + b3["outdir"],
                               "t09_reps": 1},
                              rid, b3["outdir"], fx))
    b4 = json.loads((SCRIPTS / "spec-t09-b4-vermelho.json").read_text(encoding="utf-8"))
    for c in b4["combos"]:
        for fx, rp in b4["fixtures_reps"].items():
            reps = rp["pesado"] if c.get("pesado") else rp["rapido"]
            for r in range(1, reps + 1):
                rid = "b4-%s-%s-%s-r%d" % (c["model"], c["hw"].lower(),
                                           fx.replace(".pcm", "").lower().replace("c1_75s", "c1").replace("f-live-", ""), r)
                cells.append((b4["outdir"],
                              "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09",
                              {"t09_run_id": rid, "t09_cena": "LIVE",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_pcm": fx, "t09_strategy": b4["strategy"],
                               "t09_stop": "parar", "t09_outdir": "art-lab/" + b4["outdir"],
                               "t09_reps": 1},
                              rid, b4["outdir"], fx))
    return cells


LIVE = "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09"
FLUX = "br.gov.sp.pcsp.launcher.T09OrtFluxosTest#celulaT09"


def montar_fluxos() -> list:
    """Blocos 1/5/6/7/8/9/10 (P0-Bloco1/5 + P1 + P2)."""
    cells = []
    # Bloco 1 — TELA (modelos x mics x 3 + HYBRID herdado + idiomas)
    b1 = json.loads((SCRIPTS / "spec-t09-a2-b1-b5.json").read_text(encoding="utf-8"))["bloco1_tela"]
    for mo in b1["modelos"]:
        for mic in b1["mics"]:
            for r in range(1, b1["reps"] + 1):
                rid = "b1-%s-%s-r%d" % (mo, mic, r)
                cells.append((b1["outdir"], FLUX,
                              {"t09_run_id": rid, "t09_cena": "TELA",
                               "t09_model": mo, "t09_hw": "CPU", "t09_rota": mic,
                               "t09_idioma": "pt", "t09_outdir": "art-lab/" + b1["outdir"],
                               "t09_reps": 1},
                              rid, b1["outdir"], "n/a-tela"))
    for lg in b1["idiomas"]:
        rid = "b1-idioma-%s" % lg
        cells.append((b1["outdir"], FLUX,
                      {"t09_run_id": rid, "t09_cena": "TELA",
                       "t09_model": "tiny", "t09_hw": "CPU", "t09_rota": "branco",
                       "t09_idioma": lg, "t09_outdir": "art-lab/" + b1["outdir"],
                       "t09_reps": 1},
                      rid, b1["outdir"], "n/a-idioma"))
    # Bloco 8 — TEXTO S01..S10 (S07 pula: BLOQUEADO no runner; kill-9 via host dedicado)
    p1 = json.loads((SCRIPTS / "spec-t09-p1.json").read_text(encoding="utf-8"))
    b8 = p1["bloco8_texto"]
    s07 = {"S02": ("base", "CPU"), "S05": ("base", "NPU"), "S06": ("tiny", "CPU"),
           "S08": ("base", "NPU"), "S09": ("base", "NPU"), "S10": ("small", "CPU")}
    for s in b8["cenarios"]:
        if s == "S07":
            continue
        mo, hw = s07.get(s, ("tiny", "NPU"))
        for r in range(1, b8["reps"] + 1):
            rid = "b8-%s-%s-%s-r%d" % (s.lower(), mo, hw.lower(), r)
            cells.append((b8["outdir"], FLUX,
                          {"t09_run_id": rid, "t09_cena": "TEXTO",
                           "t09_model": mo, "t09_hw": hw, "t09_texto": s,
                           "t09_outdir": "art-lab/" + b8["outdir"], "t09_reps": 1},
                          rid, b8["outdir"], "n/a-texto"))
    # Bloco 9 — SILENCIO
    b9 = p1["bloco9_silencio"]
    for c in b9["combos"]:
        for ro in b9["rotas"]:
            for r in range(1, b9["reps"] + 1):
                rid = "b9-%s-%s-%s-r%d" % (c["model"], c["hw"].lower(), ro, r)
                cells.append((b9["outdir"], FLUX,
                              {"t09_run_id": rid, "t09_cena": "SILENCIO",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_rota": ro, "t09_pcm": "F-SILENCIO.pcm",
                               "t09_outdir": "art-lab/" + b9["outdir"], "t09_reps": 1},
                              rid, b9["outdir"], "F-SILENCIO.pcm"))
    # Bloco 6 — cauda parar (C4 20s / C5 110s) + cancelar (C4 15s) + disjuntor +
    # scroll + visual + longa
    b6c = p1["bloco6_cauda"]
    for c in b6c["combos"]:
        for fx, stopms in (("F-LIVE-C4.pcm", 20000), ("F-LIVE-C5.pcm", 110000)):
            reps = b6c["reps_rapido"] if not c.get("pesado") else 2
            for r in range(1, reps + 1):
                rid = "b6-cauda-%s-%s-%s-r%d" % (c["model"], c["hw"].lower(),
                                                 fx.replace(".pcm", "").lower().replace("f-live-", ""), r)
                cells.append((b6c["outdir"], LIVE,
                              {"t09_run_id": rid, "t09_cena": "LIVE",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_pcm": fx, "t09_stop": "parar",
                               "t09_stopMs": stopms,
                               "t09_caudaFim": "ZULU-OITO" if "C5" in fx else "",
                               "t09_outdir": "art-lab/" + b6c["outdir"], "t09_reps": 1},
                              rid, b6c["outdir"], fx))
    for c in b6c["combos"]:
        rid = "b6-cancel-%s-%s-c4" % (c["model"], c["hw"].lower())
        cells.append((b6c["outdir"], LIVE,
                      {"t09_run_id": rid, "t09_cena": "LIVE",
                       "t09_model": c["model"], "t09_hw": c["hw"],
                       "t09_pcm": "F-LIVE-C4.pcm", "t09_stop": "cancelar",
                       "t09_stopMs": 15000, "t09_outdir": "art-lab/" + b6c["outdir"],
                       "t09_reps": 1},
                      rid, b6c["outdir"], "F-LIVE-C4.pcm"))
    b6d = p1["bloco6_disjuntor"]
    for c in b6d["combos"]:
        rid = "b6-disj-%s-%s-c5" % (c["model"], c["hw"].lower())
        cells.append((b6d["outdir"], LIVE,
                      {"t09_run_id": rid, "t09_cena": "LIVE",
                       "t09_model": c["model"], "t09_hw": c["hw"],
                       "t09_pcm": "F-LIVE-C5.pcm", "t09_strategy": "c2",
                       "t09_stop": "parar", "t09_outdir": "art-lab/" + b6d["outdir"],
                       "t09_reps": 1},
                      rid, b6d["outdir"], "F-LIVE-C5.pcm"))
    for key in ("bloco6_scroll", "bloco6_visual"):
        b6x = p1[key]
        for c in b6x["combos"]:
            rid = "b6-%s-%s-%s" % (key.split("_")[1], c["model"], c["hw"].lower())
            cells.append((b6x["outdir"], LIVE,
                          {"t09_run_id": rid, "t09_cena": "LIVE",
                           "t09_model": c["model"], "t09_hw": c["hw"],
                           "t09_pcm": "F-LIVE-C5.pcm",
                           "t09_strategy": "c2" if key == "bloco6_visual" else "",
                           "t09_stop": "parar",
                           "t09_caudaFim": "ZULU-OITO",
                           "t09_outdir": "art-lab/" + b6x["outdir"], "t09_reps": 1},
                          rid, b6x["outdir"], "F-LIVE-C5.pcm"))
    b6l = p1["bloco6_visual_longo"]
    for c in b6l["combos"]:
        rid = "b6-longa-%s-%s" % (c["model"], c["hw"].lower())
        cells.append((b6l["outdir"], LIVE,
                      {"t09_run_id": rid, "t09_cena": "LIVE",
                       "t09_model": c["model"], "t09_hw": c["hw"],
                       "t09_pcm": "F-LIVE-C5.pcm", "t09_stop": "parar",
                       "t09_outdir": "art-lab/" + b6l["outdir"], "t09_reps": 1},
                      rid, b6l["outdir"], "F-LIVE-C5.pcm"))
    # Bloco 7 — perfis
    b7 = p1["bloco7_perfis"]
    for c in b7["combos"]:
        for st in b7["strategies"]:
            for fx in b7["fixtures"]:
                rid = "b7-%s-%s-%s-%s" % (st, c["model"], c["hw"].lower(),
                                          fx.replace(".pcm", "").lower().replace("c1_75s", "c1").replace("f-live-", ""))
                cells.append((b7["outdir"], LIVE,
                              {"t09_run_id": rid, "t09_cena": "LIVE",
                               "t09_model": c["model"], "t09_hw": c["hw"],
                               "t09_pcm": fx, "t09_strategy": st,
                               "t09_stop": "parar", "t09_outdir": "art-lab/" + b7["outdir"],
                               "t09_reps": 1},
                              rid, b7["outdir"], fx))
    # Bloco 10 — SONDA (1 celula, somente leitura)
    cells.append(("10-sonda-producao", FLUX,
                  {"t09_run_id": "b10-sonda", "t09_cena": "SONDA",
                   "t09_model": "tiny", "t09_hw": "CPU",
                   "t09_outdir": "art-lab/10-sonda-producao", "t09_reps": 1},
                  "b10-sonda", "10-sonda-producao", "n/a-sonda"))
    return cells


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--bloco", default="")
    ap.add_argument("--stop-apos", type=int, default=0)
    ap.add_argument("--ledger", default=str(LEDGER_PADRAO))
    a = ap.parse_args()
    ledger = Path(a.ledger)
    # A.2 primeiro: 1 sessao PERFIL sem override
    fila = [("00-prevoo", "br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09",
             {"t09_run_id": "a2-perfil-padrao", "t09_cena": "PERFIL",
              "t09_model": "tiny", "t09_hw": "CPU", "t09_pcm": "F-PAR-A.pcm",
              "t09_outdir": "art-lab/00-prevoo-a2", "t09_reps": 1},
             "a2-perfil-padrao", "00-prevoo", "F-PAR-A.pcm")]
    fila += montar_celulas()
    fila += montar_fluxos()
    if a.bloco:
        bls = set(a.bloco.split(","))
        fila = [c for c in fila if c[4].split("-")[0] in bls or
                (c[4] in ("00-prevoo", "01-tela-def-ort", "05-paridade",
                          "06-oraculos", "07-perfis", "08-texto",
                          "09-silencio", "10-sonda-producao") and c[4] in bls)]
    if a.only:
        fila = [c for c in fila if a.only in c[3]]
    done = concluidos(ledger) if a.resume else set()
    n = 0
    for outdir_rel, classe, extras, run_id, bloco, pcm in fila:
        if run_id in done:
            print("pula (resume) %s" % run_id, flush=True)
            continue
        run_celula(a.serial, ledger, classe, extras, run_id, bloco, pcm, dry=a.dry_run)
        n += 1
        if a.stop_apos and n >= a.stop_apos:
            print("stop-apos %d atingido" % n, flush=True)
            break
    print("celulas executadas: %d" % n, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
