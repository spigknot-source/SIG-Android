#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T03 — DRIVER DE HOST da bateria de integridade do texto (Whisper.cpp).

Subcomandos:
  prevoo      pré-voo T03 (aparelho, bateria>=50%, temp<38C, SHA .so v15,
              pacotes, modelos, fixtures F-PAR-A/B, F-CURTO, F-LIVE-C1)
  provisionar verifica/provisiona c1_75s.pcm + /sdcard/Download/sig-test-t03
  matriz      grava os specs da bateria em scripts/spec-t03-*.json
  celulas     executa cenários (retomável por ledger), com poll de dump-req
              em background (uiautomator via adb) e coleta de evidências
  p03         sonda de produção no launcher (somente leitura/UI; sem wipe)
  analisar    oráculo das 6 fontes -> CSV + MD gerados (nunca à mão)

Regras de segurança (prompt T03 §0, valem do início ao fim):
 * NUNCA adb uninstall / pm clear / connectedAndroidTest contra o launcher.
 * Só instrumenta br.gov.sp.pcsp.whisperlab / .test; só `adb install -r` no .test.
 * Zero edição de produção; zero commit/push.
 * Evidências só em evidencias/T03/ (+ manifesto próprio).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

# ------------------------------------------------------------- constantes
REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
SCRIPTS = CAMPANHA / "scripts"
EVID = CAMPANHA / "evidencias" / "T03"
CELULAS_DIR = EVID / "celulas"
BENCH_DIR = CAMPANHA / "benchmarks"
FIXTURES_LOCAL = Path(r"C:\Temp\sig-whisper-testes\fixtures")
LIVE_LOCAL = Path(r"C:\Temp\sig-live-fixtures")
LOGS = Path(r"C:\Temp\sig-whisper-testes\logs")
LEDGER = EVID / "t03_ledger.jsonl"

PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
SERIAL_PADRAO = "100.114.88.45:5555"

CLASSE = "br.gov.sp.pcsp.launcher.T03TextIntegrityTest"
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
OUTDIR_REMOTO = "art-lab/t03"
OUTDIR_LEITURA = "files/art-lab/t03"

SO_V15 = {
    "libc++_shared.so": "3edb4b72df708f9296f784ff13eb26feb08b1ad22d0dc3ad508bce9054905291",
    "libomp.so": "8d9fb977184d7a4bffd85cdd6ebb07db06a451dac6e425b47ec8ecd8d35c3a7c",
    "libsig_whisper.so": "e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723",
}
MODELOS = {
    "tiny": ("ggml-tiny.bin", 77_691_713),
    "base": ("ggml-base.bin", 147_951_465),
    "small": ("ggml-small.bin", 487_601_967),
}
FIXTURES_ARQ = {
    "F-CURTO": ("F-CURTO.wav", "a2e0a081f7701c466e7eec60b7a283acac4cd9903b2be66f1310ec9e6866ecbc"),
    "F-PAR-A": ("F-PAR-A.wav", "925ff6abe366907ac672fe6400ac5bd120583739991010bb378f395e505fef79"),
    "F-PAR-B": ("F-PAR-B.wav", "1fae0e3bdb8b17831b92977ac79ec3bffc76ec9dabb44fb673b72b0a39f02eb2"),
    "F-SILENCIO": ("F-SILENCIO.wav", "6d7aff9c2f1307f5be24020e86f12ab417fd61dea547bc0a127f705670e13507"),
}
# F-LIVE-C1 = c1 da campanha microfones (75 s fala contínua).
C1_WAV = "c1_fala_continua_75s.wav"
C1_PCM = "c1_75s.pcm"
C1_PCM_SHA16 = "92f51b9149e29d82"
MARCADORES = {
    "F-CURTO": "alfasete",
    "F-PAR-A": "bravotres",
    "F-PAR-B": "deltacinco",
    "F-LONGO": "charlienove",
    "F-SILENCIO": "",
}
# Frase distintiva da F-LIVE-C1 normalizada (ver normalizar() do T01).
MARCADOR_C1 = "colisaotras eira"
BACKEND_LABEL = {0: "CPU", 1: "GPU (Vulkan)", 2: "GPU (OpenCL)"}
BATERIA_MIN = 50
TEMPERATURA_TETO_C = 38.0
RODADA = "T03"


class HarnessAbort(RuntimeError):
    """Erro que cancela a rodada: instalação/build falho, pré-condição violada."""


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
sha256_arquivo = T01.sha256_arquivo
normalizar = T01.normalizar


