#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T08 — DRIVER DE HOST do benchmark ORT (CPU x NPU x HYBRID, CURTO x LONGO, frio x quente).

Cobre a Rodada T08 (benchmark ORT, arquivo pronto) no PJA110 via ADB.
Estilo: stdlib puro, comandos adb via subprocess com lista de args
(compativel com pwsh — sem shell=True, sem pipes de shell).

Serie / pacote / classe (fixos da rodada):
  SERIAL   = 100.114.88.45:5555
  PKG_TEST = br.gov.sp.pcsp.whisperlab.test
  RUNNER   = androidx.test.runner.AndroidJUnitRunner
  CLASSE   = br.gov.sp.pcsp.launcher.T08OrtBenchmarkTest
  PKG_LAB  = br.gov.sp.pcsp.whisperlab (unico pacote que o driver pode derrubar)

O que o driver faz por celula — run_celula(modelo, hw, fixture, fase, reps,
threads, run_id, outdir):
  (a) `adb logcat -c` antes;
  (b) `am instrument -w -e class <CLASSE>#celula -e t08_run_id ... [...]`
      com timeout de host (CURTO: 15 min; LONGO: 55 min);
  (c) IMEDIATAMENTE apos cada instrumentacao: `adb logcat -d -s T08-CEL`,
      salva `logcat-<run_id>.txt` + filtra as linhas JSON `{...}` para
      `<run_id>.jsonl` no outdir;
  (d) append no ledger `evidencias/T08/t08-ledger.jsonl`
      (run_id, celula, fase, rc, n_linhas, pid(s), timestamp).
  Em TIMEOUT de host: preserva o logcat, mata SO o whisperlab
  (`am force-stop br.gov.sp.pcsp.whisperlab`), marca TIMEOUT no ledger e segue.

run_controle(run_id, outdir): idem para `#controleNegativo`
(fixo tiny x HYBRID no F-CURTO, 1 rep, espera RECUSADO).

Matriz (main):
  Bloco A — 9 curtas: (tiny,CPU) (tiny,NPU) (base,CPU) (base,NPU)
    (small,CPU) (small,NPU) (turbo,CPU) (turbo,NPU) (turbo,HYBRID),
    cada uma fria reps=1 + quente reps=6 (= warmup + 5 quentes validas).
    O warmup e a regra do proprio teste: fase quente/threads com reps>1 tem
    rep 0 registrada como warmup (ver T08OrtBenchmarkTest.celula).
  Controle negativo: tiny x HYBRID no CURTO (prova RECUSADO, sem fallback).
  Bloco B — 9 longas na mesma ordem: fria reps=1 + quente com
    --long-quentes {1,3} quentes validas (default 3).
    REGRA --long-quentes: e o numero de QUENTES validas excluindo o warmup;
    o driver passa reps = quentes+1 ao instrumento quando quentes>1
    (ex.: 3 -> reps=4 = warmup+3; 1 -> reps=1, sem warmup).
    Regra operacional do prompt: se a fria mostrar RTF>1.5 (ex. v3Turbo x CPU),
    rode com --long-quentes 1 para essa celula (via --only).
  Bloco C — threads CPU 2/6/8 x {tiny, small} no CURTO:
    fria reps=1 (fase=fria) + quente reps=4 = warmup+3 (fase=threads).
    threads=4 NAO e executado aqui: o driver pula e o analisador reutiliza
    a celula CPU do Bloco B (mesmas condicoes: CURTO, threads=4).

Ordem: curtas primeiro, depois controle, depois longas na mesma ordem,
depois threads. Ledger permite --resume (pula run_id ja concluido com
n_linhas>0 em entrada nao-TIMEOUT). --dry-run so imprime os comandos.

Proibicoes por construcao (nunca executadas por este driver):
  NUNCA `adb uninstall`, `pm clear`, `connectedAndroidTest`/`connectedDebugAndroidTest`,
  NUNCA toca no launcher (`br.gov.sp.pcsp.launcher`: so leitura no pre-voo),
  NUNCA commit/push. O unico kill permitido e
  `am force-stop br.gov.sp.pcsp.whisperlab`.

