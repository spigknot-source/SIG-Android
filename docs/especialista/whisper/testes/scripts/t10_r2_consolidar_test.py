#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10-R2 — testes de integracao RED->GREEN por mutacao da pipeline real.

Cada teste copia recorte real (ou CSVs reais) para tmp, aplica mutacao
sintetica que reintroduz erro (i)-(vii) + regressoes R1-1 a R1-3, e prova
RED (pipeline rc !=0 ou falha no check especifico) e GREEN (entradas reais
rc ==0 com 0 check True fixo). Nenhum teste toca arquivos reais na escrita.
"""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import t10_r2_consolidar as R2

TESTES = Path(__file__).resolve().parents[1]
BENCH_REAL = TESTES / "benchmarks"
EVID_REAL = TESTES / "evidencias"
MANIF_REAL = TESTES / "manifestos"

CSV_NECESSARIOS = [
    "BENCH-WHISPER-T01-SMOKE.csv", "BENCH-WHISPER-T02-VELOCIDADE.csv",
    "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv", "BENCH-WHISPER-T09-BRANCO.csv",
    "BENCH-WHISPER-T04-LIVE.csv", "BENCH-WHISPER-T09-LIVE.csv",
    "BENCH-WHISPER-T09b-ORACULOS.csv", "BENCH-WHISPER-T09-LIVE-B0.csv",
    "BENCH-WHISPER-T09b-PERFIS.csv", "BENCH-WHISPER-T04-LIVE-B0.csv",
    "BENCH-WHISPER-T09b-TEXTO.csv", "BENCH-WHISPER-T09b-SILENCIO.csv",
    "BENCH-WHISPER-T10-CONFORMIDADE.csv", "BENCH-WHISPER-T10-VELOCIDADE.csv",
]


def copiar_para_tmp(tmp):
    tmp = Path(tmp)
    bench = tmp / "bench"
    evid = tmp / "evid"
    out_b = tmp / "out_bench"
    out_e = tmp / "out_evid"
    bench.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    out_b.mkdir(parents=True, exist_ok=True)
    out_e.mkdir(parents=True, exist_ok=True)
    for name in CSV_NECESSARIOS:
        src = BENCH_REAL / name
        if src.is_file():
            shutil.copy2(src, bench / name)
    for sub in ("T08", "T09b"):
        src = EVID_REAL / sub
        dst = evid / sub
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
    return bench, evid, out_b, out_e


def ler_checks(out_e):
    txt = (Path(out_e) / "t10_r2_consolidar_checks.txt").read_text(encoding="utf-8")
    return txt


def ler_conf(out_b):
    p = Path(out_b) / "BENCH-WHISPER-T10-R2-CONFORMIDADE.csv"
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def falha_check(txt, cid):
    for ln in txt.splitlines():
        if ln.startswith("[FAIL]") and cid in ln:
            return True
    return False


class TestR2Integracao(unittest.TestCase):
    def test_green_reais_passam(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertIn("PASS (", txt)
            self.assertNotIn("[FAIL]", txt)
            conf = ler_conf(out_b)
            self.assertEqual(len(conf), 219)
            ids = [r["id_canonico"] for r in conf]
            self.assertEqual(len(set(ids)), len(ids))
            vel_p = out_b / "BENCH-WHISPER-T10-R2-VELOCIDADE.csv"
            with open(vel_p, encoding="utf-8-sig", newline="") as fh:
                vel = list(csv.DictReader(fh))
            self.assertEqual(len(vel), 101)
            self.assertEqual(len(set(r["id_canonico"] for r in vel)), len(vel))

    def test_i_duplicata_fonte_rejeitada(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09-LIVE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
                cols = fh.fieldnames if hasattr(fh, "fieldnames") else None
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            rows.append(dict(rows[0]))
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "unicidade-exec-real") or falha_check(txt, "populacao-canonica"), True)

    def test_ii_b4_marcado_dentro_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09-LIVE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            for r in rows:
                if r.get("run_id") == "b4-small-cpu-c1-r1":
                    r["commit_voltou"] = "1"
                    r["perdidas"] = "0"
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "a1-b4-reclassificadas-geral"), True)

    def test_iii_s02_faltante_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09b-TEXTO.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = [r for r in list(rdr) if r.get("run_id") != "b8-s02-r3"]
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "a3-cn1-s02-real"), True)

    def test_iii_ui_inf_incompleto_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            alvo = evid / "T09b" / "09-silencio" / "b9-base-cpu-bra-r1__SILENCIO__r1.json"
            if alvo.is_file():
                alvo.unlink()
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "a3-cn2-ui-inf-real"), True)

    def test_iv_balanced_quebrado_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09b-ORACULOS.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            rows[0]["balanced"] = "False"
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "a3-cn6-balanced-real"), True)

    def test_v_f_longo_fantasma_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            base = None
            for r in rows:
                if "turbo" in r.get("modelo", "").lower() and r.get("hw_pedido") == "HYBRID" and r.get("fixture") == "LONGO" and r.get("usada_no_resumo") == "True":
                    base = r
                    break
            self.assertIsNotNone(base)
            extra = dict(base)
            rows.append(extra)
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)

    def test_vi_branco_extra_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09-BRANCO.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            rows.append(dict(rows[0]))
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "branco-suplemento-escrito") or falha_check(txt, "unicidade-exec-real"), True)

    def test_vii_oraculos_extra_rejeitado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09b-ORACULOS.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            rows.append(dict(rows[0]))
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "populacao-canonica"), True)

    def test_r1_1_rapido_vs_pesado(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09-LIVE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            alvo = None
            for r in rows:
                if r.get("run_id") == "b4-turbo-hybrid-c1-r1":
                    alvo = r
                    break
            self.assertIsNotNone(alvo)
            self.assertEqual(R2.eh_pesado("ORT", "NPU->CPU", "turbo"), False)
            self.assertEqual(R2.eh_pesado("ORT", "CPU", "small"), True)
            self.assertEqual(R2.eh_pesado("WCPP", "Vulkan", "turbo"), True)
            self.assertEqual(R2.eh_pesado("WCPP", "CPU", "tiny"), False)
            alvo["ttft_motor_ms"] = "4000"
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertEqual(rc, 0)
            conf = ler_conf(out_b)
            mut = [r for r in conf if r["origem"].endswith("b4-turbo-hybrid-c1-r1")][0]
            self.assertEqual(mut["classe_R2"], "FORA")
            self.assertEqual(mut["classe_motor"], "rapido")

    def test_r1_2_vel_duplicata_rejeitada(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            rows.append(dict(rows[0]))
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)

    def test_r1_3_htp_quebrado_rejeitado_e_sem_true(self):
        with tempfile.TemporaryDirectory() as tmp:
            bench, evid, out_b, out_e = copiar_para_tmp(tmp)
            p = bench / "BENCH-WHISPER-T09-LIVE.csv"
            with open(p, encoding="utf-8-sig", newline="") as fh:
                rdr = csv.DictReader(fh)
                cols = rdr.fieldnames
                rows = list(rdr)
            for r in rows:
                if "hybrid" in r.get("run_id", "").lower():
                    r["chunks_htp_htpcpu_cpu_replay"] = "0/0/0/0"
                    r["motor_ort"] = "False"
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            rc = R2.executar_pipeline(bench, evid, MANIF_REAL, out_b, out_e)
            self.assertNotEqual(rc, 0)
            txt = ler_checks(out_e)
            self.assertEqual(falha_check(txt, "a3-htp-comprovado"), True)
        codigo = (TESTES / "scripts" / "t10_r2_consolidar.py").read_text(encoding="utf-8")
        self.assertNotIn("in {}", codigo)
        self.assertEqual(len([ln for ln in codigo.splitlines() if "check(" in ln and ", True" in ln]), 0)


if __name__ == "__main__":
    q = "-q" in sys.argv
    r = unittest.TextTestRunner(verbosity=0 if q else 2).run(
        unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    print(f"Ran {r.testsRun} tests {'OK' if r.wasSuccessful() else 'FAILED'}")
    sys.exit(0 if r.wasSuccessful() else 1)
