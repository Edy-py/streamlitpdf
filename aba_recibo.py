from io import BytesIO
from uuid import uuid4

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

import carrinho
from carrinho import total_itens
from db import carregar_json, salvar_json, ARQUIVO_CATALOGO, ARQUIVO_HISTORICO
from pdf_utils import desenhar_cabecalho_rodape, desenhar_itens_tabela, desenhar_texto_com_quebra, formatar_moeda, COR_TEXTO, COR_CINZA, COR_AZUL_ESCURO, COR_AZUL_CLARO

def gerar_pdf_recibo(nome_pagador, data_recibo, itens):
    """Desenha o recibo e devolve os bytes do PDF."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    largura, altura = A4

    desenhar_cabecalho_rodape(pdf, "RECIBO")

    pdf.setFillColor(COR_TEXTO)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(largura - 150, altura - 130, f"Data: {data_recibo.strftime('%d/%m/%Y')}")

    str_total = formatar_moeda(total_itens(itens))

    pdf.setFillColor(COR_CINZA)
    pdf.setStrokeColor(COR_AZUL_CLARO)
    pdf.setLineWidth(1.5)
    pdf.roundRect(largura - 200, altura - 200, 150, 40, 5, fill=True, stroke=True)
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(largura - 125, altura - 188, f"R$ {str_total}")

    if len(itens) > 1:
        texto_base = f"Recebemos de {nome_pagador}, o valor de R$ {str_total} referente aos serviços descritos abaixo:"
    else:
        texto_base = f"Recebemos de {nome_pagador}, o valor de R$ {str_total} referente ao serviço descrito abaixo:"

    desenhar_texto_com_quebra(pdf, texto_base, 60, altura - 230, max_width=largura - 120, fonte="Helvetica", tamanho=12)

    y_tabela = altura - 280
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(60, y_tabela, "Serviços Prestados" if len(itens) > 1 else "Serviço Prestado")
    pdf.drawString(largura - 150, y_tabela, "Valor")
    pdf.line(60, y_tabela - 5, largura - 60, y_tabela - 5)

    y_tabela -= 25
    y_tabela = desenhar_itens_tabela(pdf, itens, 60, y_tabela, "RECIBO", altura_final=155)

    y_final = y_tabela - 30
    pdf.setFont("Helvetica", 10)
    pdf.drawString(60, y_final, "Para maior clareza, firmamos o presente recibo para que produza os seus efeitos legais.")

    meses = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    local_data = f"Brazlândia - DF, {data_recibo.day} de {meses[data_recibo.month]} de {data_recibo.year}."
    pdf.setFont("Helvetica-Oblique", 12)
    pdf.drawCentredString(largura / 2, y_final - 40, local_data)

    pdf.setStrokeColor(COR_AZUL_ESCURO)
    pdf.line(largura/2 - 120, y_final - 110, largura/2 + 120, y_final - 110)
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawCentredString(largura / 2, y_final - 125, "EDSON PORTÕES")

    pdf.save()
    return buffer.getvalue()

def salvar_no_historico(registro):
    """Grava o recibo; se o id já existir, atualiza o registro em vez de duplicar."""
    historico = carregar_json(ARQUIVO_HISTORICO)
    if not isinstance(historico, list):
        historico = []
    for i, existente in enumerate(historico):
        if existente.get("id") == registro["id"]:
            historico[i] = registro
            break
    else:
        historico.append(registro)
    salvar_json(historico, ARQUIVO_HISTORICO)

def _novo_recibo():
    carrinho.limpar_lista("recibo")
    for chave in ("recibo_pronto", "recibo_id", "nome_rec", "data_rec"):
        st.session_state.pop(chave, None)

def _corrigir_recibo():
    # Mantém o recibo_id: ao gerar de novo, o mesmo registro do histórico é atualizado
    pronto = st.session_state.pop("recibo_pronto")
    st.session_state.nome_rec = pronto["cliente"]
    st.session_state.data_rec = pronto["data"]

def _mostrar_recibo_pronto(pronto):
    st.success(f"Recibo de {pronto['cliente']} gerado e salvo no histórico!")
    st.download_button("Baixar Recibo PDF", pronto["pdf"], f"Recibo_{pronto['cliente']}.pdf",
                       mime="application/pdf", key="dl_rec", type="primary", on_click="ignore")
    st.button("🆕 Novo recibo", key="novo_rec", on_click=_novo_recibo)
    st.button("✏️ Corrigir este recibo", key="corrigir_rec", on_click=_corrigir_recibo)

def renderizar():
    if "recibo_pronto" in st.session_state:
        _mostrar_recibo_pronto(st.session_state.recibo_pronto)
        return

    col1, col2 = st.columns([2, 1])
    catalogo = carregar_json(ARQUIVO_CATALOGO)

    with col1:
        nome_pagador = st.text_input("Recebemos de (Nome do cliente):", key="nome_rec").strip()
        data_recibo = st.date_input("Data do recibo:", format="DD/MM/YYYY", key="data_rec")
        carrinho.formulario_servico("recibo", catalogo)

    with col2:
        carrinho.resumo("recibo", "Resumo do Recibo")

    st.divider()

    if st.button("Gerar Recibo em PDF e Salvar", key="btn_rec", type="primary", width="stretch"):
        itens = st.session_state.itens_recibo
        if nome_pagador and itens:
            pdf = gerar_pdf_recibo(nome_pagador, data_recibo, itens)
            carrinho.atualizar_catalogo(catalogo, itens)
            salvar_json(catalogo, ARQUIVO_CATALOGO)
            salvar_no_historico({
                "id": st.session_state.setdefault("recibo_id", uuid4().hex),
                "data": data_recibo.strftime("%Y-%m-%d"),
                "cliente": nome_pagador,
                "servicos": [i["servico"] for i in itens],
                "total": total_itens(itens)
            })
            st.session_state.recibo_pronto = {"pdf": pdf, "cliente": nome_pagador, "data": data_recibo}
            st.rerun()
        else:
            st.warning("Preencha o Nome e adicione pelo menos um serviço.")