Uso:
  python t08_driver.py [--serial ...] [--resume] [--dry-run]
      [--long-quentes {1,3}] [--only SUBSTRING] [--ledger PATH]
  Ex. fria+quente de tiny CPU curto:
  python docs/especialista/whisper/testes/scripts/t08_driver.py --only c-tiny-cpu-curto
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------- constantes
SERIAL_PADRAO = "100.114.88.45:5555"
PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"  # somente leitura; nunca tocado
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
CLASSE = "br.gov.sp.pcsp.launcher.T08OrtBenchmarkTest"

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
EVID_T08 = CAMPANHA / "evidencias" / "T08"
DIR_CURTA = EVID_T08 / "02-matriz-curta"
DIR_LONGA = EVID_T08 / "03-matriz-longa"
DIR_THREADS = EVID_T08 / "04-threads-cpu"
DIR_CONTROLE = EVID_T08 / "01-validacao-cache-ep"
LEDGER_PADRAO = EVID_T08 / "t08-ledger.jsonl"

TIMEOUT_CURTO_S = 15 * 60   # prompt §B: teto por tentativa curta
TIMEOUT_LONGO_S = 55 * 60   # prompt §B: teto duro 45 min + folga de coleta

# (modelo_completo, hw, short) — 9 combinacoes admitidas; turbo x HYBRID (NPU->CPU) existe.
MATRIZ = [
    ("whisper-tiny", "CPU", "tiny"),
    ("whisper-tiny", "NPU", "tiny"),
    ("whisper-base", "CPU", "base"),
    ("whisper-base", "NPU", "base"),
    ("whisper-small", "CPU", "small"),
    ("whisper-small", "NPU", "small"),
    ("whisper-large-v3-turbo", "CPU", "turbo"),
    ("whisper-large-v3-turbo", "NPU", "turbo"),
    ("whisper-large-v3-turbo", "HYBRID", "turbo"),
]
THREADS_MODELOS = [("whisper-tiny", "tiny"), ("whisper-small", "small")]
THREADS_VARREDURA = (2, 6, 8)  # threads=4 reutiliza o Bloco B (driver pula)

# Comandos proibidos nesta rodada: o driver nunca os monta (falha se aparecerem).
PROIBIDOS = ("uninstall", "pm clear", "connectedAndroidTest",
             "connectedDebugAndroidTest", "force-stop " + PKG_PROD)


def agora_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _checar_seguranca(cmd_str: str) -> None:
    for p in PROIBIDOS:
        if p in cmd_str:
            raise RuntimeError("comando proibido na T08: %r em %r" % (p, cmd_str))
    if PKG_PROD in cmd_str and "force-stop" in cmd_str:
        raise RuntimeError("nunca derrubar o launcher: %r" % cmd_str)


# ------------------------------------------------------------- camada adb
BAD_PREFIX = re.compile(r"^(cat:|ls:|run-as:|No such file)", re.MULTILINE)


def valida_exec_out(texto: str, o_que: str) -> str:
    """Rejeita saidas de erro mascaradas com rc==0 (vacina do harness)."""
    if BAD_PREFIX.search(texto.strip()):
        primeira = texto.strip().splitlines()[0] if texto.strip() else "(vazio)"
        raise RuntimeError("leitura %s invalida (prefixo de erro): %s" % (o_que, primeira))
    return texto


def adb_exec_out(serial: str, *cmd: str, timeout_s: int = 60) -> str:
    """`adb -s SERIAL exec-out ...` com validacao de prefixos de erro."""
    pr = subprocess.run(["adb", "-s", serial, "exec-out", *cmd],
                        capture_output=True, timeout=timeout_s)
    texto = (pr.stdout or b"").decode("utf-8", "replace")
    return valida_exec_out(texto, "exec-out %s" % " ".join(cmd))


def adb_shell(serial: str, cmd_str: str, timeout_s: int = 120) -> subprocess.CompletedProcess:
    """`adb -s SERIAL shell <cmd_str>` (sem shell=True: compativel com pwsh)."""
    _checar_seguranca(cmd_str)
    return subprocess.run(["adb", "-s", serial, "shell", cmd_str],
                          capture_output=True, timeout=timeout_s)


