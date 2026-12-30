"""Testes das telas: usa o app de verdade em uma pasta temporária, sem tocar nos dados reais."""
import json
import os
import shutil
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from streamlit.testing.v1 import AppTest


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.addCleanup(os.chdir, RAIZ)  # sai da pasta antes de apagá-la
        shutil.copytree(os.path.join(RAIZ, "midia"), os.path.join(pasta.name, "midia"))
        os.chdir(pasta.name)
        with open("catalogo_servicos.json", "w", encoding="utf-8") as f:
            json.dump({"Servico A": 100.0, "Servico B": 999.0}, f)
        self.app = AppTest.from_file(os.path.join(RAIZ, "app_gera_pdf.py"), default_timeout=60).run()

    def clicar(self, chave):
        self.app.button(key=chave).click().run()
        self.assertFalse(self.app.exception)

    def adicionar(self, documento, servico, valor, quantidade=1):
        self.app.text_area(key=f"nome_serv_{documento}").set_value(servico)
        self.app.number_input(key=f"qtd_{documento}").set_value(quantidade)
        self.app.number_input(key=f"valor_{documento}_-- Digitar Novo Serviço --").set_value(valor)
        self.clicar(f"add_{documento}")

    def ler(self, arquivo):
        with open(arquivo, encoding="utf-8") as f:
            return json.load(f)

    def test_preco_acompanha_o_servico_escolhido(self):
        for documento in ("orcamento", "recibo"):
            with self.subTest(documento):
                for servico, preco in (("Servico A", 100.0), ("Servico B", 999.0)):
                    self.app.selectbox(key=f"sel_{documento}").set_value(servico).run()
                    self.assertEqual(self.app.number_input(key=f"valor_{documento}_{servico}").value, preco)
                self.clicar(f"add_{documento}")
                self.assertEqual(self.app.session_state[f"itens_{documento}"][0]["valor"], 999.0)

    def test_campos_limpam_depois_de_adicionar(self):
        self.adicionar("recibo", "Troca de motor", 350.0, 2)
        self.assertEqual(self.app.text_area(key="nome_serv_recibo").value, "")
        self.assertEqual(self.app.number_input(key="qtd_recibo").value, 1)
        self.assertEqual(self.app.number_input(key="valor_recibo_-- Digitar Novo Serviço --").value, 0.0)
        self.assertEqual(self.app.session_state.itens_recibo[0]["valor"], 700.0)

    def test_descricao_vazia_nao_entra(self):
        self.adicionar("recibo", "   ", 10.0)
        self.assertEqual(self.app.session_state.itens_recibo, [])
        self.assertEqual(len(self.app.error), 1)

    def test_editar_e_remover_um_item(self):
        self.adicionar("orcamento", "Motor", 100.0)
        self.adicionar("orcamento", "Controle", 50.0)
        motor, controle = [i["id"] for i in self.app.session_state.itens_orcamento]
        self.app.number_input(key=f"edit_qtd_{controle}").set_value(3)
        self.clicar(f"salvar_{controle}")
        self.clicar(f"remover_{motor}")
        itens = self.app.session_state.itens_orcamento
        self.assertEqual([(i["servico"], i["valor"]) for i in itens], [("Controle", 150.0)])

    def test_recibo_corrigido_nao_duplica_e_novo_recibo_comeca_vazio(self):
        self.app.text_input(key="nome_rec").set_value("Cliente Um ")
        self.adicionar("recibo", "Controle", 50.0, 2)
        self.clicar("btn_rec")
        self.assertNotIn("btn_rec", [b.key for b in self.app.button])

        self.clicar("corrigir_rec")
        self.assertEqual(self.app.text_input(key="nome_rec").value, "Cliente Um")
        self.adicionar("recibo", "Fonte", 120.0)
        self.clicar("btn_rec")
        historico = self.ler("historico_servicos.json")
        self.assertEqual([(r["cliente"], r["total"]) for r in historico], [("Cliente Um", 220.0)])

        self.clicar("novo_rec")
        self.assertEqual(self.app.session_state.itens_recibo, [])
        self.assertEqual(self.app.text_input(key="nome_rec").value, "")
        self.app.text_input(key="nome_rec").set_value("Cliente Dois")
        self.adicionar("recibo", "Motor", 300.0)
        self.clicar("btn_rec")
        self.assertEqual(len(self.ler("historico_servicos.json")), 2)
        # O catálogo guarda o valor unitário, não o total
        self.assertEqual(self.ler("catalogo_servicos.json")["Controle"], 50.0)

    def test_gerar_e_comecar_novo_orcamento(self):
        self.clicar("btn_orc")
        self.assertEqual(len(self.app.warning), 1)
        self.app.text_input(key="nome_orc").set_value("Cliente")
        self.adicionar("orcamento", "Motor", 100.0)
        self.clicar("btn_orc")
        self.assertEqual(self.app.success[0].value, "Orçamento gerado!")
        self.clicar("novo_orc")
        self.assertEqual(self.app.session_state.itens_orcamento, [])
        self.assertEqual(self.app.text_input(key="nome_orc").value, "")


if __name__ == "__main__":
    unittest.main()