# ------------------------------------------------------------------ base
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
    t = adb.temperatura_bateria_c()
    inicio = time.time()
    while t > tetoC and (time.time() - inicio) < tetoMin * 60:
        print("    resfriando... {:.1f} C > {:.1f} C".format(t, tetoC))
        time.sleep(20)
        t = adb.temperatura_bateria_c()
    return t


def termica_resumo(adb) -> dict:
    import re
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
    import re
    out = adb.shell("dumpsys meminfo {}".format(PKG_LAB))
    m = re.search(r"TOTAL PSS:\s*(\d+)", out)
    return int(m.group(1)) if m else -1


def force_stop_lab(adb) -> None:
    adb.shell("am force-stop " + PKG_LAB)


def ghosts_clean(adb) -> None:
    """Limpa restos de smoke/debug do sandbox T03 (dump-req/ack, ouvindo)."""
    adb.shell("su -c 'rm -rf /data/data/{}/files/art-lab/t03/dump-req "
              "/data/data/{}/files/art-lab/t03/dump-ack "
              "/data/data/{}/files/art-lab/t03/ouvindo'".format(PKG_LAB, PKG_LAB, PKG_LAB))


# ======================================================================
# Subcomando: prevoo
# ======================================================================
def cmd_prevoo(adb) -> int:
    falhas = []
    linhas = []

    def chk(rotulo, ok, detalhe=""):
        linhas.append("{:46s} {}".format(rotulo, "OK " + detalhe if ok else "FALHA " + detalhe))
        print(linhas[-1])
        if not ok:
            falhas.append(rotulo)

    modelo = adb.shell("getprop ro.product.model").strip()
    build = adb.shell("getprop ro.build.display.id").strip()
    chk("aparelho PJA110", modelo == "PJA110", "{} / {}".format(modelo, build))
    chk("serial fixado", adb.serial == SERIAL_PADRAO, adb.serial)

    bat = adb.shell("dumpsys battery")
    import re
    nivel = re.search(r"level:\s*(\d+)", bat)
    pct = int(nivel.group(1)) if nivel else -1
    chk("bateria >= {}%".format(BATERIA_MIN), pct >= BATERIA_MIN, "{}%".format(pct))

    for pkg in (PKG_LAB, PKG_TEST):
        out = adb.shell("pm path " + pkg).strip()
        chk("pacote " + pkg, out.startswith("package:"), out.splitlines()[0] if out else "(ausente)")
    prod = adb.shell("pm path " + PKG_PROD).strip()
    chk("launcher presente (não tocado)", prod.startswith("package:"),
        prod.splitlines()[0] if prod else "(ausente)")

    lib = "/data/data/{}/files/whisperlab-libs/libsig_whisper.so".format(PKG_LAB)
    h = (adb.shell_root("sha256sum " + lib) or "").strip()
    chk("lib v15 do lab", h.startswith(SO_V15["libsig_whisper.so"]),
        h.split()[0][:16] if h else "(ausente)")

    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    for chave, (nome, tam) in MODELOS.items():
        out = (adb.shell_root("ls -l {}/{}".format(mod_lab, nome)) or "").strip()
        partes = out.split()
        tamanho = int(partes[4]) if len(partes) > 4 and partes[4].isdigit() else -1
        chk("modelo lab " + chave, tamanho == tam, "{} B".format(tamanho))

    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    for chave, (nome, sha) in FIXTURES_ARQ.items():
        h = (adb.shell_root("sha256sum {}/fixtures/{}".format(artlab, nome)) or "").strip()
        chk("fixture " + nome, h.startswith(sha), h.split()[0][:16] if h else "(ausente)")
    h = (adb.shell_root("sha256sum {}/pcm/{}".format(artlab, C1_PCM)) or "").strip()
    chk("pcm F-LIVE-C1 (c1_75s.pcm)", h.startswith(C1_PCM_SHA16),
        h.split()[0][:16] if h else "(ausente)")

    t = adb.temperatura_bateria_c()
    chk("tela acordada", adb.executor_ligado())
    chk("temperatura bateria <= {:.0f} C".format(TEMPERATURA_TETO_C), t <= TEMPERATURA_TETO_C,
        "{:.1f} C".format(t))
    term = termica_resumo(adb)
    skins = term.get("skin_c") or []
    chk("temperatura skin <= {:.0f} C".format(TEMPERATURA_TETO_C),
        all(s <= TEMPERATURA_TETO_C for s in skins),
        ", ".join("{:.1f}".format(s) for s in skins) if skins else "(sem skin)")
    livre = adb.shell("df -h /storage/emulated | tail -1").strip()
    chk("armazenamento", bool(livre), livre)

    out = adb.shell("pm list instrumentation")
    chk("instrumentação do lab", PKG_TEST in out, PKG_TEST)

    d = EVID / "00-prevoo"
    d.mkdir(parents=True, exist_ok=True)
    (d / "00-checagem-pre-condicoes.txt").write_text("\n".join(linhas), encoding="utf-8")
    (d / "01-bateria-termica.txt").write_text(
        bat + "\n\n" + json.dumps(term, ensure_ascii=False, indent=2), encoding="utf-8")
    (d / "git-status.txt").write_text(
        subprocess.run(["git", "status", "--porcelain"], capture_output=True, cwd=str(REPO)
                       ).stdout.decode("utf-8", "replace"), encoding="utf-8")
    (d / "git-head.txt").write_text(
        subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, cwd=str(REPO)
                       ).stdout.decode("utf-8", "replace"), encoding="utf-8")
    if falhas:
        print("\nPRE-CONDICOES FALHARAM: " + ", ".join(falhas))
        return 2
    print("\nPRE-CONDICOES OK")
    return 0