def gate_termico(serial: str, espera_min: int = 10, tentativas: int = 7) -> dict:
    """Gate termico completo antes de cada celula, com espera e retry.

    Bateria < 38 C via `dumpsys battery` (temperature em decimos),
    skin HAL < 38 C + thermal-status < 3 via `dumpsys thermalservice`.
    Toda leitura passa por `adb exec-out` com rejeicao dos prefixos
    `cat:/ls:/run-as:/No such file`. Se o gate reprovar por temperatura,
    espera `espera_min` min e tenta de novo (ate `tentativas` no total);
    cada espera e registrada no stdout. Lanca RuntimeError so se esgotar
    as tentativas. Devolve dict com as medidas da passagem que passou.
    """
    ultima = ""
    for t in range(1, tentativas + 1):
        bat = adb_exec_out(serial, "dumpsys", "battery")
        m = re.search(r"temperature:\s*(\d+)", bat)
        if not m:
            raise RuntimeError("gate termico: sem `temperature:` em dumpsys battery")
        bat_c = int(m.group(1)) / 10.0
        th = adb_exec_out(serial, "dumpsys", "thermalservice")
        st = re.search(r"Thermal Status:\s*(\d+)", th)
        thermal_status = int(st.group(1)) if st else -1
        # Vacina T08: a secao "Cached temperatures" do dumpsys fica obsoleta
        # (ex.: skin cached 41.4 C com HAL atual 26.8 C). O gate usa SEMPRE a
        # secao "Current temperatures from HAL" quando presente; so sem ela
        # cai para a saida inteira (registrado em detalhe["fonte_skin"]).
        hal = th.split("Current temperatures from HAL")
        fonte_skin = "hal" if len(hal) > 1 else "completa"
        th_skin = hal[1] if len(hal) > 1 else th
        skins = []
        for mm in re.finditer(
                r"Temperature\{mValue=([0-9.]+),\s*mType=\d+,\s*mName=([^,]+),\s*mStatus=\d+\}", th_skin):
            nome = mm.group(2).strip()
            if "skin" in nome.lower():
                skins.append((nome, float(mm.group(1))))
        detalhe = {"bateria_c": bat_c, "thermal_status": thermal_status,
                   "fonte_skin": fonte_skin,
                   "skins": [{"nome": n, "valor": v} for n, v in skins]}
        problemas = []
        if bat_c >= 38.0:
            problemas.append("bateria %.1f C >= 38 C" % bat_c)
        if thermal_status < 0:
            problemas.append("thermal_status ilegivel")
        elif thermal_status >= 3:
            problemas.append("thermal_status %d >= 3" % thermal_status)
        for n, v in skins:
            if v >= 38.0:
                problemas.append("skin %s %.1f C >= 38 C" % (n, v))
        if not problemas:
            if t > 1:
                print("  gate termico OK apos %d espera(s)" % (t - 1))
            return detalhe
        ultima = "; ".join(problemas)
        print("  gate termico reprovado (tentativa %d/%d): %s — esperando %d min"
              % (t, tentativas, ultima, espera_min))
        if t < tentativas:
            time.sleep(espera_min * 60)
    raise RuntimeError("gate termico REPROVADO apos %d tentativas: %s"
                       " — aguardar resfriamento, nunca paralelizar"
                       % (tentativas, ultima))


def force_stop(serial: str, dry_run: bool = False) -> str:
    """Processo novo: mata SO o whisperlab. Nunca o launcher."""
    cmd = "am force-stop " + PKG_LAB
    _checar_seguranca(cmd)
    if dry_run:
        print("    [dry-run] adb -s %s shell %s" % (serial, cmd))
        return cmd
    adb_shell(serial, cmd)
    return cmd


