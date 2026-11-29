#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T05 — DRIVER DE HOST da bateria robustez/ciclo de vida (Whisper.cpp).

Espelho do `t04_driver.py` (prevoo/celulas/analisar, LEDGER retomável),
estendido para a T05:

  prevoo      verifica aparelho/bateria/temp/lib/modelos/fixtures/sabotage-base
  celulas     executa as células de spec-t05-*.json (retomável por ledger),
              com logcat filtrado + pull de JSON/amostras/JSONL por rep
  analisar    chama t05_analisar.py (tabelas geradas do JSON/JSONL, nunca à mão)

Regras (prompt T05 §0, valem do início ao fim):
 * NUNCA adb uninstall / pm clear / connectedDebugAndroidTest contra o launcher.
 * Só instrumenta br.gov.sp.pcsp.whisperlab / .test; só `adb install -r` no .test.
 * Zero edição de produção; zero commit/push; zero publicação.
 * Evidências só em evidencias/T05/ (+ manifesto próprio).
 * Force-stop duplo ANTES da célula, EXCETO SESSOES20/TRANSICAO/OOM/TERMICA,
   que mantêm o processo vivo (vazamento/estado só aparecem sem reiniciar).
 * Sabotagem segura (Blocos 3–4): backup com SHA antes, restaura + confere
   depois; NUNCA deixa /data com < 1 GB livre; NUNCA toca em /data raiz.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
SCRIPTS = CAMPANHA / "scripts"
EVID = CAMPANHA / "evidencias" / "T05"
CELULAS_DIR = EVID / "celulas"
RODADA = "T05"

PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
SERIAL_PADRAO = "100.114.88.45:5555"

# Package real do runner (igual ao da T04: o source set androidTest usa
# br.gov.sp.pcsp.launcher; NÃO é br.gov.sp.pcsp.whisperlab).
CLASSE = "br.gov.sp.pcsp.launcher.T05RobustezTest"
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
OUTDIR_REMOTO = "art-lab/t05"
OUTDIR_LEITURA = "files/art-lab/t05"
LEDGER = EVID / "t05_ledger.jsonl"

SO_SHA16 = "e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723"
MODELOS = {
    "tiny": ("ggml-tiny.bin", 77_691_713),
    "base": ("ggml-base.bin", 147_951_465),
    "small": ("ggml-small.bin", 487_601_967),
    "v3Turbo": ("ggml-large-v3-turbo.bin", 1_624_555_275),
}
# Fixtures que a T05 exige no sandbox (fixtures/ servido pelo FixtureProvider;
# pcm/ para as rotas live/branco).
PCMS_ESPERADOS = {
    "F-CURTO.pcm": None,
    "F-LIVE-C4.pcm": "a0540b1d2e8727086",
    "F-SILENCIO.pcm": None,
}
WAVS_ESPERADOS = {
    "F-SILENCIO.wav": None,
    "F-CURTO.pcm": None,  # cópia em fixtures/ p/ o FixtureProvider servir
    "F-SILENCIO.pcm": None,
}
BATERIA_MIN = 50
TEMPERATURA_TETO_C = 38.0
DATA_LIVRE_MIN_GB = 1.0
BAK_DIR = "/data/local/tmp/t05bak"

# Cenas que MANTÊM o processo (sem force-stop antes/durante).
SEM_RESET = {"SESSOES20", "TRANSICAO", "OOM", "TERMICA"}


class HarnessAbort(RuntimeError):
    """Erro que cancela a rodada: pré-condição violada."""