# ======================================================================
# Subcomando: provisionar (verifica; só provisiona o que falta)
# ======================================================================
def cmd_provisionar(adb) -> int:
    ok = True
    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    h = (adb.shell_root("sha256sum {}/pcm/{}".format(artlab, C1_PCM)) or "").strip()
    if h.startswith(C1_PCM_SHA16):
        print("c1_75s.pcm OK no sandbox ({})".format(h.split()[0][:16]))
    else:
        src = LIVE_LOCAL / C1_PCM
        if not src.is_file():
            print("FALTA {} no host".format(src))
            return 2
        print("provisionando c1_75s.pcm ({} B)...".format(src.stat().st_size))
        adb.push(src, "/sdcard/c1_75s.pcm")
        adb.shell("su -c 'cp /sdcard/c1_75s.pcm {}/pcm/{} && "
                  "chown $(stat -c %u /data/data/{}/files) "
                  "{}/pcm/{} && chmod 600 {}/pcm/{}'".format(
                      artlab, C1_PCM, PKG_LAB, artlab, C1_PCM, artlab, C1_PCM))
        h = (adb.shell_root("sha256sum {}/pcm/{}".format(artlab, C1_PCM)) or "").strip()
        if not h.startswith(C1_PCM_SHA16):
            print("FALHA ao provisionar c1_75s.pcm")
            return 2
        print("c1_75s.pcm provisionado OK")
    for nome in ("F-PAR-A.wav", "F-PAR-B.wav"):
        out = adb.shell("ls -l /sdcard/Download/sig-test-t03/{}".format(nome)).strip()
        if nome in out:
            print("{} OK em sig-test-t03".format(nome))
        else:
            print("provisionando {} em sig-test-t03...".format(nome))
            adb.shell("cp /sdcard/Download/sig-testes/{} /sdcard/Download/sig-test-t03/".format(nome))
            out = adb.shell("ls -l /sdcard/Download/sig-test-t03/{}".format(nome)).strip()
            if nome not in out:
                print("FALHA ao provisionar {}".format(nome))
                ok = False
    return 0 if ok else 2