# ------------------------------------------------------------------ ledger
def ledger_append(ledger: Path, evento: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    evento = dict(evento)
    evento.setdefault("ts", agora_iso())
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def ledger_ler(ledger: Path) -> list:
    if not ledger.is_file():
        return []
    saida = []
    for linha in ledger.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            saida.append(json.loads(linha))
        except Exception:
            continue
    return saida


def concluidos(ledger: Path) -> set:
    """run_id com pelo menos uma entrada nao-TIMEOUT e n_linhas>0 (--resume pula)."""
    feitos = set()
    for e in ledger_ler(ledger):
        if e.get("resultado") not in ("TIMEOUT", "DRYRUN") and int(e.get("n_linhas", 0) or 0) > 0:
            feitos.add(e.get("run_id"))
    return feitos


# ------------------------------------------------- extracao logcat / jsonl
def extrair_jsonl(logcat_txt: str) -> list:
    """Filtra as linhas JSON `{...}` do `logcat -d -s T08-CEL`.

    O logcat prefixa cada linha (`... I T08-CEL: {...}`); recorta do primeiro
    `{` ao ultimo `}` e so aceita o que parseia como JSON.
    """
    linhas = []
    for crua in logcat_txt.splitlines():
        i = crua.find("{")
        j = crua.rfind("}")
        if i < 0 or j <= i:
            continue
        cand = crua[i:j + 1]
        try:
            json.loads(cand)
        except Exception:
            continue
        linhas.append(cand)
    return linhas


def pids_de(jsonl_linhas: list) -> list:
    pids = []
    for l in jsonl_linhas:
        try:
            p = json.loads(l).get("pid")
        except Exception:
            continue
        if isinstance(p, int) and p not in pids:
            pids.append(p)
    return pids


# ------------------------------------------------------------- execucao
def _instrument_cmd(metodo: str, extras: list) -> str:
    cmd = ("am instrument -w -e class %s#%s %s %s/%s"
           % (CLASSE, metodo, " ".join(extras), PKG_TEST, RUNNER))
    _checar_seguranca(cmd)
    return cmd


def run_celula(modelo: str, hw: str, fixture: str, fase: str, reps: int,
               threads: int, run_id: str, outdir: str | Path,
               serial: str = SERIAL_PADRAO, ledger: Path = LEDGER_PADRAO,
               dry_run: bool = False) -> dict:
    """Executa UMA celula `#celula` e arquiva logcat + jsonl + ledger.

    (a) `logcat -c` antes; (b) `am instrument ...#celula` com timeout de host
    (CURTO 15 min / LONGO 55 min); (c) `logcat -d -s T08-CEL` IMEDIATAMENTE
    apos, salvando `logcat-<run_id>.txt` e `<run_id>.jsonl` no outdir;
    (d) append no ledger. Em TIMEOUT: preserva logcat, derruba SO o
    whisperlab, marca TIMEOUT e segue (sem raise).
    """
    outdir = Path(outdir)
    longo = fixture.upper() == "LONGO"
    timeout_s = TIMEOUT_LONGO_S if longo else TIMEOUT_CURTO_S
    extras = ["-e", "t08_run_id", run_id, "-e", "t08_modelo", modelo,
              "-e", "t08_hw", hw, "-e", "t08_fixture", fixture.upper(),
              "-e", "t08_fase", fase, "-e", "t08_reps", str(reps),
              "-e", "t08_threads", str(threads)]
    # achata para string do `am instrument` (valores sem espaco nesta rodada)
    flat = []
    for i in range(0, len(extras), 3):
        flat.append("%s %s %s" % (extras[i], extras[i + 1], extras[i + 2]))
    cmd = _instrument_cmd("celula", flat)
    if dry_run:
        print("adb -s %s shell %s  # timeout %ds -> %s/" % (serial, cmd, timeout_s, outdir))
        return {"run_id": run_id, "resultado": "DRYRUN", "rc": None, "n_linhas": 0}

    gate = gate_termico(serial)
    print("  gate termico ok: bateria=%.1fC thermal=%s skins=%d fonte=%s"
          % (gate["bateria_c"], gate["thermal_status"], len(gate["skins"]),
             gate.get("fonte_skin", "?")))
    subprocess.run(["adb", "-s", serial, "logcat", "-c"], capture_output=True, timeout=60)
    print("  -> %s [%s/%s/%s/%s reps=%d th=%d] timeout=%ds"
          % (run_id, modelo, hw, fixture.upper(), fase, reps, threads, timeout_s))
    rc: int | str = 0
    resultado = "OK"
    try:
        pr = subprocess.run(["adb", "-s", serial, "shell", cmd],
                            capture_output=True, timeout=timeout_s)
        rc = pr.returncode
        if rc != 0:
            err = ((pr.stdout or b"") + (pr.stderr or b"")).decode("utf-8", "replace")[-500:]
            print("     instrument rc=%s (segue p/ logcat): %s" % (rc, " ".join(err.split())))
    except subprocess.TimeoutExpired:
        rc, resultado = "TIMEOUT", "TIMEOUT"
        print("     TIMEOUT de host (%ds); preservando logcat e seguindo" % timeout_s)

    # (c) extracao IMEDIATA — antes de qualquer outro comando que rode logcat
    prlog = subprocess.run(["adb", "-s", serial, "logcat", "-d", "-s", "T08-CEL"],
                           capture_output=True, timeout=120)
    logcat = (prlog.stdout or b"").decode("utf-8", "replace")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / ("logcat-%s.txt" % run_id)).write_text(logcat, encoding="utf-8")
    jl = extrair_jsonl(logcat)
    (outdir / ("%s.jsonl" % run_id)).write_text("\n".join(jl) + ("\n" if jl else ""),
                                               encoding="utf-8")
    print("     logcat: %d linhas JSON -> %s.jsonl" % (len(jl), run_id))

    if resultado == "TIMEOUT":
        force_stop(serial)  # SO o whisperlab; nunca o launcher
    ledger_append(ledger, {"run_id": run_id, "celula": "%s/%s/%s" % (modelo, hw, fixture.upper()),
                           "fase": fase, "reps": reps, "threads": threads, "rc": rc,
                           "resultado": resultado, "n_linhas": len(jl),
                           "pids": pids_de(jl), "outdir": str(outdir),
                           "cmd": "adb -s %s shell %s" % (serial, cmd)})
    return {"run_id": run_id, "resultado": resultado, "rc": rc, "n_linhas": len(jl)}


