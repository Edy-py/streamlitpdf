from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
import os

# Cores da Identidade Visual
COR_AZUL_ESCURO = colors.HexColor("#062356")
COR_AZUL_CLARO = colors.HexColor("#008FD3")
COR_AMARELO = colors.HexColor("#FFEA00")
COR_CINZA = colors.HexColor("#F0F0F0")
COR_TEXTO = colors.HexColor("#333333")

LOGO = "midia/logo_nova.png"

Y_MINIMO = 50  # Menor linha de base permitida, acima do rodapé (que vai até 43)

def formatar_moeda(valor):
    """Garante o formato brasileiro: 1.500,00"""
    return f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def desenhar_cabecalho_rodape(pdf, titulo_documento):
    largura, altura = A4
    
    # Cabeçalho
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.rect(0, altura - 100, largura, 100, fill=True, stroke=False)
    pdf.setFillColor(COR_AMARELO)
    pdf.rect(0, altura - 105, largura, 5, fill=True, stroke=False)

    if os.path.exists(LOGO):
        try:
            pdf.drawImage(LOGO, 30, altura - 90, width=140, height=75, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass
            
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(190, altura - 40, "EDSON PORTÕES")
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(190, altura - 60, "FABRICAÇÃO, INSTALAÇÃO E MANUTENÇÃO")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(190, altura - 80, "CNPJ: 35.778.201/0001-07  |  Telefone: (61) 98560-1644")

    # Título
    pdf.setFillColor(COR_AZUL_CLARO)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(largura / 2, altura - 145, titulo_documento)
    
    # Rodapé
    pdf.setFillColor(COR_AZUL_ESCURO)
    pdf.rect(0, 0, largura, 40, fill=True, stroke=False)
    pdf.setFillColor(COR_AMARELO)
    pdf.rect(0, 40, largura, 3, fill=True, stroke=False)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(largura / 2, 15, "Edson Portões - Qualidade e segurança para sua casa")

def desenhar_texto_com_quebra(pdf, texto, x, y, max_width, fonte="Helvetica", tamanho=12, leading=16):
    pdf.setFillColor(COR_TEXTO)
    text_object = pdf.beginText(x, y)
    text_object.setFont(fonte, tamanho)
    text_object.setLeading(leading)

    linhas = texto.split('\n')
    for linha in linhas:
        palavras = linha.split(' ')
        linha_atual = ""
        for palavra in palavras:
            if pdf.stringWidth(linha_atual + " " + palavra, fonte, tamanho) < max_width:
                linha_atual += " " + palavra
            else:
                text_object.textLine(linha_atual.strip())
                linha_atual = palavra
        text_object.textLine(linha_atual.strip())
    
    pdf.drawText(text_object)
    return text_object.getY()

def descricao_item(item):
    """Texto do serviço, com quantidade e valor unitário quando houver mais de um."""
    quantidade = item.get("quantidade", 1)
    if quantidade == 1:
        return item["servico"]
    return f"{quantidade}x {item['servico']} (R$ {formatar_moeda(item['valor_unitario'])} cada)"

def quebrar_linhas(texto, max_width, fonte, tamanho):
    """Divide o texto em linhas que cabem em max_width, cortando palavras maiores que a linha."""
    def cabe(trecho):
        return stringWidth(trecho, fonte, tamanho) <= max_width

    paragrafos = [p.strip() for p in texto.splitlines() if p.strip()]
    if len(paragrafos) > 1:
        return [linha for p in paragrafos for linha in quebrar_linhas(p, max_width, fonte, tamanho)]
    if cabe(texto):
        return [texto]

    linhas = []
    linha_atual = ""
    for palavra in texto.split():
        candidata = f"{linha_atual} {palavra}" if linha_atual else palavra
        if cabe(candidata):
            linha_atual = candidata
            continue
        if linha_atual:
            linhas.append(linha_atual)
        while not cabe(palavra):
            corte = 1
            while cabe(palavra[:corte + 1]):
                corte += 1
            linhas.append(palavra[:corte])
            palavra = palavra[corte:]
        linha_atual = palavra
    linhas.append(linha_atual)
    return linhas

def desenhar_itens_tabela(pdf, itens, x, y, titulo_documento, altura_final):
    """Desenha os itens (descrição e valor) a partir de y, criando novas páginas quando preciso.

    altura_final é o espaço que o conteúdo após a tabela ocupa abaixo do y retornado.
    """
    largura, altura = A4
    fonte, tamanho, leading = "Helvetica", 11, 14
    x_valor = largura - 150
    x_texto = x + stringWidth("• ", fonte, tamanho)
    y_topo = altura - 180

    def preparar_estilo():
        pdf.setFillColor(COR_TEXTO)
        pdf.setFont(fonte, tamanho)
        pdf.setStrokeColor(COR_CINZA)
        pdf.setLineWidth(0.5)

    def nova_pagina():
        pdf.showPage()
        desenhar_cabecalho_rodape(pdf, titulo_documento)
        preparar_estilo()
        return y_topo

    preparar_estilo()
    for item in itens:
        linhas = quebrar_linhas(descricao_item(item), x_valor - 10 - x_texto, fonte, tamanho)

        # Mantém o item inteiro na mesma página, a não ser que ele não caiba nem em uma página vazia
        altura_extra = leading * (len(linhas) - 1)
        if y - altura_extra < Y_MINIMO and (y < Y_MINIMO or y_topo - altura_extra >= Y_MINIMO):
            y = nova_pagina()

        for i, linha in enumerate(linhas):
            if i > 0:
                y -= leading
                if y < Y_MINIMO:
                    y = nova_pagina()
            if i == 0:
                pdf.drawString(x, y, f"• {linha}")
                pdf.drawString(x_valor, y, f"R$ {formatar_moeda(item['valor'])}")
            else:
                pdf.drawString(x_texto, y, linha)
        pdf.line(x, y - 5, largura - x, y - 5)
        y -= 20

    if y - altura_final < Y_MINIMO:
        y = nova_pagina()
    return y