# ======================================================================
# Poll de dump-req em background (uiautomator via adb — o runner pede,
# o host executa; ver DBGDX: `uiautomator dump` só funciona via adb)
# ======================================================================
class DumpPoller(threading.Thread):
    """Atende `dump-req` do runner: uiautomator via adb + VERIFICAÇÃO.

    Regras aprendidas nesta rodada (medidas):
     * req/ack de células antigas no sandbox faziam o poller dumpar a janela
       corrente para o pedido errado (dumps de 72 KB = `com.android.documentsui`,
       o picker SAF ainda aberto; 15 KB = launcher) — o dump agora só é aceito
       se contiver o pacote do lab E o nó `live_transcript_text`;
     * o runner espera o `.ack` por 25 s, então o poller precisa ser rápido
       (poll 1 s) e repetir o dump até 3× em vez de enfileirar tudo;
     * o `.ack` carrega o RESULTADO (`{"ok":bool,"pkg":...}`), não só a
       existência — o analisador distingue "dump fora de processo OK" de
       "instrumento não alcançou" (limitação declarada, não defeito).
    """

    def __init__(self, adb, destino: Path, tag_prefixo: str = ""):
        super().__init__(daemon=True)
        self.adb = adb
        self.destino = destino
        self.destino.mkdir(parents=True, exist_ok=True)
        self.tag_prefixo = tag_prefixo
        self.processados: set[str] = set()
        self.parar = threading.Event()
        self.ndumps = 0
        self.falhas = 0

    def _janela_atual(self) -> str:
        try:
            out = self.adb.shell("dumpsys window")
            import re
            m = re.search(r"mCurrentFocus=Window\{\S+ \S+ ([^/\s]+)/(\S+)\}", out)
            return (m.group(1) + "/" + m.group(2)) if m else ""
        except Exception:
            return ""

    def run(self):
        adb = self.adb
        # `uiautomator dump` FALHA em silêncio se o diretório não existir (foi o
        # que zerou a coleta quando o sandbox foi limpo): garante a cada ciclo.
        while not self.parar.is_set():
            try:
                adb.shell("mkdir -p /sdcard/t03-dumps")
                break
            except Exception:
                self.parar.wait(1.0)
        while not self.parar.is_set():
            try:
                ls = adb.shell("run-as {} ls files/art-lab/t03/dump-req 2>&1".format(PKG_LAB))
                nomes = [n.strip() for n in (ls or "").splitlines()
                         if n.strip().endswith(".req")]
                for nome in nomes:
                    base = nome[:-4]
                    if base in self.processados:
                        continue
                    if self.tag_prefixo and not base.startswith(self.tag_prefixo):
                        # pedido de OUTRA célula: não consumir (evita dump errado)
                        continue
                    xml = base + ".xml"
                    ok, pkg = False, ""
                    for _ in range(3):
                        pkg = self._janela_atual()
                        r = subprocess.run(
                            ["adb", "-s", adb.serial, "shell",
                             "uiautomator dump /sdcard/t03-dumps/{}".format(xml)],
                            capture_output=True, timeout=60)
                        if r.returncode != 0:
                            time.sleep(0.5)
                            continue
                        g = subprocess.run(
                            ["adb", "-s", adb.serial, "shell",
                             "grep -c live_transcript_text /sdcard/t03-dumps/{}".format(xml)],
                            capture_output=True, timeout=30)
                        try:
                            n = int((g.stdout or b"").decode("utf-8", "replace").strip().split()[0])
                        except Exception:
                            n = 0
                        if n > 0:
                            p = subprocess.run(
                                ["adb", "-s", adb.serial, "pull",
                                 "/sdcard/t03-dumps/{}".format(xml),
                                 str(self.destino / xml)],
                                capture_output=True, timeout=60)
                            ok = p.returncode == 0 and (self.destino / xml).is_file()
                            break
                        time.sleep(0.5)
                    if ok:
                        self.ndumps += 1
                    else:
                        self.falhas += 1
                    # ACK por STDIN (`cat >`): aninhar `sh -c 'echo >'` dentro do
                    # `run-as` quebra as aspas e o ack nunca é escrito (medido).
                    ack = "ok={} pkg={} xml={}".format(1 if ok else 0, pkg or "-", xml)
                    subprocess.run(
                        ["adb", "-s", adb.serial, "shell",
                         "run-as {} sh -c 'cat > files/art-lab/t03/dump-ack/{}.ack'".format(
                             PKG_LAB, base)],
                        input=ack.encode("utf-8"), capture_output=True, timeout=30)
                    self.processados.add(base)
            except Exception:
                pass
            self.parar.wait(1.0)