def run_controle(run_id: str, outdir: str | Path,
                 serial: str = SERIAL_PADRAO, ledger: Path = LEDGER_PADRAO,
                 dry_run: bool = False) -> dict:
    """Controle negativo `#controleNegativo` (tiny x HYBRID, CURTO, 1 rep)."""
    outdir = Path(outdir)
    cmd = _instrument_cmd("controleNegativo", ["-e", "t08_run_id", run_id])
    if dry_run:
        print("adb -s %s shell %s  # timeout %ds -> %s/" % (serial, cmd, TIMEOUT_CURTO_S, outdir))
        return {"run_id": run_id, "resultado": "DRYRUN", "rc": None, "n_linhas": 0}

    gate_termico(serial)
    subprocess.run(["adb", "-s", serial, "logcat", "-c"], capture_output=True, timeout=60)
    print("  -> %s [controle tiny/HYBRID/CURTO] timeout=%ds" % (run_id, TIMEOUT_CURTO_S))
    rc: int | str = 0
    resultado = "OK"
    try:
        pr = subprocess.run(["adb", "-s", serial, "shell", cmd],
                            capture_output=True, timeout=TIMEOUT_CURTO_S)
        rc = pr.returncode
    except subprocess.TimeoutExpired:
        rc, resultado = "TIMEOUT", "TIMEOUT"
        print("     TIMEOUT de host; preservando logcat e seguindo")
    prlog = subprocess.run(["adb", "-s", serial, "logcat", "-d", "-s", "T08-CEL"],
                           capture_output=True, timeout=120)
    logcat = (prlog.stdout or b"").decode("utf-8", "replace")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / ("logcat-%s.txt" % run_id)).write_text(logcat, encoding="utf-8")
    jl = extrair_jsonl(logcat)
    (outdir / ("%s.jsonl" % run_id)).write_text("\n".join(jl) + ("\n" if jl else ""),
                                               encoding="utf-8")
    print("     logcat: %d linhas JSON -> %s.jsonl" % (len(jl), run_id))
    if resultado == "TIMEOUT":
        force_stop(serial)
    ledger_append(ledger, {"run_id": run_id, "celula": "whisper-tiny/HYBRID/CURTO-controle",
                           "fase": "controle", "reps": 1, "threads": 4, "rc": rc,
                           "resultado": resultado, "n_linhas": len(jl),
                           "pids": pids_de(jl), "outdir": str(outdir),
                           "cmd": "adb -s %s shell %s" % (serial, cmd)})
    return {"run_id": run_id, "resultado": resultado, "rc": rc, "n_linhas": len(jl)}


