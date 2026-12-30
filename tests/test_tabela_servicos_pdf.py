"""Testes da tabela de serviços nos PDFs de recibo e orçamento.

Rodar na raiz do projeto: python -m unittest discover -s tests -v
Só geram PDFs em memória: nenhum dado real é tocado.
"""
import os
import sys
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

import aba_orcamento
import aba_recibo
from carrinho import criar_item
from pdf_utils import descricao_item, quebrar_linhas

X_VALOR = A4[0] - 150
TOPO_RODAPE = 43
DESCRICAO_LONGA = "Instalação de controle adaptado para botoeira e fonte de 10 A para câmeras e porteiro eletrônico"
TEXTO_FINAL = {aba_recibo: "Para maior clareza", aba_orcamento: "Este orçamento é válido"}


class CanvasEspiao(Canvas):
    """Canvas real que também anota cada texto e linha desenhados."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.textos = []
        self.linhas = []

    def drawString(self, x, y, text, *args, **kwargs):
        self.textos.append(SimpleNamespace(
            pagina=self.getPageNumber(), x=x, y=y, texto=text,
            fim=x + stringWidth(text, self._fontname, self._fontsize), tamanho=self._fontsize))
        return super().drawString(x, y, text, *args, **kwargs)

    def drawCentredString(self, x, y, text, *args, **kwargs):
        self.textos.append(SimpleNamespace(
            pagina=self.getPageNumber(), x=x, y=y, texto=text, fim=x, tamanho=self._fontsize))
        return super().drawCentredString(x, y, text, *args, **kwargs)

    def line(self, x1, y1, x2, y2):
        self.linhas.append(SimpleNamespace(pagina=self.getPageNumber(), y=y1))
        return super().line(x1, y1, x2, y2)


def gerar(aba, itens, cliente="Condomínio Exemplo"):
    """Gera o PDF do documento e devolve (canvas espião, bytes do PDF)."""
    itens = [criar_item(s, 1, v) for s, v in itens]
    criados = []

    def criar_canvas(*args, **kwargs):
        criados.append(CanvasEspiao(*args, **kwargs))
        return criados[-1]

    with patch.object(aba.canvas, "Canvas", criar_canvas):
        if aba is aba_recibo:
            dados = aba.gerar_pdf_recibo(cliente, date(2026, 12, 22), itens)
        else:
            dados = aba.gerar_pdf_orcamento(cliente, "", "Pix/Dinheiro", None, itens)
    return criados[0], dados


class TabelaServicosTest(unittest.TestCase):
    def gerar_e_validar(self, aba, itens):
        """Gera o PDF, checa as regras gerais e devolve (canvas, descrições, valores)."""
        pdf, dados = gerar(aba, itens)
        self.assertTrue(dados.startswith(b"%PDF"))
        valores = [t for t in pdf.textos if t.x == X_VALOR and t.tamanho == 11]
        descricoes = [t for t in pdf.textos if t.tamanho == 11 and t.x < X_VALOR
                      and t.texto != "Pix/Dinheiro"]
        self.assertEqual(len(valores), len(itens))
        for t in descricoes:
            self.assertLess(t.fim, X_VALOR, f"invadiu a coluna Valor: {t.texto}")
        corpo = [t for t in pdf.textos if not t.texto.startswith("Edson Portões - ")]
        for t in corpo + pdf.linhas:
            self.assertGreater(t.y, TOPO_RODAPE, "invadiu o rodapé")
        # Todo o texto da descrição foi impresso (desconsiderando espaços e marcadores)
        esperado = "".join("".join(s.split()) for s, _ in itens)
        impresso = "".join("".join(t.texto.replace("•", "").split()) for t in descricoes)
        self.assertIn(esperado, impresso)
        # Cada valor fica na altura da primeira linha do seu item
        marcadores = [t for t in descricoes if t.texto.startswith("•")]
        self.assertEqual([(t.pagina, t.y) for t in marcadores], [(t.pagina, t.y) for t in valores])
        return pdf, descricoes, valores

    def test_item_curto_mantem_posicoes(self):
        for aba, x, y in ((aba_recibo, 60, A4[1] - 305), (aba_orcamento, 50, A4[1] - 265)):
            with self.subTest(aba.__name__):
                pdf, _, _ = self.gerar_e_validar(aba, [("Troca de motor", 350)])
                item = next(t for t in pdf.textos if t.texto == "• Troca de motor")
                self.assertEqual((item.x, item.y), (x, y))
                self.assertIn(y - 5, [l.y for l in pdf.linhas])
                final = next(t for t in pdf.textos if t.texto.startswith(TEXTO_FINAL[aba]))
                self.assertEqual(final.y, y - (50 if aba is aba_recibo else 150))
                self.assertEqual(pdf.getPageNumber(), 2)  # save() avança: 1 página

    def test_descricao_longa_quebra_e_empurra_o_conteudo(self):
        for aba in (aba_recibo, aba_orcamento):
            with self.subTest(aba.__name__):
                curto, _, _ = self.gerar_e_validar(aba, [("Curto", 220)])
                pdf, descricoes, valores = self.gerar_e_validar(aba, [(DESCRICAO_LONGA, 220)])
                linhas = [t for t in descricoes if t.y <= valores[0].y]
                self.assertEqual(len(linhas), 2)
                extra = linhas[0].y - linhas[1].y
                self.assertIn(linhas[1].y - 5, [l.y for l in pdf.linhas])
                y_final = [next(t.y for t in p.textos if t.texto.startswith(TEXTO_FINAL[aba]))
                           for p in (curto, pdf)]
                self.assertEqual(y_final[0] - y_final[1], extra)

    def test_palavra_gigante_sem_espaco(self):
        for aba in (aba_recibo, aba_orcamento):
            with self.subTest(aba.__name__):
                self.gerar_e_validar(aba, [("Portão " + "W" * 150 + " fim", 10)])

    def test_muitos_itens_continuam_em_nova_pagina(self):
        for aba, titulo in ((aba_recibo, "RECIBO"), (aba_orcamento, "ORÇAMENTO")):
            with self.subTest(aba.__name__):
                pdf, _, valores = self.gerar_e_validar(
                    aba, [(f"{i} - {DESCRICAO_LONGA}", 10) for i in range(40)])
                paginas = pdf.getPageNumber() - 1
                self.assertGreater(paginas, 1)
                self.assertGreater(valores[-1].pagina, 1)
                self.assertEqual([t.pagina for t in pdf.textos if t.texto == titulo],
                                 list(range(1, paginas + 1)))

    def test_descricao_maior_que_uma_pagina(self):
        for aba in (aba_recibo, aba_orcamento):
            with self.subTest(aba.__name__):
                pdf, _, _ = self.gerar_e_validar(aba, [("manutenção completa " * 250, 10)])
                self.assertGreater(pdf.getPageNumber() - 1, 1)

    def test_bloco_final_nunca_invade_o_rodape(self):
        for aba in (aba_recibo, aba_orcamento):
            for quantidade in range(15, 32):
                with self.subTest(aba.__name__, quantidade=quantidade):
                    self.gerar_e_validar(aba, [(f"Item {i}", 10) for i in range(quantidade)])

    def test_quantidade_aparece_na_descricao(self):
        self.assertEqual(descricao_item(criar_item("Controle", 1, 50.0)), "Controle")
        item = criar_item("Controle", 3, 50.0)
        self.assertEqual(descricao_item(item), "3x Controle (R$ 50,00 cada)")
        self.assertEqual(item["valor"], 150.0)

    def test_respeita_quebra_de_linha_digitada(self):
        self.assertEqual(quebrar_linhas("Motor\n\nControle", 300, "Helvetica", 11), ["Motor", "Controle"])


if __name__ == "__main__":
    unittest.main()
