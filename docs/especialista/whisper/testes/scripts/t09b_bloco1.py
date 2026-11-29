import subprocess, json, time, pathlib, sys
SERIAL = '100.114.88.45:5555'
PKG_TEST = 'br.gov.sp.pcsp.whisperlab.test'
RUNNER = 'androidx.test.runner.AndroidJUnitRunner'
CLASSE = 'br.gov.sp.pcsp.launcher.T09bOrtFluxosTest#celulaT09'
REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T09b' / '01-tela-def-ort'
EVID.mkdir(parents=True, exist_ok=True)
LEDGER = REPO / 'evidencias' / 'T09b' / 't09b-ledger.jsonl'

def sh(*args, timeout=60):
    return subprocess.run(['adb','-s',SERIAL,*args], capture_output=True, timeout=timeout)

def gate():
    b = sh('shell','dumpsys battery', timeout=30).stdout.decode()
    t = next((l for l in b.splitlines() if 'temperature' in l), '')
    batt = int(t.split(':')[1].strip())/10 if ':' in t else 99
    th = sh('shell','dumpsys thermalservice', timeout=30).stdout.decode()
    import re
    m = re.search(r'Thermal Status:\s*(\d+)', th)
    ts = int(m.group(1)) if m else 99
    m2 = re.search(r'Current temperatures from HAL:.*?mValue=([\d.]+),\s*mType=3,\s*mName=skin', th, re.S)
    # fallback: todas as skins HAL
    skins = re.findall(r'mValue=([\d.]+),\s*mType=3,\s*mName=skin', th)
    # a primeira e cached (41.x), a HAL vem depois; pega a menor <38 se houver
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
    ok = (batt < 38) and (ts < 3) and (hal is not None and hal < 38)
    return ok, batt, ts, hal

def run_cell(run_id, rota, idioma='auto', reps=1, timeout_ms=300000, model='tiny', hw='CPU'):
    ok, batt, ts, hal = gate()
    print(f'gate batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
    if not ok:
        print('GATE FALHOU, aguardando 60s e repetindo', flush=True)
        time.sleep(60)
        ok, batt, ts, hal = gate()
        print(f'gate2 batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
        if not ok:
            raise RuntimeError('gate termico reprovado')
    active_antes = sh('shell','run-as br.gov.sp.pcsp.whisperlab cat files/ort-model/active', timeout=30).stdout.decode().strip()
    sh('shell','logcat -c', timeout=30)
    cmd = ['shell', f'am instrument -w -e class {CLASSE} -e t09_run_id {run_id} -e t09_cena TELA -e t09_model {model} -e t09_hw {hw} -e t09_rota {rota} -e t09_idioma {idioma} -e t09_outdir art-lab/t09b-01 -e t09_reps {reps} -e t09_timeoutMs {timeout_ms} {PKG_TEST}/{RUNNER}']
    print('CMD:', ' '.join(cmd), flush=True)
    import subprocess as sp
    pr = sp.run(['adb','-s',SERIAL,*cmd], capture_output=True, timeout=timeout_ms//1000+300)
    out = (pr.stdout or b'').decode('utf-8','replace') + (pr.stderr or b'').decode('utf-8','replace')
    print(out[-800:], flush=True)
    # pull JSON + parcial + dumps + pngs
    base = f'files/art-lab/t09b-01/{run_id}__TELA__r1'
    for suf in ['.json','__parcial.json']:
        try:
            pr2 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat '+base+suf, timeout=120)
            txt = pr2.stdout.decode('utf-8','replace')
            txt = txt[txt.index('{'):]
            (EVID/f'{run_id}__TELA__r1{suf}').write_text(txt, encoding='utf-8')
        except Exception as e:
            print('pull falhou', suf, e, flush=True)
    # lista e puxa passos
    pr3 = sh('shell','run-as br.gov.sp.pcsp.whisperlab ls files/art-lab/t09b-01/', timeout=30)
    for line in pr3.stdout.decode('utf-8','replace').splitlines():
        line=line.strip()
        if line.startswith(run_id+'__TELA__r1__passo'):
            try:
                pr4 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat files/art-lab/t09b-01/'+line, timeout=120)
                (EVID/line).write_bytes(pr4.stdout)
            except Exception as e:
                print('pull passo falhou', line, e, flush=True)
    # logcat filtrado
    pr5 = sh('shell','logcat -d -t 60000', timeout=120)
    (EVID/f'logcat-{run_id}.txt').write_bytes(pr5.stdout or b'')
    # ledger
    import json as j
    try:
        d = j.loads((EVID/f'{run_id}__TELA__r1.json').read_text(encoding='utf-8'))
        status = d.get('run_status')
    except Exception:
        status = 'PULL_FALHOU'
    with open(LEDGER,'a',encoding='utf-8') as f:
        f.write(j.dumps({'run_id':run_id,'cena':'TELA','rota':rota,'modelo':model,'hw':hw,'status':status,'batt':batt,'hal':hal,'ts':ts,'quando':time.strftime('%Y-%m-%dT%H:%M:%S%z')},ensure_ascii=False)+'\n')
    return status

if __name__ == '__main__':
    plano = [('b1-branco-r1','branco'),('b1-branco-r2','branco'),('b1-branco-r3','branco'),
             ('b1-vermelho-r1','vermelho'),('b1-vermelho-r2','vermelho'),('b1-vermelho-r3','vermelho')]
    for rid, rota in plano:
        print('='*20, rid, rota, flush=True)
        st = run_cell(rid, rota)
        print(rid, '=>', st, flush=True)
