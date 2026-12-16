import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from flaky_hunter.core import (analisar, analisar_texto, causa_provavel,
                               dados_demo, grafico_svg, normalizar_resultado,
                               relatorio_demo, resumo_texto)
from flaky_hunter.server import criar_servidor
from flaky_hunter.web import pagina_html


def historico(teste, sequencia, erro=""):
    return {"execucoes": [
        {"teste": teste, "resultado": "passou" if c == "P" else "falhou",
         "erro": erro if c == "F" else "", "quando": f"2026-12-{i + 1:02d}"}
        for i, c in enumerate(sequencia)]}


class TestNucleo(unittest.TestCase):
    def test_aliases_de_resultado(self):
        self.assertEqual(normalizar_resultado("passed"), "passou")
        self.assertEqual(normalizar_resultado("FAIL"), "falhou")
        self.assertEqual(normalizar_resultado("skipped"), "pulado")
        with self.assertRaises(ValueError):
            normalizar_resultado("talvez")

    def test_flakiness_conta_viradas(self):
        t = analisar(historico("test_x", "PFPF"))["testes"][0]
        self.assertEqual(t["viradas"], 3)
        self.assertEqual(t["taxa_flakiness"], 1.0)
        self.assertEqual(t["classificacao"], "instável")
        self.assertTrue(t["quarentena"])

    def test_sempre_falha_e_quebrado_nao_flaky(self):
        t = analisar(historico("test_x", "FFFF"))["testes"][0]
        self.assertEqual(t["classificacao"], "quebrado")
        self.assertFalse(t["quarentena"])
        self.assertIn("corrigir", t["acao"])

    def test_estavel_domado(self):
        t = analisar(historico("test_x", "PPPP"))["testes"][0]
        self.assertEqual(t["classificacao"], "estável")
        self.assertEqual(t["risco"], 0)

    def test_falha_rara_so_vigia(self):
        t = analisar(historico("test_x", "PPPFPPPP"))["testes"][0]
        self.assertEqual(t["classificacao"], "instável")
        self.assertEqual(t["acao"], "vigiar de perto")
        self.assertFalse(t["quarentena"])

    def test_pulados_fora_da_conta(self):
        dados = {"execucoes": [
            {"teste": "t", "resultado": r}
            for r in ("passou", "pulado", "passou", "erro")]}
        t = analisar(dados)["testes"][0]
        self.assertEqual((t["passou"], t["falhou"], t["pulados"]), (2, 1, 1))
        self.assertEqual(t["pegadas"], "✓✓✗")

    def test_formato_atalho_testes(self):
        rel = analisar({"testes": {"a": ["passou", "falhou", "passou"]}})
        self.assertEqual(rel["testes"][0]["viradas"], 2)

    def test_causas_provaveis(self):
        self.assertEqual(causa_provavel(["TimeoutError: x"], 0, 0)["causa"], "tempo")
        self.assertEqual(causa_provavel(["ConnectionResetError"], 0, 0)["causa"], "rede")
        self.assertEqual(causa_provavel(["estado compartilhado vazou"], 0, 0)["causa"],
                         "ordem/estado")
        self.assertEqual(causa_provavel(["seed aleatória"], 0, 0)["causa"],
                         "aleatoriedade")
        self.assertEqual(causa_provavel(["assert 1 == 2"], 0, 0)["causa"],
                         "inconclusivo")

    def test_duracao_longa_na_falha_sugere_tempo(self):
        c = causa_provavel([], dur_passou=500, dur_falhou=4000)
        self.assertEqual(c["causa"], "tempo")

    def test_tendencia_piorando(self):
        t = analisar(historico("test_x", "PPPPFFFF"))["testes"][0]
        self.assertEqual(t["tendencia"], "piorando")

    def test_ordenacao_instavel_primeiro(self):
        dados = {"execucoes":
                 historico("estavel", "PPPP")["execucoes"] +
                 historico("flaky", "PFPFPF")["execucoes"]}
        rel = analisar(dados)
        self.assertEqual(rel["testes"][0]["teste"], "flaky")
        self.assertEqual(rel["quarentena"], ["flaky"])

    def test_demo_deterministica_e_exemplo_bate(self):
        self.assertEqual(relatorio_demo(), relatorio_demo())
        caminho = os.path.join(os.path.dirname(__file__), "..",
                               "exemplo", "historico.json")
        with open(caminho, encoding="utf-8") as f:
            self.assertEqual(json.load(f), dados_demo())
        rel = relatorio_demo()
        self.assertEqual(rel["quarentena"],
                         ["test_checkout_pix", "test_upload_foto",
                          "test_login_sessao"])
        causas = {t["teste"]: t["causa_provavel"]["causa"] for t in rel["testes"]}
        self.assertEqual(causas["test_checkout_pix"], "tempo")
        self.assertEqual(causas["test_upload_foto"], "rede")
        self.assertEqual(causas["test_login_sessao"], "ordem/estado")
        self.assertEqual(causas["test_busca_ordenacao"], "aleatoriedade")

    def test_grafico_deterministico(self):
        svg = grafico_svg()
        self.assertEqual(svg, grafico_svg())
        self.assertIn("test_checkout_pix", svg)
        self.assertIn("🦋", svg)

    def test_resumo_texto(self):
        texto = resumo_texto(relatorio_demo())
        self.assertIn("Quarentena sugerida: test_checkout_pix", texto)
        self.assertIn("✓✗✓✓✗✓✗✓✓✗", texto)

    def test_json_invalido(self):
        with self.assertRaises(ValueError):
            analisar_texto("{ops")
        with self.assertRaises(ValueError):
            analisar({"nada": 1})


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}", timeout=5) as r:
            return r.status, r.read().decode()

    def test_health(self):
        status, corpo = self._get("/api/health")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertEqual(dados, {"ok": True, "agente": "ara750",
                                 "versao": "1.0.0", "porta": 7500})

    def test_demo_e_pagina(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["total_testes"], 6)
        _, pagina = self._get("/")
        self.assertIn("Py Flaky Hunter", pagina)
        self.assertIn("rede de borboletas", pagina_html())

    def test_post_analisar(self):
        corpo = json.dumps(historico("test_y", "PFPFPF")).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar", data=corpo,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            rel = json.loads(r.read())
        self.assertEqual(rel["quarentena"], ["test_y"])


if __name__ == "__main__":
    unittest.main()