# ------------------------------------------------------------------ main
def montar_plano(long_quentes: int) -> list:
    """Plano ordenado: 9 curtas, controle, 9 longas, threads (2/6/8 x tiny/small).

    reps do instrumento incluem o warmup quando >1 (regra do teste):
    curta quente reps=6 (warmup+5); longa quente reps=long_quentes+1
    (ex.: 3 -> reps=4 = warmup+3); threads quente reps=4 (warmup+3,
    fase=threads). Fria sempre reps=1.
    """
    plano = []
    for modelo, hw, short in MATRIZ:
        tag = "%s-%s" % (short, hw.lower())
        plano.append({"kind": "celula", "modelo": modelo, "hw": hw, "fixture": "CURTO",
                      "fase": "fria", "reps": 1, "threads": 4,
                      "run_id": "c-%s-curto-fria" % tag, "outdir": DIR_CURTA})
        plano.append({"kind": "celula", "modelo": modelo, "hw": hw, "fixture": "CURTO",
                      "fase": "quente", "reps": 6, "threads": 4,
                      "run_id": "c-%s-curto-quente" % tag, "outdir": DIR_CURTA})
    plano.append({"kind": "controle", "run_id": "ctrl-tiny-hybrid-curto", "outdir": DIR_CONTROLE})
    for modelo, hw, short in MATRIZ:
        tag = "%s-%s" % (short, hw.lower())
        reps_q = 1 if long_quentes <= 1 else long_quentes + 1
        plano.append({"kind": "celula", "modelo": modelo, "hw": hw, "fixture": "LONGO",
                      "fase": "fria", "reps": 1, "threads": 4,
                      "run_id": "l-%s-longo-fria" % tag, "outdir": DIR_LONGA})
        plano.append({"kind": "celula", "modelo": modelo, "hw": hw, "fixture": "LONGO",
                      "fase": "quente", "reps": reps_q, "threads": 4,
                      "run_id": "l-%s-longo-quente" % tag, "outdir": DIR_LONGA})
    for modelo, short in THREADS_MODELOS:
        for th in THREADS_VARREDURA:
            plano.append({"kind": "celula", "modelo": modelo, "hw": "CPU", "fixture": "CURTO",
                          "fase": "fria", "reps": 1, "threads": th,
                          "run_id": "t-%s-cpu-%dth-fria" % (short, th), "outdir": DIR_THREADS})
            plano.append({"kind": "celula", "modelo": modelo, "hw": "CPU", "fixture": "CURTO",
                          "fase": "threads", "reps": 4, "threads": th,
                          "run_id": "t-%s-cpu-%dth-quente" % (short, th), "outdir": DIR_THREADS})
    return plano


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description="T08 driver de host (benchmark ORT)")
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    ap.add_argument("--resume", action="store_true",
                    help="pula run_id ja concluido com n_linhas>0 (ledger)")
    ap.add_argument("--dry-run", action="store_true", help="so imprime os comandos")
    ap.add_argument("--long-quentes", type=int, choices=(1, 3), default=3,
                    help="quentes validas por celula longa (exclui warmup); "
                         "use 1 se a fria mostrar RTF>1.5 (default: 3)")
    ap.add_argument("--only", default="",
                    help="executa so run_ids contendo esta substring "
                         "(ex.: c-tiny-cpu-curto = fria+quente de tiny CPU curto)")
    ap.add_argument("--ledger", default=str(LEDGER_PADRAO))
    a = ap.parse_args(argv)

    plano = montar_plano(a.long_quentes)
    if a.only:
        plano = [p for p in plano if a.only in p["run_id"]]
        if not plano:
            print("nenhum run_id contem %r" % a.only)
            return 2
    ledger = Path(a.ledger)
    feitos = concluidos(ledger) if a.resume else set()
    print("T08 driver: %d passos (long-quentes=%d, resume=%s, dry-run=%s)"
          % (len(plano), a.long_quentes, a.resume, a.dry_run))
    timeouts = 0
    for p in plano:
        if p["run_id"] in feitos:
            print("  pula %s (ledger: concluido com n_linhas>0)" % p["run_id"])
            continue
        if p["kind"] == "controle":
            r = run_controle(p["run_id"], p["outdir"], serial=a.serial,
                             ledger=ledger, dry_run=a.dry_run)
        else:
            # fria = processo novo: force-stop SO do whisperlab antes
            if p["fase"] == "fria" and not a.dry_run:
                force_stop(a.serial)
                time.sleep(2.0)
            r = run_celula(p["modelo"], p["hw"], p["fixture"], p["fase"], p["reps"],
                           p["threads"], p["run_id"], p["outdir"],
                           serial=a.serial, ledger=ledger, dry_run=a.dry_run)
        if r.get("resultado") == "TIMEOUT":
            timeouts += 1
    print("T08 driver fim: %d passos, %d TIMEOUT(s). Ledger: %s" % (len(plano), timeouts, ledger))
    return 0


if __name__ == "__main__":
    sys.exit(main())