def _carregar_t01():
    caminho = SCRIPTS / "t01_harness.py"
    if not caminho.is_file():
        raise HarnessAbort("t01_harness.py não encontrado em {}".format(caminho))
    spec = importlib.util.spec_from_file_location("t01_harness", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T01 = _carregar_t01()
Adb = T01.Adb


def agora_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dir_celula(run_id: str) -> Path:
    d = CELULAS_DIR / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def ledger_append(evento: dict) -> None:
    EVID.mkdir(parents=True, exist_ok=True)
    evento = dict(evento)
    evento.setdefault("ts", agora_iso())
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def ledger_ler() -> list[dict]:
    if not LEDGER.is_file():
        return []
    saida = []
    for linha in LEDGER.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            saida.append(json.loads(linha))
        except Exception:
            continue
    return saida


def celulas_concluidas() -> dict[str, dict]:
    feito = {}
    for e in ledger_ler():
        if e.get("evento") == "celula_fim" and e.get("estado") in ("COMPLETA", "PARCIAL", "FALHOU", "BLOQUEADO"):
            feito[e["run_id"]] = e
    return feito


def resfriar(adb, tetoC: float = TEMPERATURA_TETO_C, tetoMin: float = 25.0) -> float:
    # VACINA T05 (m1-arq-cpu rc=125): bateria ≤ teto NÃO basta — skin quente
    # (45,8 °C) + thermal_status=3 travaram o despacho por 240 s × 2 mesmo com
    # bateria a 34,4 °C. Esperar também status < 3 e skin ≤ teto.
    def quente():
        t = adb.temperatura_bateria_c()
        try:
            term = termica_resumo(adb)
        except Exception:
            term = {}
        skins = term.get("skin_c") or []
        status = term.get("thermal_status", -1)
        return t, skins, status, (t > tetoC or (status is not None and status >= 3)
                                  or any(s > tetoC for s in skins))
    t, skins, status, q = quente()
    inicio = time.time()
    while q and (time.time() - inicio) < tetoMin * 60:
        print("    resfriando... bateria {:.1f} C skin {} status {} (teto {:.1f} C)".format(
            t, ",".join("{:.1f}".format(s) for s in skins), status, tetoC))
        time.sleep(20)
        t, skins, status, q = quente()
    return t


def termica_resumo(adb) -> dict:
    out = adb.shell("dumpsys thermalservice")
    temps = {}
    for m in re.finditer(r"Temperature\{mValue=([0-9.]+), mType=(\d+), mName=([^,]+), mStatus=(\d+)\}", out):
        temps[m.group(3)] = {"valor": float(m.group(1)), "tipo": int(m.group(2)), "status": int(m.group(4))}
    status = re.search(r"Thermal Status:\s*(\d+)", out)
    skin = [v["valor"] for k, v in temps.items() if k == "skin"]
    return {
        "bateria_c": adb.temperatura_bateria_c(),
        "skin_c": skin,
        "thermal_status": int(status.group(1)) if status else -1,
    }


def pss_do_pacote(adb) -> int:
    out = adb.shell("dumpsys meminfo {}".format(PKG_LAB))
    m = re.search(r"TOTAL PSS:\s*(\d+)", out)
    return int(m.group(1)) if m else -1


def force_stop_lab(adb) -> None:
    # T04: derrubar também o .test — um processo de instrumentação obsoleto
    # (sobrevive ao force-stop do lab) é reaproveitado pelo `am instrument`
    # seguinte e a célula trava antes da 1ª amostra.
    adb.shell("am force-stop " + PKG_LAB)
    adb.shell("am force-stop " + PKG_TEST)


def esperar_morte(adb, teto_s: float = 30.0) -> dict:
    # VACINA T05 (m1 "Process crashed" em 0,6 s): o `am force-stop` é
    # assíncrono no system_server — o kill (signal 9) pode pousar DEPOIS do
    # `am instrument` seguinte, e o AM declara "Crash of app running
    # instrumentation". Drenar os PIDs antes de prosseguir, sempre.
    import time as _t
    ini = _t.time()
    while (_t.time() - ini) < teto_s:
        lab = (adb.shell("pidof " + PKG_LAB) or "").strip()
        tst = (adb.shell("pidof " + PKG_TEST) or "").strip()
        if not lab and not tst:
            return {"drenado": True, "espera_s": round(_t.time() - ini, 1)}
        _t.sleep(2.0)
    return {"drenado": False, "lab": lab.strip()[:60], "test": tst.strip()[:60],
            "espera_s": round(_t.time() - ini, 1)}


# ======================================================================
# Helpers T05: meminfo detalhado, threads/fd, cache/files
# ======================================================================
def pid_do_lab(adb) -> int:
    out = (adb.shell("pidof " + PKG_LAB) or "").strip()
    try:
        return int(out.split()[0])
    except Exception:
        return -1


def meminfo_detalhe(adb) -> dict:
    """TOTAL/Native/Dalvik/Graphics do `dumpsys meminfo <lab>` (parse, nunca à mão)."""
    out = adb.shell("dumpsys meminfo {}".format(PKG_LAB))
    def num(rx):
        m = re.search(rx, out)
        return int(m.group(1)) if m else -1
    gfx = -1
    m = re.search(r"Graphics:\s*(\d+)", out)
    if m:
        gfx = int(m.group(1))
    else:
        m = re.search(r"GL:\s*(\d+)", out)
        if m:
            gfx = int(m.group(1))
    return {
        "total_pss_kib": num(r"TOTAL PSS:\s*(\d+)"),
        "native_heap_kib": num(r"Native Heap:\s*(\d+)"),
        "dalvik_heap_kib": num(r"Dalvik Heap:\s*(\d+)"),
        "graphics_kib": gfx,
    }


def threads_fd(adb) -> dict:
    """Threads (`Status: Threads:`) e FDs (`ls /proc/pid/fd | wc -l`) via run-as."""
    pid = pid_do_lab(adb)
    if pid <= 0:
        return {"pid": -1, "threads": -1, "fds": -1, "nota": "lab sem processo"}
    th = adb.shell("run-as {} cat /proc/{}/status | grep -m1 Threads:".format(PKG_LAB, pid))
    fds = adb.shell("run-as {} sh -c 'ls /proc/{}/fd | wc -l'".format(PKG_LAB, pid))
    try:
        n_th = int(re.search(r"(\d+)", th).group(1))
    except Exception:
        n_th = -1
    try:
        n_fd = int(re.search(r"(\d+)", fds).group(1))
    except Exception:
        n_fd = -1
    return {"pid": pid, "threads": n_th, "fds": n_fd}


def cache_files(adb, topo: int = 30) -> dict:
    """du + ls do cache/files do sandbox (detectar WAV/PCM/spool órfãos)."""
    base = "run-as {} ".format(PKG_LAB)
    du_c = adb.shell(base + "du -sk files/art-lab files/cache cache 2>/dev/null")
    ls_c = adb.shell(base + "ls -l files/art-lab 2>/dev/null | head -{}".format(topo))
    ls_f = adb.shell(base + "ls -l files/ 2>/dev/null | head -{}".format(topo))
    orfaos = adb.shell(base + "ls -l files/art-lab/*.wav files/art-lab/*.pcm "
                             "files/cache/*.wav files/cache/*.pcm 2>/dev/null | head -{}".format(topo))
    return {"du_kb": du_c.strip(), "ls_artlab": ls_c.strip(),
            "ls_files": ls_f.strip(), "possiveis_orfaos": orfaos.strip()}


# ======================================================================
# Sabotagem segura: modelos (Bloco 3) e escrita (Bloco 4)
# ======================================================================
def espaco_livre_gb(adb, ponto: str = "/data") -> float:
    out = adb.shell("df -k {} | tail -1".format(ponto))
    partes = out.split()
    try:
        kb = int(partes[3])
        return kb / 1024.0 / 1024.0
    except Exception:
        return -1.0


def _modelo_lab_path(chave: str) -> str:
    nome, _ = MODELOS[chave]
    return "/sdcard/Android/data/{}/files/whisper_models/{}".format(PKG_LAB, nome)


def backup_modelo(adb, chave: str) -> dict:
    """Copia o modelo íntegro p/ BAK_DIR + SHA-256 (prova de restauração).

    VACINA T05 (m1-arq-cpu): nunca sabotar sem backup válido — o .bak é
    verificado (existe + SHA confere com a origem) e qualquer divergência
    ABORTA a célula (HarnessAbort → BLOQUEADO), em vez de contaminar o bloco.
    """
    src = _modelo_lab_path(chave)
    adb.shell_root("mkdir -p {}".format(BAK_DIR))
    crua = adb.shell_root("sha256sum {}".format(src)) or ""
    if "No such" in crua:
        raise HarnessAbort("modelo {} ausente antes do backup; sabotagem recusada".format(chave))
    sha = crua.strip().split()[0] if crua.strip() else ""
    if not sha:
        raise HarnessAbort("SHA vazio p/ {} antes do backup; sabotagem recusada".format(chave))
    # VACINA T05 (bak envenenado com 1 MB): dois drivers concorrentes fizeram
    # backup de um modelo já sabotado. O tamanho tem de ser o oficial.
    esperado = MODELOS.get(chave, ("", -1))[1]
    tam_src = (adb.shell_root("stat -c %s {}".format(src)) or "").strip()
    if esperado > 0 and tam_src != str(esperado):
        raise HarnessAbort("modelo {} com {} B (esperado {} B); backup/bloqueio recusado para não envenenar o .bak".format(chave, tam_src, esperado))
    adb.shell_root("cp -f {} {}/{}.bak && chmod 600 {}/{}.bak".format(src, BAK_DIR, chave, BAK_DIR, chave))
    bak = "{}/{}.bak".format(BAK_DIR, chave)
    sha_bak = (adb.shell_root("sha256sum {}".format(bak)) or "").strip().split()
    sha_bak = sha_bak[0] if sha_bak else ""
    if sha_bak != sha:
        raise HarnessAbort("backup de {} divergiu: {} != {}".format(chave, sha_bak[:16], sha[:16]))
    tam = (adb.shell_root("stat -c %s {}/{}.bak".format(BAK_DIR, chave)) or "").strip()
    return {"modelo": chave, "sha256": sha, "bytes": tam}


_UID_CACHE: dict = {}


def app_uid(adb, pkg: str = None) -> str:
    """UID numérico do pacote (via dumpsys); sem ele o restore cria arquivo de root ilegível p/ o app."""
    pkg = pkg or PKG_LAB
    if pkg not in _UID_CACHE:
        out = adb.shell("dumpsys package {} | grep -m1 userId=".format(pkg)) or ""
        m = re.search(r"userId=(\d+)", out)
        if not m:
            raise HarnessAbort("UID de {} não encontrado; restore recusado".format(pkg))
        _UID_CACHE[pkg] = m.group(1)
    return _UID_CACHE[pkg]


def restaurar_modelo(adb, chave: str, esperado_sha: str = "") -> dict:
    # VACINA T05 (B4 com "modelo ausente ou ilegível"): `cp` via su cria o
    # arquivo como root:ext_data_rw 660 e o app (sem esse grupo no FUSE) não lê
    # — o restore TEM de devolver a posse ao UID do lab.
    """Restaura o .bak + confere SHA-256. Falha explícita se divergir."""
    src = _modelo_lab_path(chave)
    bak = "{}/{}.bak".format(BAK_DIR, chave)
    existe = (adb.shell_root("test -f {} && echo SIM".format(bak)) or "").strip()
    if "SIM" not in existe:
        raise HarnessAbort("backup ausente para {} ({}); restauração recusada".format(chave, bak))
    uid = app_uid(adb)
    adb.shell_root("cp -f {} {} && chown {}:ext_data_rw {} && chmod 660 {}".format(bak, src, uid, src, src))
    sha = (adb.shell_root("sha256sum {}".format(src)) or "").strip().split()
    sha = sha[0] if sha else ""
    ok = (not esperado_sha) or (sha == esperado_sha)
    if not ok:
        raise HarnessAbort("SHA pós-restauração divergiu p/ {}: {} != {}".format(chave, sha[:16], esperado_sha[:16]))
    return {"modelo": chave, "sha256": sha, "confere": ok}


def sabotar_modelo(adb, chave: str, cenario: str) -> dict:
    """M1 ausente · M2 vazio · M3 truncado 1 MB · M4 corrompido 1 MB aleatório."""
    src = _modelo_lab_path(chave)
    if cenario == "M1":
        adb.shell_root("rm -f {}".format(src))
        return {"cenario": "M1", "acao": "removido"}
    if cenario == "M2":
        adb.shell_root("truncate -s 0 {}".format(src))
        return {"cenario": "M2", "acao": "0 bytes"}
    if cenario == "M3":
        adb.shell_root("head -c 1048576 {} > /data/local/tmp/t05m3.bin && cat /data/local/tmp/t05m3.bin > {} "
                       "&& rm -f /data/local/tmp/t05m3.bin".format(src, src))
        return {"cenario": "M3", "acao": "primeiros 1 MB"}
    if cenario == "M4":
        adb.shell_root("head -c 1048576 /dev/urandom > {}".format(src))
        return {"cenario": "M4", "acao": "1 MB aleatório"}
    raise HarnessAbort("cenário negativo desconhecido: " + cenario)


def sabotar_escrita(adb, modo: str, alvo: str) -> dict:
    # VACINA T05 (02:xx, duas camadas): (1) /data/data/<pkg>/files é um
    # esqueleto root que DIVERGE do dir real do app (/data/user/0, visto via
    # run-as e pelo app) — chmod/echo por root em /data/data caem no vazio
    # silenciosamente; (2) files/ raiz é root (sem mkdir) — o alvo vive sob
    # files/art-lab/ (dono u0_a534). Tudo aqui é via run-as (mesma visão do
    # app); root não é usado nem necessário.
    """DIR_SEM_PERMISSAO: subdir chmod 500 · ARQUIVO_BLOQUEIO: arquivo no lugar
    do dir. NUNCA em /data raiz; exige ≥1 GB livre antes."""
    livre = espaco_livre_gb(adb, "/data")
    if livre >= 0 and livre < DATA_LIVRE_MIN_GB:
        raise HarnessAbort("espaço em /data abaixo de 1 GB ({:.2f} GB): sabotagem recusada".format(livre))
    if ".." in alvo or alvo.startswith("/"):
        raise HarnessAbort("alvo de sabotagem inválido: " + alvo)
    # VACINA T05 (03:3x, a raiz de tudo): o CWD do `run-as` é a raiz do pacote
    # (/data/user/0/<pkg>), NÃO o filesDir — todo caminho relativo precisa do
    # prefixo `files/`. Sem ele o driver sabotava `<pkg>/art-lab/...` (irmão
    # de files/) enquanto o app sondava `<pkg>/files/art-lab/...`: sabotagem
    # fantasma + sonda gravável. (E /data/data/<pkg>/files por root diverge
    # do dir real — nunca usar.)
    base = "run-as {} ".format(PKG_LAB)

    def rel(p: str) -> str:
        return p if p.startswith("files/") else "files/" + p
    alvo_f = rel(alvo)
    if modo == "DIR_SEM_PERMISSAO":
        adb.shell(base + "rm -rf {}".format(alvo_f))
        adb.shell(base + "mkdir -p {}".format(alvo_f))
        adb.shell(base + "chmod 500 {}".format(alvo_f))
        # verificação do efeito (ls do próprio run-as): tem de ser dr-x.
        perms = (adb.shell(base + "ls -ld {}".format(alvo_f)) or "").strip()
        if not perms.startswith("dr-x"):
            raise HarnessAbort("chmod 500 não pegou em {}: {!r}".format(alvo_f, perms[:80]))
        return {"modo": modo, "alvo": alvo, "livre_gb_antes": round(livre, 2),
                "perms_apos": perms[:80]}
    if modo == "ARQUIVO_BLOQUEIO":
        adb.shell(base + "rm -rf {}".format(alvo_f))
        adb.shell(base + "sh -c 'echo BLOQUEIO > {}'".format(alvo_f))
        # verificação: o alvo tem de ser ARQUIVO (não dir, não ausente).
        tipo = (adb.shell(base + "sh -c 'test -f {} && echo ARQ; test -d {} && echo DIR'".format(alvo_f, alvo_f)) or "").strip()
        if "ARQ" not in tipo:
            raise HarnessAbort("arquivo-bloqueio não materializou em {}: {!r}".format(alvo_f, tipo[:80]))
        return {"modo": modo, "alvo": alvo, "livre_gb_antes": round(livre, 2), "tipo_apos": tipo}
    raise HarnessAbort("modo de espaço desconhecido: " + modo)


def restaurar_escrita(adb, alvo: str) -> dict:
    base = "run-as {} ".format(PKG_LAB)
    alvo_f = alvo if alvo.startswith("files/") else "files/" + alvo
    adb.shell(base + "chmod 700 {} 2>/dev/null; rm -rf {}".format(alvo_f))
    sobra = (adb.shell(base + "sh -c 'test -e {} && echo RESTO || echo LIMPO'".format(alvo_f)) or "").strip()
    livre = espaco_livre_gb(adb, "/data")
    return {"alvo": alvo, "estado_apos": sobra,
            "livre_gb_depois": round(livre, 2) if livre >= 0 else -1}


# ======================================================================
# Subcomando: prevoo
# ======================================================================
def cmd_prevoo(adb) -> int:
    falhas = []
    linhas = []

    def chk(rotulo, ok, detalhe=""):
        linhas.append("{:44s} {}".format(rotulo, "OK " + detalhe if ok else "FALHA " + detalhe))
        print(linhas[-1])
        if not ok:
            falhas.append(rotulo)

    modelo = adb.shell("getprop ro.product.model").strip()
    chk("aparelho PJA110", modelo == "PJA110", modelo)
    chk("serial fixado", adb.serial == SERIAL_PADRAO, adb.serial)
    bat = adb.shell("dumpsys battery")
    nivel = re.search(r"level:\s*(\d+)", bat)
    pct = int(nivel.group(1)) if nivel else -1
    chk("bateria >= {}%".format(BATERIA_MIN), pct >= BATERIA_MIN, "{}%".format(pct))
    for pkg in (PKG_LAB, PKG_TEST):
        out = adb.shell("pm path " + pkg).strip()
        chk("pacote " + pkg, out.startswith("package:"), out.splitlines()[0] if out else "(ausente)")
    prod = adb.shell("pm path " + PKG_PROD).strip()
    chk("launcher presente (não tocado)", prod.startswith("package:"), prod.splitlines()[0] if prod else "(ausente)")
    lib = "/data/data/{}/files/whisperlab-libs/libsig_whisper.so".format(PKG_LAB)
    h = (adb.shell_root("sha256sum " + lib) or "").strip()
    chk("lib v15 do lab", h.startswith(SO_SHA16), h.split()[0][:16] if h else "(ausente)")
    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    for chave, (nome, tam) in MODELOS.items():
        out = (adb.shell_root("ls -l {}/{}".format(mod_lab, nome)) or "").strip()
        partes = out.split()
        tamanho = int(partes[4]) if len(partes) > 4 and partes[4].isdigit() else -1
        chk("modelo lab " + chave, tamanho == tam, "{} B".format(tamanho))
    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    for pcm, sha16 in PCMS_ESPERADOS.items():
        h = (adb.shell_root("sha256sum {}/pcm/{}".format(artlab, pcm)) or "").strip()
        if not h or "No such" in h:
            h = (adb.shell_root("sha256sum {}/fixtures/{}".format(artlab, pcm)) or "").strip()
        if sha16:
            chk("pcm " + pcm, h.startswith(sha16), h.split()[0][:16] if h else "(ausente)")
        else:
            chk("pcm " + pcm, bool(h) and "No such" not in h, h.split()[0][:16] if h else "(ausente)")
    for wav in WAVS_ESPERADOS:
        h = (adb.shell_root("sha256sum {}/fixtures/{}".format(artlab, wav)) or "").strip()
        chk("fixture " + wav, bool(h) and "No such" not in h, h.split()[0][:16] if h else "(ausente)")
    t = adb.temperatura_bateria_c()
    chk("temperatura bateria <= {:.0f} C".format(TEMPERATURA_TETO_C), t <= TEMPERATURA_TETO_C, "{:.1f} C".format(t))
    term = termica_resumo(adb)
    skins = term.get("skin_c") or []
    chk("temperatura skin <= {:.0f} C".format(TEMPERATURA_TETO_C),
        all(s <= TEMPERATURA_TETO_C for s in skins),
        ", ".join("{:.1f}".format(s) for s in skins) if skins else "(sem skin)")
    chk("instrumentação do lab", PKG_TEST in adb.shell("pm list instrumentation"), PKG_TEST)
    livre = espaco_livre_gb(adb, "/data")
    chk("margem /data >= 1 GB", livre >= DATA_LIVRE_MIN_GB, "{:.2f} GB livres".format(livre))
    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    if falhas:
        print("\nPRE-CONDICOES FALHARAM: " + ", ".join(falhas))
        return 2
    print("\nPRE-CONDICOES OK")
    return 0


# ======================================================================
# Execução de célula
# ======================================================================
def _modelo_de_extras(extras: dict) -> str:
    return str(extras.get("modelo", "tiny"))


def rodar_celula(adb, cel: dict, forcar: bool = False) -> dict:
    run_id = cel["run_id"]
    cena = cel.get("cena", "SESSOES20")
    reps = cel.get("reps", 1)
    d = dir_celula(run_id)
    extras = dict(cel.get("extras", {}))
    timeout_ms = cel.get("timeout_ms", 300_000)

    info = {
        "run_id": run_id, "cena": cena, "reps_pedidas": reps,
        "extras": extras, "timeout_ms": timeout_ms,
        "comandos": [], "inicio": agora_iso(),
        "classe": CLASSE,
    }
    mantem_processo = cena in SEM_RESET
    if not mantem_processo:
        force_stop_lab(adb)
        time.sleep(2.0)
        info["dreno_pre"] = esperar_morte(adb)
    # Limpeza pré-célula no aparelho (T04): arquivos obsoletos de execução
    # anterior/orfã com o mesmo tag jamais podem mascarar FALHA como COMPLETA.
    try:
        adb.shell("run-as {} rm -f files/art-lab/t05/{}__* files/art-lab/{}__.jsonl".format(
            PKG_LAB, run_id, run_id))
    except Exception:
        pass

    # ---- sabotagem pré-célula (Blocos 3–4), com backup ----
    sabotagem = {}
    try:
        if cena == "NEGATIVO":
            chave = _modelo_de_extras(extras)
            bak = backup_modelo(adb, chave)
            sabotagem["backup"] = bak
            sabotagem["sabotagem"] = sabotar_modelo(adb, chave, str(extras.get("cenario", "M1")))
            ledger_append({"evento": "sabotagem_modelo", "run_id": run_id,
                           "backup_sha": bak.get("sha256", "")[:16],
                           "cenario": extras.get("cenario")})
        elif cena == "ESPACO":
            sabotagem["sabotagem"] = sabotar_escrita(adb, str(extras.get("modo", "DIR_SEM_PERMISSAO")),
                                                     str(extras.get("alvo", "lab-write-probe/t05-espaco")))
    except Exception as e:
        info["estado"] = "BLOQUEADO"
        info["erro"] = "sabotagem recusou: {}".format(str(e)[:300])
        info["fim"] = agora_iso()
        (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        ledger_append({"evento": "celula_fim", "run_id": run_id, "estado": "BLOQUEADO",
                       "erro": info["erro"]})
        return info
    info["sabotagem"] = sabotagem

    # Prompt T05 §B6: resfriar até temp_bateria ≤ 33 °C entre as duas
    # condições térmicas (T5-TERM-1 Vulkan e T5-TERM-2 CPU).
    temp_pre = resfriar(adb, tetoC=33.0 if cena == "TERMICA" else TEMPERATURA_TETO_C)
    info["temp_pre_c"] = temp_pre
    info["termica_pre"] = termica_resumo(adb)
    info["pss_pre_kib"] = pss_do_pacote(adb)
    info["meminfo_pre"] = meminfo_detalhe(adb)
    info["threads_fd_pre"] = threads_fd(adb)
    info["cache_pre"] = cache_files(adb)

    args = ["-e", "class", CLASSE,
            "-e", "runId", run_id,
            "-e", "cena", cena,
            "-e", "reps", str(reps),
            "-e", "timeoutMs", str(timeout_ms),
            "-e", "outdir", OUTDIR_REMOTO]
    for k, v in extras.items():
        if str(v) == "":
            continue  # `am instrument` desalinharia o componente com valor vazio
        args += ["-e", k, str(v)]
    cmd = "am instrument -w -r " + " ".join(args) + " " + PKG_TEST + "/" + RUNNER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)

    # Watchdog de inicialização (T04): o `am instrument` já travou sem spawnar
    # o teste. O Popen é observado: se o parcial da rep 1 não aparecer em
    # 240 s, mata-se o cliente, faz force-stop duplo (só nas cenas COM reset)
    # e tenta 1× de novo; nova trava = FALHOU.
    limite = timeout_ms * reps / 1000.0 + 420.0
    STARTUP_TETO_S = 240.0
    tag_r1 = "{}__{}__r1__parcial.json".format(run_id, cena)
    t0 = time.time()
    saida = ""
    rc = 0
    serie_termica = []
    for tentativa in (1, 2):
        t_tent = time.time()
        proc = subprocess.Popen(["adb", "-s", adb.serial, "shell", cmd],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        nasceu = False
        # Fase 1: o parcial da rep 1 prova que o teste despachou.
        while time.time() - t_tent < STARTUP_TETO_S:
            if proc.poll() is not None:
                break  # terminou cedo (erro rápido) — recolhe abaixo
            # Série térmica durante a espera (TERMICA e demais: 1 amostra/30 s).
            if cena == "TERMICA" and int(time.time() - t_tent) % 30 == 0:
                serie_termica.append({"t_s": round(time.time() - t0, 1),
                                      **termica_resumo(adb),
                                      **meminfo_detalhe(adb)})
                time.sleep(1.0)
            try:
                presente = adb.shell(
                    "run-as {} sh -c 'test -f {}/{} && echo SIM'".format(PKG_LAB, OUTDIR_LEITURA, tag_r1))
            except Exception:
                presente = ""
            if "SIM" in (presente or ""):
                nasceu = True
                break
            # Amostragem térmica periódica também fora da fase 1 (TERMICA longa).
            if cena == "TERMICA":
                time.sleep(10)
                serie_termica.append({"t_s": round(time.time() - t0, 1),
                                      **termica_resumo(adb),
                                      **meminfo_detalhe(adb)})
            else:
                time.sleep(10)
        if not nasceu and proc.poll() is None:
            proc.kill()
            try:
                out, _ = proc.communicate(timeout=60)
                saida = "TRAVAMENTO_NO_DESPACHO\n" + (out or b"").decode("utf-8", "replace")
            except Exception:
                saida = "TRAVAMENTO_NO_DESPACHO\n"
            rc = 125
        else:
            try:
                # TERMICA: fatiar a espera p/ série térmica a cada ~30 s.
                if cena == "TERMICA":
                    saida_b = b""
                    while proc.poll() is None and (time.time() - t0) < limite:
                        try:
                            out, _ = proc.communicate(timeout=30)
                            saida_b = (saida_b or b"") + (out or b"")
                            break
                        except subprocess.TimeoutExpired:
                            serie_termica.append({"t_s": round(time.time() - t0, 1),
                                                  **termica_resumo(adb),
                                                  **meminfo_detalhe(adb)})
                    else:
                        pass
                    if proc.poll() is None:
                        proc.kill()
                        out, _ = proc.communicate(timeout=60)
                        saida = "TIMEOUT_HOST\n" + (out or b"").decode("utf-8", "replace")
                        rc = 124
                    else:
                        saida = (saida_b or b"").decode("utf-8", "replace")
                        rc = proc.returncode
                else:
                    out, _ = proc.communicate(timeout=max(60.0, limite - (time.time() - t0)))
                    saida = (out or b"").decode("utf-8", "replace")
                    rc = proc.returncode
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate(timeout=60)
                saida = "TIMEOUT_HOST\n" + (out or b"").decode("utf-8", "replace")
                rc = 124
        info.setdefault("tentativas", []).append({"n": tentativa, "rc": rc})
        if tentativa == 2 or ("failed to attach" not in saida and rc != 125):
            break
        print("     despacho travou/attach falhou; limpando e repetindo uma vez")
        if not mantem_processo:
            force_stop_lab(adb)
        time.sleep(5.0)
        try:
            subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"],
                           capture_output=True, timeout=60)
        except Exception:
            pass
    info["duracao_s"] = round(time.time() - t0, 1)
    info["rc"] = rc
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")
    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -v threadtime WhisperActivity:I WhisperLabSeams:I T05ROB:I *:S"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_bytes(lp.stdout or b"")
        # VACINA T05 (m1 "Process crashed" com logcat.txt vazio): o filtro acima
        # esconde a morte do processo (ActivityManager) e o stack (AndroidRuntime).
        # Cauda sem filtro, sempre (barata), antes do -c.
        lf = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -v threadtime -t 600"],
                            capture_output=True, timeout=180)
        (d / "logcat-full.txt").write_bytes(lf.stdout or b"")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"],
                       capture_output=True, timeout=60)
    except Exception:
        pass
    if serie_termica:
        (d / "serie_termica_host.json").write_text(
            json.dumps(serie_termica, ensure_ascii=False, indent=2), encoding="utf-8")
        info["serie_termica_n"] = len(serie_termica)
    info["termica_pos"] = termica_resumo(adb)
    info["temp_pos_c"] = info["termica_pos"].get("bateria_c", -1)
    info["pss_pos_kib"] = pss_do_pacote(adb)
    info["meminfo_pos"] = meminfo_detalhe(adb)
    info["threads_fd_pos"] = threads_fd(adb)
    info["cache_pos"] = cache_files(adb)

    # VACINA T05 (m1-arq-cpu): NEGATIVO sem JSON final = possível ANR/trava de UI
    # ou tombstone — capturar a prova ANTES do force-stop da próxima célula.
    if cena == "NEGATIVO":
        try:
            partes = []
            am = subprocess.run(["adb", "-s", adb.serial, "shell",
                                 "dumpsys activity activities"],
                                capture_output=True, timeout=120)
            txt = (am.stdout or b"").decode("utf-8", "replace")
            for rx in ("ANR", "ApplicationNotResponding", "mFocusedApp", "mResumedActivity",
                       "WaitingDecision", "appNotResponding"):
                for m in re.finditer(r".{0,80}" + rx + r".{0,200}", txt):
                    partes.append(m.group(0).strip())
                    if len(partes) > 25:
                        break
            partes.append("---FocusedWindow---")
            fw = subprocess.run(["adb", "-s", adb.serial, "shell",
                                 "dumpsys window | grep -m3 -i focused"],
                                capture_output=True, timeout=60)
            partes.append((fw.stdout or b"").decode("utf-8", "replace").strip())
            partes.append("---Tombstones---")
            tb = subprocess.run(["adb", "-s", adb.serial, "shell",
                                 "su -c 'ls -lt /data/tombstones 2>/dev/null | head -8'"],
                                capture_output=True, timeout=60)
            partes.append((tb.stdout or b"").decode("utf-8", "replace").strip())
            partes.append("---CrashBuffer---")
            cb = subprocess.run(["adb", "-s", adb.serial, "shell",
                                 "logcat -d -b crash -t 60 2>/dev/null"],
                                capture_output=True, timeout=60)
            partes.append((cb.stdout or b"").decode("utf-8", "replace").strip()[:4000])
            (d / "anr-crash.txt").write_text("\n".join(partes), encoding="utf-8", errors="replace")
            info["anr_crash_capturado"] = True
        except Exception as e:
            info["anr_crash_erro"] = str(e)[:150]

    # ---- restauração pós-célula (Blocos 3–4): modelo SHA + permissões ----
    try:
        if cena == "NEGATIVO":
            chave = _modelo_de_extras(extras)
            res = restaurar_modelo(adb, chave, (sabotagem.get("backup") or {}).get("sha256", ""))
            info["restauracao_modelo"] = res
            ledger_append({"evento": "restaura_modelo", "run_id": run_id,
                           "confere": res.get("confere")})
            if not res.get("confere"):
                info["restauracao_falhou"] = True
        elif cena == "ESPACO":
            info["restauracao_escrita"] = restaurar_escrita(
                adb, str(extras.get("alvo", "lab-write-probe/t05-espaco")))
    except Exception as e:
        info["restauracao_erro"] = str(e)[:200]

    coletados = 0
    for r in range(1, reps + 1):
        tag = "{}__{}__r{}".format(run_id, cena, r)
        for sufixo in (".json", "__parcial.json", "__amostras.jsonl"):
            txt = adb.pull_texto("{}/{}{}".format(OUTDIR_LEITURA, tag, sufixo), timeout=300)
            if txt is None:
                if sufixo == ".json":
                    info.setdefault("json_ausente", []).append(tag)
                continue
            (d / (tag + sufixo)).write_text(txt, encoding="utf-8")
            if sufixo == ".json":
                coletados += 1
        # JSONs por passo (TRANSICAO): <tag>__passo<NN>.json
        if cena == "TRANSICAO":
            for n in range(1, 13):
                tp = "{}__passo{}.json".format(tag, n)
                txt = adb.pull_texto("{}/{}".format(OUTDIR_LEITURA, tp), timeout=120)
                if txt:
                    (d / tp).write_text(txt, encoding="utf-8")
        jl = adb.pull_texto("files/art-lab/{}.jsonl".format(tag), timeout=600)
        if jl:
            (d / (tag + ".jsonl")).write_text(jl, encoding="utf-8")
        else:
            info.setdefault("jsonl_ausente", []).append(tag)
    info["reps_coletadas"] = coletados
    info["fim"] = agora_iso()
    if coletados >= reps:
        info["estado"] = "COMPLETA"
    elif coletados > 0:
        info["estado"] = "PARCIAL"
    else:
        info["estado"] = "FALHOU"
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def carregar_specs() -> list[dict]:
    specs = []
    for p in sorted(SCRIPTS.glob("spec-t05-*.json")):
        try:
            dados = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print("spec inválido {}: {}".format(p.name, e))
            continue
        celulas = dados if isinstance(dados, list) else dados.get("celulas", [])
        for c in celulas:
            c["_spec"] = p.name
        specs.extend(celulas)
    return specs


