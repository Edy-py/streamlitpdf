# Edson Portões: Orçamentos e Recibos em PDF

Aplicação web que gera **orçamentos e recibos em PDF** e acompanha o faturamento da Edson Portões, empresa de fabricação, instalação e manutenção de portões. Basta preencher um formulário para obter um documento pronto para enviar ao cliente, com a identidade visual da empresa.

![Tela de recibo](docs/tela-recibo.png)

| PDF gerado | Dashboard |
|---|---|
| ![Recibo em PDF](docs/recibo-exemplo.png) | ![Dashboard](docs/dashboard.png) |

*Imagens com dados fictícios.*

## O que faz

- **Orçamentos** com dados do cliente, forma de pagamento e validade de 15 dias.
- **Recibos** com data, total e espaço para assinatura, salvos no histórico.
- **Lista de serviços** com quantidade e valor unitário, edição e remoção de cada item.
- **Catálogo automático:** serviços já usados ficam salvos com o último preço.
- **Dashboard** com faturamento total e mensal, cliente que mais gastou, cliente mais frequente, últimos serviços e exportação em CSV.

## Desafios resolvidos

- **Texto longo no PDF:** o ReportLab desenha em coordenadas fixas, e descrições longas passavam por cima do valor. O texto agora é medido na fonte usada, quebra em linhas e empurra o restante do documento.
- **Listas grandes:** quando os itens não cabem, o documento continua em uma nova página, com cabeçalho e rodapé, sem dividir o bloco de assinatura ou de total.
- **Faturamento duplicado:** cada recibo tem um identificador. Gerar de novo ou corrigir atualiza o mesmo registro, em vez de somar duas vezes.
- **Preço desatualizado na tela:** o Streamlit guarda o estado de cada campo, e o preço do serviço anterior permanecia ao trocar de serviço. O campo agora é vinculado ao serviço escolhido.

## Tecnologias

Python, Streamlit, ReportLab, pandas, unittest.

## Como executar

Requer Python 3.11 ou superior.

```bash
git clone https://github.com/Edy-py/streamlitpdf.git
cd streamlitpdf
python -m venv venv
venv\Scripts\activate        # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
streamlit run app_gera_pdf.py
```

Rode o comando na raiz do projeto, onde ficam a logo e os arquivos de dados.

Para rodar os testes:

```bash
python -m unittest discover -s tests -v
```

Os testes conferem a posição dos textos no PDF e simulam o uso das telas em uma pasta temporária, sem tocar nos dados reais.

## Estrutura

| Arquivo ou pasta | Conteúdo |
|---|---|
| `app_gera_pdf.py` | Entrada da aplicação e abas |
| `aba_orcamento.py` | Tela e PDF de orçamento |
| `aba_recibo.py` | Tela e PDF de recibo, gravação no histórico |
| `aba_dash.py` | Dashboard |
| `carrinho.py` | Formulário e lista de serviços, usados nas duas telas |
| `pdf_utils.py` | Identidade visual, quebra de linha e paginação |
| `db.py` | Leitura e gravação dos dados em JSON |
| `tests/` | Testes automatizados |
| `docs/` | Imagens usadas neste README |

## Limitações

- Os dados ficam em arquivos JSON locais, sem login, o que atende a um único usuário. Para uso em nuvem, os próximos passos são banco de dados e autenticação.
- O dashboard considera só os recibos; orçamentos não ficam no histórico.
- Ainda não há numeração de recibos, CPF/CNPJ do cliente, valor por extenso nem conversão de orçamento em recibo. Esses itens estão planejados.

## Autor

**Edílson Alves da Silva**, Ciência da Computação, Universidade Federal de Catalão (UFCAT).