# ======================================================================
# Execução de célula
# ======================================================================
def rodar_celula(adb, cel: dict, forcar: bool = False) -> dict:
    run_id = cel["run_id"]
    cenario = cel["cenario"]
    reps = cel.get("reps", 3)
    d = dir_celula(run_id)
    dumps_dir = d / "dumps"
    extras = dict(cel.get("extras", {}))
    timeout_ms = cel.get("timeout_ms", 600_000)
    frio = cel.get("cold", True)
    matar = cel.get("matar")  # {"apos_ouvindo_s": N} — S07A fase 1

    info = {
        "run_id": run_id, "cenario": cenario, "reps_pedidas": reps,
        "extras": extras, "timeout_ms": timeout_ms, "cold": frio,
        "comandos": [], "inicio": agora_iso(),
    }
    if not adb.executor_ligado():
        info["aviso"] = "tela nao acordou; ColorOS pode congelar o processo"

    force_stop_lab(adb)
    time.sleep(2.0)
    # Pedidos de dump/ack de células ANTERIORES não podem ser atendidos com a
    # janela desta célula (foi o que produziu dumps do picker/launcher).
    ghosts_clean(adb)
    temp_pre = resfriar(adb)
    info["temp_pre_c"] = temp_pre
    info["termica_pre"] = termica_resumo(adb)

    args = ["-e", "class", CLASSE,
            "-e", "runId", run_id,
            "-e", "cenario", cenario,
            "-e", "reps", str(reps),
            "-e", "timeoutMs", str(timeout_ms),
            "-e", "outdir", OUTDIR_REMOTO]
    for k, v in extras.items():
        args += ["-e", k, str(v)]
    cmd = "am instrument -w -r " + " ".join(args) + " " + PKG_TEST + "/" + RUNNER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)

    poller = DumpPoller(adb, dumps_dir, tag_prefixo=run_id + "__")
    poller.start()

    limite = (timeout_ms * reps) / 1000.0 + 300.0
    t0 = time.time()
    saida = ""
    rc = 0
    try:
        if matar:
            # S07A1: inicia sem esperar, mata o processo no meio do job.
            pr = subprocess.Popen(["adb", "-s", adb.serial, "shell", cmd],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            # Espera o marcador `ouvindo` do runner (determinístico).
            t_marc = time.time()
            ouviu = False
            while time.time() - t_marc < 120:
                ls = adb.shell("run-as {} ls files/art-lab/t03/ouvindo 2>&1".format(PKG_LAB))
                if run_id in (ls or ""):
                    ouviu = True
                    break
                if pr.poll() is not None:
                    break
                time.sleep(2)
            info["ouvindo_detectado"] = ouviu
            time.sleep(matar.get("apos_ouvindo_s", 8))
            pid = ""
            try:
                p = subprocess.run(["adb", "-s", adb.serial, "shell",
                                    "pidof {}".format(PKG_LAB)],
                                   capture_output=True, timeout=30)
                pid = p.stdout.decode("utf-8", "replace").strip().split()[0]
            except Exception as e:
                info["pid_erro"] = str(e)[:200]
            info["pid_morto"] = pid
            if pid:
                subprocess.run(["adb", "-s", adb.serial, "shell",
                                "su -c 'kill -9 {}'".format(pid)],
                               capture_output=True, timeout=30)
                info["kill_9"] = True
            try:
                resto, _ = pr.communicate(timeout=60)
                saida = resto.decode("utf-8", "replace")
                rc = pr.returncode
            except subprocess.TimeoutExpired:
                pr.kill()
                saida = "TIMEOUT_HOST (processo ja devia estar morto)"
                rc = 124
            info["duracao_s"] = round(time.time() - t0, 1)
        else:
            for tentativa in (1, 2):
                try:
                    pr = subprocess.run(["adb", "-s", adb.serial, "shell", cmd],
                                        capture_output=True, timeout=limite)
                    saida = (pr.stdout + pr.stderr).decode("utf-8", "replace")
                    rc = pr.returncode
                except subprocess.TimeoutExpired as e:
                    saida = "TIMEOUT_HOST\n" + (e.stdout or b"").decode("utf-8", "replace")
                    rc = 124
                info.setdefault("tentativas", []).append({"n": tentativa, "rc": rc})
                if tentativa == 2 or "failed to attach" not in saida:
                    break
                print("     attach falhou; repetindo a célula uma vez")
                force_stop_lab(adb)
                time.sleep(5.0)
            info["duracao_s"] = round(time.time() - t0, 1)
    finally:
        poller.parar.set()
        poller.join(timeout=10)
        info["dumps_host"] = poller.ndumps
    info["rc"] = rc
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")

    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -s T03TEXT:I WhisperLab:I WhisperActivity:I"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_text(lp.stdout.decode("utf-8", "replace"),
                                      encoding="utf-8", errors="replace")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"],
                       capture_output=True, timeout=60)
    except Exception:
        pass

    # Coleta: JSON final + parcial + amostras + JSONL + screenshots por tag.
    coletados = 0
    promovidos = 0
    for r in range(1, reps + 1):
        tag = "{}__{}__r{}".format(run_id, cenario, r)
        for sufixo in (".json", "__parcial.json", "__amostras.jsonl"):
            txt = adb.pull_texto("{}/{}{}".format(OUTDIR_LEITURA, tag, sufixo), timeout=300)
            if txt is None:
                if sufixo == ".json":
                    info.setdefault("json_ausente", []).append(tag)
                continue
            (d / (tag + sufixo)).write_text(txt, encoding="utf-8")
            if sufixo == ".json":
                coletados += 1
        # S07A1: o processo MORTO nunca grava o final; o parcial (registro
        # escrito antes da morte) É a evidência — promove cópia documentada
        # para o analisador, sem reescrever o parcial original.
        if matar and tag in info.get("json_ausente", []):
            pj = d / (tag + "__parcial.json")
            if pj.is_file():
                try:
                    pj_reg = json.loads(pj.read_text(encoding="utf-8"))
                    pj_reg["promovido_de_parcial"] = True
                    (d / (tag + ".json")).write_text(
                        json.dumps(pj_reg, ensure_ascii=False, indent=2), encoding="utf-8")
                    info["json_ausente"].remove(tag)
                    promovidos += 1
                    coletados += 1
                except Exception as e:
                    info.setdefault("promocao_erro", []).append(str(e)[:200])
        jl = adb.pull_texto("files/art-lab/{}.jsonl".format(tag), timeout=600)
        if jl:
            (d / (tag + ".jsonl")).write_text(jl, encoding="utf-8")
    info["parciais_promovidos"] = promovidos
    # Evidências de tela/árvore desta célula (prefixo run_id): PNG + a11y.xml.
    try:
        ls = adb.shell("run-as {} ls files/art-lab/t03/evid 2>&1".format(PKG_LAB))
        for n in (ls or "").splitlines():
            n = n.strip()
            if not n.startswith(run_id):
                continue
            if not (n.endswith(".png") or n.endswith(".a11y.xml")):
                continue
            out = d / "evid"
            out.mkdir(exist_ok=True)
            if (out / n).is_file():
                continue
            p = subprocess.run(["adb", "-s", adb.serial, "exec-out",
                                "run-as", PKG_LAB, "cat", "files/art-lab/t03/evid/" + n],
                               capture_output=True, timeout=120)
            if n.endswith(".png"):
                if p.returncode == 0 and p.stdout[:8].startswith(b"\x89PNG\r\n\x1a\n"):
                    (out / n).write_bytes(p.stdout)
                    info.setdefault("screenshots", []).append(n)
            else:
                txt = p.stdout.decode("utf-8", "replace")
                if p.returncode == 0 and txt.lstrip().startswith("<?xml"):
                    (out / n).write_text(txt, encoding="utf-8")
                    info.setdefault("a11y_trees", []).append(n)
    except Exception as e:
        info["screenshots_erro"] = str(e)[:200]
    info["a11y_host"] = len(info.get("a11y_trees", []))

    info["temp_pos_c"] = adb.temperatura_bateria_c()
    info["termica_pos"] = termica_resumo(adb)
    info["pss_pacote_kib"] = pss_do_pacote(adb)
    info["reps_coletadas"] = coletados
    info["fim"] = agora_iso()
    if coletados < reps:
        info["falha_coleta"] = True
    if rc == 124:
        estado = "TIMEOUT"
    elif info.get("falha_coleta"):
        estado = "PARCIAL"
    elif rc != 0 and not matar:
        estado = "FALHOU"
    elif matar:
        # S07A1: o processo MORTO é o resultado esperado; o parcial prova.
        estado = "COMPLETA" if coletados >= 1 else "FALHOU"
    else:
        estado = "COMPLETA"
    info["estado"] = estado
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger_append({"evento": "celula_fim", "run_id": run_id, "cenario": cenario,
                   "estado": estado, "rc": rc,
                   "reps_coletadas": coletados, "reps_pedidas": reps,
                   "duracao_s": info.get("duracao_s", 0),
                   "temp_pre_c": temp_pre, "temp_pos_c": info["temp_pos_c"]})
    print("     reps={} rc={} {:.0f}s temp={}/{} dumps={} estado={}".format(
        coletados, rc, info.get("duracao_s", 0), info.get("temp_pre_c"),
        info.get("temp_pos_c"), info.get("dumps_host", 0), estado))
    return info


