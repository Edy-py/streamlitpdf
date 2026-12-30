"""Formulário e lista de serviços compartilhados pelas abas de orçamento e recibo."""
from uuid import uuid4

import streamlit as st

from pdf_utils import descricao_item, formatar_moeda

NOVO_SERVICO = "-- Digitar Novo Serviço --"

def criar_item(servico, quantidade, valor_unitario):
    return {
        "id": uuid4().hex,
        "servico": servico.strip(),
        "quantidade": quantidade,
        "valor_unitario": valor_unitario,
        "valor": round(quantidade * valor_unitario, 2),
    }

def total_itens(itens):
    return sum(item["valor"] for item in itens)

def atualizar_catalogo(catalogo, itens):
    """Guarda no catálogo o valor unitário de cada serviço."""
    for item in itens:
        catalogo[item["servico"]] = item["valor_unitario"]

def _texto_tela(texto):
    """Mostra o texto em uma linha, sem que o Streamlit leia $ como fórmula."""
    return " ".join(texto.split()).replace("$", "\\$")

def _chave_valor(documento, servico):
    # A chave inclui o serviço: ao trocar de serviço, o campo assume o preço do novo
    return f"valor_{documento}_{servico}"

def _adicionar(documento):
    estado = st.session_state
    selecionado = estado[f"sel_{documento}"]
    servico = estado[f"nome_serv_{documento}"] if selecionado == NOVO_SERVICO else selecionado
    if not servico.strip():
        estado[f"erro_{documento}"] = "Escreva a descrição do serviço."
        return

    estado[f"itens_{documento}"].append(
        criar_item(servico, estado[f"qtd_{documento}"], estado[_chave_valor(documento, selecionado)]))

    # Limpa os campos para o próximo serviço
    estado[f"sel_{documento}"] = NOVO_SERVICO
    estado[f"nome_serv_{documento}"] = ""
    estado[f"qtd_{documento}"] = 1
    estado[_chave_valor(documento, NOVO_SERVICO)] = 0.0

def _salvar_edicao(documento, item):
    estado = st.session_state
    servico = estado[f"edit_nome_{item['id']}"]
    if not servico.strip():
        estado[f"erro_{documento}"] = "A descrição do serviço não pode ficar vazia."
        return
    novo = criar_item(servico, estado[f"edit_qtd_{item['id']}"], estado[f"edit_valor_{item['id']}"])
    item.update(novo, id=item["id"])

def _remover(documento, id_item):
    chave = f"itens_{documento}"
    st.session_state[chave] = [i for i in st.session_state[chave] if i["id"] != id_item]

def limpar_lista(documento):
    st.session_state[f"itens_{documento}"] = []

def formulario_servico(documento, catalogo):
    st.markdown("### Adicionar Serviços")
    selecionado = st.selectbox(
        "Selecione do Catálogo ou crie um novo:", [NOVO_SERVICO] + list(catalogo), key=f"sel_{documento}")

    if selecionado == NOVO_SERVICO:
        st.text_area("Descrição do serviço:", key=f"nome_serv_{documento}", height=80,
                     help="Coloque um serviço por vez, cada um com o seu valor.")

    col_qtd, col_valor = st.columns([1, 2])
    col_qtd.number_input("Quantidade:", min_value=1, step=1, key=f"qtd_{documento}")
    # O valor inicial só é informado para itens do catálogo; no serviço novo o campo começa em 0,00
    inicial = {} if selecionado == NOVO_SERVICO else {"value": max(0.0, float(catalogo[selecionado]))}
    col_valor.number_input("Valor unitário (R$):", min_value=0.0, step=50.0, format="%.2f",
                           key=_chave_valor(documento, selecionado), **inicial)

    st.button("➕ Adicionar serviço", key=f"add_{documento}", on_click=_adicionar, args=(documento,))
    erro = st.session_state.pop(f"erro_{documento}", None)
    if erro:
        st.error(erro)

def resumo(documento, titulo):
    """Lista os itens, com edição e remoção individuais."""
    st.markdown(f"### {titulo}")
    itens = st.session_state[f"itens_{documento}"]
    if not itens:
        st.info("Nenhum serviço adicionado.")
        return

    for item in itens:
        with st.expander(f"{_texto_tela(descricao_item(item))}: **R\\$ {formatar_moeda(item['valor'])}**"):
            with st.form(f"form_{item['id']}", border=False):
                st.text_area("Descrição:", value=item["servico"], key=f"edit_nome_{item['id']}", height=80)
                st.number_input("Quantidade:", min_value=1, step=1, value=item["quantidade"],
                                key=f"edit_qtd_{item['id']}")
                st.number_input("Valor unitário (R$):", min_value=0.0, step=50.0, format="%.2f",
                                value=item["valor_unitario"], key=f"edit_valor_{item['id']}")
                st.form_submit_button("💾 Salvar alteração", key=f"salvar_{item['id']}",
                                      on_click=_salvar_edicao, args=(documento, item))
            st.button("🗑️ Remover", key=f"remover_{item['id']}", on_click=_remover, args=(documento, item["id"]))

    st.markdown(f"**Total: R\\$ {formatar_moeda(total_itens(itens))}**")
    st.button("Limpar Lista", key=f"limpar_{documento}", on_click=limpar_lista, args=(documento,))
