from datetime import datetime
from io import BytesIO

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

import carrinho
from carrinho import total_itens
from db import carregar_json, salvar_json, ARQUIVO_CATALOGO
from pdf_utils import desenhar_cabecalho_rodape, desenhar_itens_tabela, formatar_moeda, COR_TEXTO, COR_CINZA, COR_AZUL_ESCURO, COR_AZUL_CLARO, COR_AMARELO, colors

def gerar_pdf_orcamento(nome, email, forma_pagamento, parcela, itens):
    """Desenha o orçamento e devolve os bytes do PDF."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    largura, altura = A4

    desenhar_cabecalho_rodape(pdf, "ORÇAMENTO")

    pdf.setFillColor(COR_TEXTO)
    pdf.setFont("Helvetica", 10)
    data_atual = datetime.now().strftime("%d/%m/%Y")
    pdf.drawString(largura - 150, altura - 130, f"Data: {data_atual}")

    # Dados do Cliente
    y_cliente = altura - 200
    pdf.setFillColor(COR_CINZA)
    pdf.setStrokeColor(COR_AZUL_CLARO)
    pdf.setLineWidth(1)
    pdf.roundRect(40, y_cliente, largura - 80, 50, 5, fill=True, stroke=True)

    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y_cliente + 30, "Dados do Cliente:")
    pdf.setFillColor(COR_TEXTO)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y_cliente + 10, f"Nome: {nome}")
    pdf.drawString(300, y_cliente + 10, f"Email: {email if email else 'Não informado'}")

    # Tabela de Serviços
    y_tabela = y_cliente - 40
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y_tabela, "Serviços Orçados")
    pdf.drawString(largura - 150, y_tabela, "Valor")
    pdf.line(50, y_tabela - 5, largura - 50, y_tabela - 5)

    y_tabela -= 25
    y_tabela = desenhar_itens_tabela(pdf, itens, 50, y_tabela, "ORÇAMENTO", altura_final=130)

    # Condições de Pagamento e Total
    y_valor = y_tabela - 50
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y_valor + 20, "Condições de Pagamento:")
    pdf.setFillColor(COR_TEXTO)
    pdf.setFont("Helvetica", 11)
    pagamento_texto = f"{forma_pagamento} ({parcela})" if parcela else (forma_pagamento if forma_pagamento else "A combinar")
    pdf.drawString(50, y_valor, pagamento_texto)

    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.roundRect(largura - 250, y_valor - 20, 200, 60, 5, fill=True, stroke=False)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(largura - 235, y_valor + 20, "Valor Total:")
    pdf.setFillColor(COR_AMARELO)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(largura - 150, y_valor - 5, f"R$ {formatar_moeda(total_itens(itens))}")

    # Validade
    pdf.setFillColor(COR_TEXTO)
    pdf.setFont("Helvetica-Oblique", 10)
    pdf.drawCentredString(largura / 2, y_valor - 80, "Este orçamento é válido por 15 dias a partir da data de emissão.")

    pdf.save()
    return buffer.getvalue()

def _novo_orcamento():
    carrinho.limpar_lista("orcamento")
    st.session_state.nome_orc = ""
    st.session_state.email_orc = ""
    st.session_state.pag_orc = None

def renderizar():
    col1, col2 = st.columns([2, 1])
    catalogo = carregar_json(ARQUIVO_CATALOGO)

    with col1:
        nome = st.text_input("Nome do cliente:", key="nome_orc").strip()
        email = st.text_input("Email do cliente (opcional):", key="email_orc").strip()

        forma_pagamento = st.selectbox(
            "Forma de pagamento sugerida:",
            ["Pix/Dinheiro", "Débito", "Crédito à vista", "Crédito parcelado"],
            index=None, key="pag_orc"
        )

        parcela = None
        if forma_pagamento == "Crédito parcelado":
            parcela = st.selectbox("Quantidade de parcelas", [f"{n}x" for n in range(2, 13)], index=None, key="parc_orc")

        carrinho.formulario_servico("orcamento", catalogo)

    with col2:
        carrinho.resumo("orcamento", "Resumo do Orçamento")

    st.divider()

    if st.button("Gerar Orçamento em PDF", key="btn_orc", type="primary", width="stretch"):
        itens = st.session_state.itens_orcamento
        if nome and itens:
            pdf = gerar_pdf_orcamento(nome, email, forma_pagamento, parcela, itens)
            carrinho.atualizar_catalogo(catalogo, itens)
            salvar_json(catalogo, ARQUIVO_CATALOGO)

            st.success("Orçamento gerado!")
            st.download_button("Baixar Orçamento PDF", pdf, f"Orcamento_{nome}.pdf", mime="application/pdf",
                               key="dl_orc_final", on_click="ignore")
            st.button("🆕 Novo orçamento", key="novo_orc", on_click=_novo_orcamento)
        else:
            st.warning("Preencha o Nome e adicione pelo menos um serviço.")
