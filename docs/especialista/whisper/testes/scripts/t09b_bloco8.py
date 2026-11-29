import subprocess, json, time, pathlib
SERIAL = '100.114.88.45:5555'
PKG_TEST = 'br.gov.sp.pcsp.whisperlab.test'
RUNNER = 'androidx.test.runner.AndroidJUnitRunner'
CLASSE = 'br.gov.sp.pcsp.launcher.T09bOrtFluxosTest#celulaT09'
REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T09b' / '08-texto'
EVID.mkdir(parents=True, exist_ok=True)
LEDGER = REPO / 'evidencias' / 'T09b' / 't09b-ledger.jsonl'

def sh(*args, timeout=60):
    return subprocess.run(['adb','-s',SERIAL,*args], capture_output=True, timeout=timeout)

def gate(tentativas=5):
    import re
    for i in range(tentativas):
        try:
            b = sh('shell','dumpsys battery', timeout=30).stdout.decode()
            t = next((l for l in b.splitlines() if 'temperature' in l), '')
            batt = int(t.split(':')[1].strip())/10 if ':' in t else 99
            th = sh('shell','dumpsys thermalservice', timeout=30).stdout.decode()
            m = re.search(r'Thermal Status:\s*(\d+)', th)
            ts = int(m.group(1)) if m else 99
            skins = re.findall(r'mValue=([\d.]+),\s*mType=3,\s*mName=skin', th)
            hal = None
            for s in skins:
                try:
                    v = float(s)
                    if v < 38:
                        hal = v
                        break
                except: pass
            if hal is None and skins:
                hal = float(skins[-1])
            if batt == 99 or hal is None:
                raise ValueError(f'leitura incompleta batt={batt} hal={hal}')
            return ((batt < 38) and (ts < 3) and (hal < 38)), batt, ts, hal
        except Exception as e:
            print(f'gate tentativa {i+1} falhou ({e}), esperando 60s', flush=True)
            time.sleep(60)
    return False, 99, 99, 99.0

def run_cell(run_id, texto, model='tiny', hw='NPU', timeout_ms=1500000):
    ok, batt, ts, hal = gate()
    print(f'gate batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
    if not ok:
        print('GATE FALHOU apos retries; abortando celula', flush=True)
        raise RuntimeError('gate termico reprovado')
    sh('shell','logcat -c', timeout=30)
    cmd = ['shell', f'am instrument -w -e class {CLASSE} -e t09_run_id {run_id} -e t09_cena TEXTO -e t09_model {model} -e t09_hw {hw} -e t09_texto {texto} -e t09_outdir art-lab/t09b-08 -e t09_reps 1 -e t09_timeoutMs {timeout_ms} {PKG_TEST}/{RUNNER}']
    print('CMD:', run_id, texto, flush=True)
    pr = subprocess.run(['adb','-s',SERIAL,*cmd], capture_output=True, timeout=timeout_ms//1000+300)
    out = (pr.stdout or b'').decode('utf-8','replace')
    print(out[-500:], flush=True)
    base = f'files/art-lab/t09b-08/{run_id}__TEXTO__r1'
    for suf in ['.json','__parcial.json']:
        try:
            pr2 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat '+base+suf, timeout=120)
            txt = pr2.stdout.decode('utf-8','replace')
            txt = txt[txt.index('{'):]
            (EVID/f'{run_id}__TEXTO__r1{suf}').write_text(txt, encoding='utf-8')
        except Exception as e:
            print('pull falhou', suf, e, flush=True)
    pr5 = sh('shell','logcat -d -t 60000', timeout=120)
    (EVID/f'logcat-{run_id}.txt').write_bytes(pr5.stdout or b'')
    try:
        d = json.loads((EVID/f'{run_id}__TEXTO__r1.json').read_text(encoding='utf-8'))
        status = d.get('run_status')
        verd = d.get('veredito')
    except Exception:
        status, verd = 'PULL_FALHOU', ''
    with open(LEDGER,'a',encoding='utf-8') as f:
        f.write(json.dumps({'run_id':run_id,'cena':'TEXTO','sub':texto,'status':status,'veredito':verd,'batt':batt,'hal':hal,'ts':ts,'quando':time.strftime('%Y-%m-%dT%H:%M:%S%z')},ensure_ascii=False)+'\n')
    return status

if __name__ == '__main__':
    import sys
    subs = sys.argv[1:] or ['S01','S02','S03','S04','S05','S06','S08','S09','S10']
    # S07 e BLOQUEADO por desenho (sem kill); registra 1 celula de controle
    for sub in subs:
        for rep in [1,2,3]:
            rid = f'b8-{sub.lower()}-r{rep}'
            print('='*20, rid, flush=True)
            st = run_cell(rid, sub)
            print(rid, '=>', st, flush=True)