def executar_lista(adb, celulas, somente=None, forcar=False) -> int:
    feito = {} if forcar else celulas_concluidas()
    pendentes = []
    for c in celulas:
        if somente and c["run_id"] not in somente:
            continue
        if c["run_id"] in feito:
            print("  == {} já concluída ({}) — pulando (use --forcar para repetir)".format(
                c["run_id"], feito[c["run_id"]].get("estado")))
            continue
        pendentes.append(c)

    print("\n{} células no spec; {} pendentes; {} já feitas".format(
        len(celulas), len(pendentes), len(celulas) - len(pendentes)))
    infos = []
    for c in pendentes:
        try:
            infos.append(rodar_celula(adb, c, forcar=forcar))
        except HarnessAbort:
            raise
        except Exception as e:
            print("  !! falha operacional em {}: {}".format(c["run_id"], e))
            infos.append({"run_id": c["run_id"], "erro": str(e)})
            ledger_append({"evento": "celula_fim", "run_id": c["run_id"],
                           "estado": "FALHOU", "erro": str(e)[:400]})

    saida = EVID / "t03_execucao.json"
    anterior = []
    if saida.is_file():
        try:
            anterior = json.loads(saida.read_text(encoding="utf-8"))
        except Exception:
            anterior = []
    saida.write_text(json.dumps(anterior + infos, ensure_ascii=False, indent=2), encoding="utf-8")
    problemas = [i["run_id"] for i in infos if i.get("falha_coleta") or i.get("rc") not in (0, None)]
    print("\nexecucao: {} celulas nesta chamada; com problema: {}".format(len(infos), problemas or "nenhuma"))
    return 0