def cmd_celulas(adb, somente=None, forcar=False) -> int:
    specs = carregar_specs()
    if somente:
        specs = [c for c in specs if c["run_id"] in somente]
    if not specs:
        print("nenhuma célula nos specs")
        return 2
    feitas = celulas_concluidas()
    rc = 0
    for cel in specs:
        rid = cel["run_id"]
        if rid in feitas and not forcar:
            print("[{}] já {} — pulando".format(rid, feitas[rid].get("estado")))
            continue
        print("[{}] cena={} extras={} reps={}".format(
            rid, cel.get("cena"), cel.get("extras"), cel.get("reps")))
        try:
            info = rodar_celula(adb, cel, forcar=forcar)
        except Exception as e:
            print("  ERRO host: {}".format(str(e)[:300]))
            ledger_append({"evento": "celula_fim", "run_id": rid, "estado": "FALHOU",
                           "erro": str(e)[:300]})
            rc = 2
            continue
        print("  -> {} em {:.0f}s (rc={})".format(info.get("estado"), info.get("duracao_s", 0), info.get("rc")))
        ledger_append({"evento": "celula_fim", "run_id": rid, "estado": info.get("estado"),
                       "duracao_s": info.get("duracao_s"), "rc": info.get("rc"),
                       "spec": cel.get("_spec")})
        if info.get("estado") == "FALHOU":
            rc = 2
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prevoo")
    p_cel = sub.add_parser("celulas")
    p_cel.add_argument("--somente", nargs="*", default=None)
    p_cel.add_argument("--forcar", action="store_true")
    sub.add_parser("analisar")
    a = ap.parse_args()
    adb = Adb(a.serial)
    if a.cmd == "prevoo":
        return cmd_prevoo(adb)
    if a.cmd == "celulas":
        return cmd_celulas(adb, somente=a.somente, forcar=a.forcar)
    if a.cmd == "analisar":
        import runpy
        runpy.run_path(str(SCRIPTS / "t05_analisar.py"), run_name="__main__")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
