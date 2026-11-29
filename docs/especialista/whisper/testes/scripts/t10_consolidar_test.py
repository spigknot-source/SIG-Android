#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10 — teste host minimo do consolidador (stdlib unittest, sem adb).

Valida: 6 controles negativos (devem REJEITAR como prova), unicidade de
(run_id, rep) por execucao real, joins/origem e regras de precedencia
(htp-cpu admitido p/ turbo HYBRID; replay so com motivo+escopo+roota;
WER sem B0 nao da delta; mismatches nunca escondidos).

Uso:  python scripts/t10_consolidar_test.py
Exit: 0 se tudo passar.
"""
import csv
import sys
import unittest
from pathlib import Path

T = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T / "scripts"))
import t10_consolidar as C

BENCH = T / "benchmarks"


class TestControlesNegativos(unittest.TestCase):
    def test_cn1_cpp_com_recibo_ort_rejeita(self):
        rej, _ = C.cn_cpp_com_recibo_ort("CPP", "ort-route-123/1")
        self.assertTrue(rej, "CN1 deve REJEITAR rotulo CPP com recibo ort-route")

    def test_cn1_ort_com_recibo_nao_e_cn1(self):
        rej, _ = C.cn_cpp_com_recibo_ort("ORT", "ort-route-123/1")
        self.assertFalse(rej)

    def test_cn2_ui_inf_sem_recibo_rejeita(self):
        rej, _ = C.cn_ui_inf_sem_recibo("UI-inf", "S02-T09b")
        self.assertTrue(rej)

    def test_cn2_recibo_ort_prova_motor(self):
        rej, _ = C.cn_ui_inf_sem_recibo("ort-route-9/3", "x")
        self.assertFalse(rej, "recibo ort-route presente prova o motor")

    def test_cn3_npu_pedido_cpu_efetivo_rejeita(self):
        rej, _ = C.cn_npu_pedido_cpu_efetivo("NPU", "CPU")
        self.assertTrue(rej)

    def test_cn4_saida_vazia_job_nao_exec_rejeita(self):
        rej, m = C.cn_saida_vazia_job_nao_executado("false", 0)
        self.assertTrue(rej, "job nao executado deve ser NAO_MEDIDO: " + m)
        rej2, _ = C.cn_saida_vazia_job_nao_executado("true", 1183)
        self.assertFalse(rej2)

    def test_cn5_aa_nao_detecta_stale(self):
        rej, _ = C.cn_aa_incansavel_stale("mesmo texto", "mesmo texto", True)
        self.assertTrue(rej, "A/A incapaz de detectar stale")
        rej2, _ = C.cn_aa_incansavel_stale("texto A", "texto B", False)
        self.assertFalse(rej2)

    def test_cn6_balanced_sem_meio_fala_rejeita(self):
        rej, _ = C.cn_balanced_sem_parada_meio_fala("True", "parar em EOF", "CAUDA_OK")
        self.assertTrue(rej, "balanced sem meio-fala nao prova cauda")

    def test_replay_sem_correlacao_rejeitado(self):
        ok, _ = C.replay_admitido("16/0/1/1", "", False, True)
        self.assertFalse(ok, "replay sem motivo deve ser NAO admitido")

    def test_replay_zero_admitido_sem_motivo(self):
        ok, _ = C.replay_admitido("0/0/37/0", "", False, True)
        self.assertTrue(ok, "replay=0 nao exige motivo")

    def test_replay_com_correlacao_admitido(self):
        ok, _ = C.replay_admitido("16/0/0/0", "retransporte trecho 3", True, True)
        self.assertTrue(ok)

    def test_htp_cpu_turbo_hybrid_admitido(self):
        ok, _ = C.htp_cpu_admitido("HYBRID", "NPU->CPU", "htp-cpu chunks 0/37/0/0")
        self.assertTrue(ok)


class TestUnicidadeJoins(unittest.TestCase):
    def test_unicidade_t08(self):
        p = BENCH / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"
        self.skipTest("CSV ausente") if not p.is_file() else None
        with open(p, encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        chaves = [(r.get("run_id", ""), r.get("rep", "")) for r in rows]
        self.assertEqual(len(chaves), len(set(chaves)), "T08 tem (run_id,rep) duplicado")

    def test_unicidade_t10_velocidade(self):
        p = BENCH / "BENCH-WHISPER-T10-VELOCIDADE.csv"
        self.skipTest("rode t10_consolidar.py antes") if not p.is_file() else None
        with open(p, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        chaves = [(r["motor"], r["modelo"], r["hw_pedido"], r["hw_efetivo"],
                   r["fixture"], r["perfil"], r["fase"], r["threads"]) for r in rows]
        self.assertEqual(len(chaves), len(set(chaves)), "T10 velocidade tem grupo duplicado")

    def test_warmup_fora_da_mediana_t08(self):
        pin = BENCH / "BENCH-WHISPER-T08-ORT-VELOCIDADE.csv"
        pmd = BENCH / "BENCH-WHISPER-T10-VELOCIDADE.md"
        if not pin.is_file():
            self.skipTest("CSV T08 ausente")
        with open(pin, encoding="utf-8-sig") as fh:
            nin = sum(1 for r in csv.DictReader(fh)
                      if (r.get("usada_no_resumo") or "") != "True")
        self.assertGreater(nin, 0, "esperava warmups/controles fora do resumo na T08")
        # as exclusoes devem estar documentadas na matriz (mantidas no ledger)
        self.skipTest("rode t10_consolidar.py antes") if not pmd.is_file() else None
        txt = pmd.read_text(encoding="utf-8")
        self.assertIn("warmup", txt.lower())
        self.assertIn("Exclusoes", txt)

    def test_conformidade_colunas_e_classe(self):
        p = BENCH / "BENCH-WHISPER-T10-CONFORMIDADE.csv"
        self.skipTest("rode t10_consolidar.py antes") if not p.is_file() else None
        with open(p, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for col in ("motor", "hw_pedido", "hw_efetivo", "modelo", "fixture", "rep",
                    "perfil_VAD", "strategy_desc", "classe", "motivo"):
            self.assertIn(col, rows[0].keys(), f"coluna {col} ausente")
        classes = {r["classe"].split(":")[0] for r in rows}
        self.assertTrue(classes <= {"DENTRO", "FORA", "NAO_MEDIDO"}, f"classes invalidas: {classes}")
        self.assertIn("NAO_MEDIDO", classes, "conformidade deve conter NAO_MEDIDO explicito")

    def test_dwer_sem_b0_nao_da_delta(self):
        p = BENCH / "BENCH-WHISPER-T10-CONFORMIDADE.csv"
        self.skipTest("rode t10_consolidar.py antes") if not p.is_file() else None
        with open(p, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        sem_b0 = [r for r in rows if "NAO_MEDIDO" in (r.get("dwer_pp_vs_B0") or "")]
        self.assertGreater(len(sem_b0), 0, "esperava linhas sem B0 equivalente")
        for r in sem_b0:
            self.assertIn("False", r.get("dwer_provado", ""),
                          f"dwer sem B0 deve marcar dwer_provado=False: {r.get('origem')}")

    def test_mismatches_nunca_zero_escondido(self):
        txt = (T / "evidencias" / "T10" / "t10_consolidar_checks.txt").read_text(encoding="utf-8")
        self.assertIn("mismatches", txt.lower())
        self.assertNotIn("mismatches=0", txt, "nunca esconder mismatch em mismatches=0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