# ======================================================================
# Specs da bateria T03
# ======================================================================
def spec_todas() -> list[dict]:
    T = "timeout_ms"
    return [
        # Bloco 1 — sequências e trocas (rota arquivo)
        {"run_id": "s01", "cenario": "S01", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny", "modelB": "tiny",
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav"}},
        {"run_id": "s02", "cenario": "S02", "reps": 3, T: 900_000,
         "extras": {"modelA": "tiny", "modelB": "small",
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav",
                    "backendA": 0, "backendB": 1,
                    "langA": "pt", "langB": "pt", "langC": "auto"}},
        {"run_id": "s03", "cenario": "S03", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny",
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav"}},
        {"run_id": "s04", "cenario": "S04", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny",
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav"}},
        # Bloco 2 — cancelamento, ciclo de vida, morte de processo
        {"run_id": "s05", "cenario": "S05", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny", "stopMs": 1200,
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav",
                    "fixtureC": "F-CURTO.wav"}},
        {"run_id": "s06a", "cenario": "S06A", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny",
                    "fixtureA": "F-PAR-A.wav", "fixtureB": "F-PAR-B.wav"}},
        {"run_id": "s06b", "cenario": "S06B", "reps": 3, T: 900_000,
         "extras": {"modelA": "small", "pcm": "F-CURTO.pcm", "bgMs": 5000}},
        {"run_id": "s07a1", "cenario": "S07A1", "reps": 1, T: 300_000,
         "extras": {"modelA": "small", "pcm": "F-CURTO.pcm", "holdMs": 90000},
         "matar": {"apos_ouvindo_s": 8}},
        {"run_id": "s07a2", "cenario": "S07A2", "reps": 3, T: 600_000,
         "extras": {"modelA": "small"}},
        {"run_id": "s07b1", "cenario": "S07B1", "reps": 3, T: 600_000,
         "extras": {"modelA": "tiny", "fixtureA": "F-PAR-A.wav"}},
        {"run_id": "s07b2", "cenario": "S07B2", "reps": 3, T: 300_000,
         "extras": {"modelA": "tiny"}},
        # Bloco 3 — cruzamento de rotas
        {"run_id": "s08", "cenario": "S08", "reps": 3, T: 900_000,
         "extras": {"modelA": "tiny", "stopMs": 12000,
                    "fixtureA": "F-PAR-A.wav", "pcm": "c1_75s.pcm"}},
        {"run_id": "s09", "cenario": "S09", "reps": 3, T: 900_000,
         "extras": {"modelA": "tiny", "stopMs": 10000,
                    "pcmBranco": "F-PAR-B.pcm", "pcm": "c1_75s.pcm"}},
        # Bloco 4 — COMMITTED + scroll no ao vivo
        {"run_id": "s10", "cenario": "S10", "reps": 3, T: 900_000,
         "extras": {"modelA": "tiny", "stopMs": 30000, "pcm": "c1_75s.pcm"}},
        {"run_id": "s11", "cenario": "S11", "reps": 3, T: 900_000,
         "extras": {"modelA": "tiny", "scrollUpdates": 12, "pcm": "c1_75s.pcm"}},
    ]


def cmd_matriz() -> int:
    todas = spec_todas()
    grupos = {
        "spec-t03-todas.json": todas,
        "spec-t03-arquivo.json": [c for c in todas if c["run_id"] in ("s01", "s02", "s03", "s04")],
        "spec-t03-ciclo.json": [c for c in todas if c["run_id"] in ("s05", "s06a", "s06b", "s07a1", "s07a2", "s07b1", "s07b2")],
        "spec-t03-cruzado.json": [c for c in todas if c["run_id"] in ("s08", "s09")],
        "spec-t03-liveui.json": [c for c in todas if c["run_id"] in ("s10", "s11")],
    }
    for nome, cels in grupos.items():
        p = SCRIPTS / nome
        p.write_text(json.dumps(cels, ensure_ascii=False, indent=2), encoding="utf-8")
        print("spec: {} ({} celulas)".format(p, len(cels)))
    return 0


# ======================================================================
# P03 — sonda no app de produção (somente leitura/UI, sem wipe)
# ======================================================================
def cmd_p03(adb) -> int:
    d = EVID / "p03-producao"
    d.mkdir(parents=True, exist_ok=True)
    rel = {"inicio": agora_iso(), "passos": []}

    def passo(nome, ok, detalhe=""):
        rel["passos"].append({"passo": nome, "ok": ok, "detalhe": detalhe})
        print("  [{}] {} {}".format("OK " if ok else "X", nome, detalhe))

    # 1. Launcher instalado? (só leitura)
    out = adb.shell("pm path " + PKG_PROD).strip()
    passo("launcher instalado", out.startswith("package:"), out.splitlines()[0] if out else "")
    if not out.startswith("package:"):
        rel["veredito"] = "BLOQUEADO"
        (d / "p03.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1

    # 2. Abrir o launcher (MAIN exportada) — sem tocar dados.
    adb.shell("monkey -p {} -c android.intent.category.LAUNCHER 1".format(PKG_PROD))
    time.sleep(3)
    foco = adb.shell("dumpsys window | grep -m1 mCurrentFocus")
    passo("launcher aberto", PKG_PROD in foco, foco.strip()[:160])

    # 3. Dump + screenshot do estado inicial.
    subprocess.run(["adb", "-s", adb.serial, "shell",
                    "uiautomator dump /sdcard/t03-dumps/p03-launcher.xml"],
                   capture_output=True, timeout=60)
    subprocess.run(["adb", "-s", adb.serial, "pull",
                    "/sdcard/t03-dumps/p03-launcher.xml", str(d / "p03-launcher.xml")],
                   capture_output=True, timeout=60)
    xml = (d / "p03-launcher.xml").read_text(encoding="utf-8", errors="replace") \
        if (d / "p03-launcher.xml").is_file() else ""
    passo("dump inicial", "<hierarchy" in xml, "{} chars".format(len(xml)))
    sc = subprocess.run(["adb", "-s", adb.serial, "exec-out", "screencap", "-p"],
                        capture_output=True, timeout=60)
    if sc.returncode == 0 and sc.stdout[:8].startswith(b"\x89PNG\r\n\x1a\n"):
        (d / "p03-launcher.png").write_bytes(sc.stdout)
        passo("screenshot inicial", True, "{} B".format(len(sc.stdout)))
    else:
        passo("screenshot inicial", False, "screencap vazio")

    # 4. Procurar entrada do Whisper na tela inicial.
    tem_whisper = "hisper" in xml
    passo("entrada whisper visível", tem_whisper,
          "achou 'hisper' no dump" if tem_whisper else "sem entrada visível no dump")
    if not tem_whisper:
        rel["veredito"] = "BLOQUEADO"
        rel["motivo"] = ("sonda real A→B exige navegar do hub até a tela Whisper e "
                         "acionar o seletor SAF por ADB — fora do alcance confiável; "
                         "nenhum dado do usuário foi tocado")
        rel["fim"] = agora_iso()
        (d / "p03.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
        print("\nP03: BLOQUEADO (documentado, sem invenção de resultado)")
        return 0

    rel["veredito"] = "ABERTO_PARA_EXTENSAO"
    rel["fim"] = agora_iso()
    (d / "p03.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


# ======================================================================
# main
# ======================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T03 — driver de host")
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prevoo")
    sub.add_parser("provisionar")
    sub.add_parser("matriz")
    p_cel = sub.add_parser("celulas")
    p_cel.add_argument("--spec", required=True)
    p_cel.add_argument("--somente", default="")
    p_cel.add_argument("--forcar", action="store_true")
    sub.add_parser("p03")
    args = ap.parse_args(argv)

    # Limpa env GIT quebrada (harness) antes de qualquer git.
    import os
    for k in list(os.environ):
        if k.startswith("GIT_CONFIG"):
            del os.environ[k]

    adb = Adb(args.serial)
    if args.cmd == "prevoo":
        return cmd_prevoo(adb)
    if args.cmd == "provisionar":
        return cmd_provisionar(adb)
    if args.cmd == "matriz":
        return cmd_matriz()
    if args.cmd == "p03":
        return cmd_p03(adb)
    if args.cmd == "celulas":
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        somente = [s.strip() for s in args.somente.split(",") if s.strip()] or None
        ghosts_clean(adb)
        return executar_lista(adb, spec, somente=somente, forcar=args.forcar)
    return 1


if __name__ == "__main__":
    sys.exit(main())
