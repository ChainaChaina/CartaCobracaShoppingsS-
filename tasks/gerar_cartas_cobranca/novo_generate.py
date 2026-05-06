from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, Preformatted
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.graphics.shapes import Drawing, Line
from reportlab.lib.units import cm, inch 
from typing import List, Tuple, Dict, Any
from datetime import datetime
from decimal import Decimal




def draw_horizontal_line(width, line_width=0.5, color=colors.grey):
    """Cria um objeto Drawing com uma linha horizontal centrada."""
    d = Drawing(width, 1) 
    line = Line(0, 0.9, width, 0.9) 
    line.strokeWidth = line_width
    line.strokeColor = color
    d.add(line)
    return d

def criar_cabecalho_tabela(nome_empresa, shopping_name):
    """
    Cria a tabela do cabeçalho com o título da empresa e o nome do shopping.
    """
    styles = getSampleStyleSheet()
    shopping_name = 'Shopping ' + shopping_name


    paragrafo_empresa = Paragraph(f'<font name=Helvetica-Bold>{nome_empresa}</font>', styles['Normal'])
    titulo = [
        [paragrafo_empresa, Paragraph("", styles['Heading2'])], 
        [draw_horizontal_line(width=260), Paragraph("", styles['Normal'])], 
        [Paragraph(shopping_name, styles['Normal'])], # Nome do Shopping
        [draw_horizontal_line(width=260), Paragraph("", styles['Normal'])], 
    ]

    titulo_post = Table(titulo, colWidths=[3.7*inch, 2.5*inch])
    
    titulo_post.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'), 
        ('VALIGN', (0, 0), (-1, -1), 'TOP'), 
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('GRID', (0, 0), (-1, -1), 0, colors.white), 
    ]))
    return titulo_post

# --- Implementação do Rodapé Fixo ---

def desenhar_rodape(canvas_obj, doc):
    """
    Desenha o rodapé fixo em cada página, incluindo informações de contato 
    do Shopping  e numeração de página.
    """
    canvas_obj.saveState()
    
    # Coordenadas e Margens
    largura_util = doc.width + doc.leftMargin # Borda direita do conteúdo
    x_pos_esq = doc.leftMargin
    
    # Posição Y (Altura da base do rodapé)
    y_base = 0.7 * inch # Altura onde o rodapé começa

    # --- 1. Linha Divisória Superior do Rodapé ---
    canvas_obj.setStrokeColor(colors.grey)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(doc.leftMargin, y_base + 60, largura_util, y_base + 60)

    # --- 2. Informações de Contato (Rodapé Principal) ---
    
    canvas_obj.setFont("Helvetica-Bold", 9)
    canvas_obj.drawCentredString(largura_util / 2 + x_pos_esq / 2, y_base + 50, "SHOPPING RIO POTY")
    
    canvas_obj.setFont("Helvetica", 8)
    
    # Endereço
    endereco = "AV MARECHAL CASTELO BRANCO, n.º 911 - Bairro: PORENQUANTO - Cidade: TERESINA - Estado: PI - CEP: 64003-087" 
    canvas_obj.drawCentredString(largura_util / 2 + x_pos_esq / 2, y_base + 40, endereco)
    
    # Contato (Telefone | E-mail)
    contato_email = "Telefone: (86)3122-6010 | E-mail: financeirosrp@sacavalcante.com.br" 
    canvas_obj.drawCentredString(largura_util / 2 + x_pos_esq / 2, y_base + 30, contato_email)

    # Site
    site = "Site: www.shoppingriopoty.com.br"
    canvas_obj.drawCentredString(largura_util / 2 + x_pos_esq / 2, y_base + 20, site)

    # --- 3. Metadados e Numeração de Página (Linha Inferior) ---
    
    # Código (Esquerda)
    codigo_rodape = "_CRB_C1_SaCavalcante (2.0)"
    canvas_obj.setFont("Helvetica", 7)
    canvas_obj.drawString(x_pos_esq, y_base - 5, codigo_rodape) 

    # Data/Hora e Página (Direita)
    data_hora_rodape = datetime.now().strftime("%d/%m/%Y %H.%M")
    
    # Numeração de página
    pagina_rodape = "Página %d de %d" % (doc.page, doc.pages_total)
    
    # Desenha Data/Hora
    canvas_obj.drawRightString(largura_util, y_base + 5, data_hora_rodape)
    # Desenha Numeração de Página
    canvas_obj.drawRightString(largura_util, y_base - 5, pagina_rodape)

    canvas_obj.restoreState()


# --- Template Customizado para Numeração de Páginas ---

class MyDocTemplate(SimpleDocTemplate):
    """
    Template customizado que permite o uso de onFirstPage/onLaterPages
    para desenhar o rodapé e, mais importante, calcular o número total de páginas.
    """
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)
        self.pages_total = 1 
        self._on_page_func = self._handle_on_page
        
    def _handle_on_page(self, canvas_obj, doc):
        """Função que chama o desenhar_rodape, passando o objeto doc."""
        desenhar_rodape(canvas_obj, self)

    def afterBuild(self, story):
        """Chamado após a construção do PDF para calcular o total de páginas."""
        # Define o total de páginas
        self.pages_total = self.page 
        # O ReportLab garante que o rodapé seja redesenhado com o total de páginas correto.


# --- 3. Funções de Lógica (Mantidas) ---

def agrupar_por_contrato(dados: List[Tuple[Any, ...]]) -> Dict[str, List[Tuple[Any, ...]]]:
    """Agrupa os registros pelo número do contrato, que está no índice 1."""
    registros_agrupados: Dict[str, List[Tuple[Any, ...]]] = {}
    CONTRATO_INDEX = 1
    for registro in dados:
        numero_contrato = registro[CONTRATO_INDEX]
        if numero_contrato not in registros_agrupados:
            registros_agrupados[numero_contrato] = []
        registros_agrupados[numero_contrato].append(registro)
    return registros_agrupados


# --- 4. Função Principal de Geração de PDF (Atualizada com correção de layout) ---

def gerar_pdf_inadimplencia(nome_arquivo, linhas_da_tabela, nome_locatario, fiadores, contrato_nome, num_carta, shopping):
    """Gera o PDF de inadimplência com o rodapé implementado e correção de layout da tabela."""
    
    # 1. Configuração do Documento
    doc = MyDocTemplate(nome_arquivo, pagesize=A4, 
                         rightMargin=72, 
                         leftMargin=72, 
                         topMargin=72, 
                         # Margem inferior aumentada para acomodar o rodapé
                         bottomMargin=1.5 * inch) 
    
    # 2. Atribuição das funções de callback do rodapé
    doc.onFirstPage = doc._handle_on_page
    doc.onLaterPages = doc._handle_on_page
    
    styles = getSampleStyleSheet()
    Story = []

    # ---------------------------- CABEÇALHO ----------------------------

    Story.append(criar_cabecalho_tabela('SÁ CAVALCANTE', shopping))

    # Data e Referência
    data_hoje = datetime.now().strftime("%d/%m/%Y")
    data_ref_texto = f"Serra, {data_hoje} <br/>Ref.: Inadimplemento - Contrato de Locação -<br/><u>{contrato_nome}</u>"
    data_ref = Paragraph(data_ref_texto, styles['Normal'])

    # Tabela para alinhar a data/ref à direita
    # CORREÇÃO: Ajustando as larguras da tabela de data/referência para caber na página (A4 - 2x72pt = ~6.27 inch)
    data_ref_tabela = Table(
        [[Paragraph("", styles['Normal']), data_ref]], 
        colWidths=[3.5 * inch, 3.0 * inch] 
    )
    data_ref_tabela.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'), 
        ('VALIGN', (1, 0), (1, 0), 'TOP'),
        ('GRID', (0, 0), (-1, -1), 0, colors.white),
    ]))
    Story.append(data_ref_tabela)
    Story.append(Spacer(1,20))
    Story.append(Paragraph("<br/>", styles['Normal']))

    # Destinatário e Fiadores
    texto_fiador = ''.join(f'C/C.: {fiador}<br/>' for fiador in fiadores)

    if num_carta == 1:
        destinatario_texto = f"<b>A<br/>**{nome_locatario.upper()}**</b><br/>A/C.: Representante não cadastrado.<br/>{texto_fiador}<br/><br/>Prezado(a) Senhor(a),<br/>Fazemos referência ao contrato de locação celebrado entre V.Sas e a no âmbito do Shopping {shopping}, para informar que não identificamos pagamento dos boletos cujo os vencimentos, referências e competências encontram-se discrimidatas abaixo."
    else:
        destinatario_texto = f"<b>A<br/>**{nome_locatario.upper()}**</b><br/>A/C.: Representante não cadastrado.<br/>{texto_fiador}<br/><br/>Prezado(a) Senhor(a),<br/>Fazemos referência ao contrato de locação celebrado entre V.Sas. na qualidade de Locatário, a na qualidade de Locador no âmbito do Shopping {shopping} ('Contrato'), e o(s) Fiador(es) supracitado(s), para informar que, não obstante a notificação acerca do inadimplemento, datada de 12/11/2025, permanecemos sem identificar o pagamento do(s) boleto(s) a seguir."

    destinatario = Paragraph(destinatario_texto, styles['Normal'])
    Story.append(destinatario)
    Story.append(Paragraph("<br/>", styles['Normal'])) 
    Story.append(Spacer(1,20))
    
    # ---------------------------- TABELA DE DÉBITOS ----------------------------
    
    cabecalho = ["Comp.", "Venc.", "Aluguel", "Encargo", "Fundo", "Outros", "Total"]
    dados = [cabecalho] + linhas_da_tabela

    # Função de Formatação: Garante que os valores monetários sejam formatados para BR (1.234,56)
    def formatar_moeda_br(valor):
        # Garante que números sejam tratados como Decimal para formatação uniforme
        if isinstance(valor, (float, Decimal)):
            # Formatação: 1.234,56
            # O .replace é necessário porque float/Decimal usam '.' como separador decimal em Python
            return "{:,.2f}".format(Decimal(str(valor))).replace(",", "X").replace(".", ",").replace("X", ".")
        return str(valor)

    dados_formatados = []
    for linha in dados:
        nova_linha = []
        # Formata colunas de 3 a 7 (Aluguel, Encargo, Fundo, Outros, Total)
        for i, celula in enumerate(linha):
            # Se for uma linha de valor (índices 2 a 6) e o valor for numérico, formata
            # Note: O ReportLab aceita números, mas o formatar_moeda_br garante a formatação BR
            if i >= 2 and i <= 6:
                nova_linha.append(formatar_moeda_br(celula))
            else:
                # Mantém a formatação original (incluindo **Total** e datas)
                nova_linha.append(str(celula))
        dados_formatados.append(nova_linha)

    # CORREÇÃO CRÍTICA DE LAYOUT (Reintroduzida): Definindo larguras das colunas para que a tabela caiba
    col_widths = [
        0.8 * inch, # Comp.
        1.0 * inch, # Venc.
        1.1 * inch, # Aluguel
        1.1 * inch, # Encargo
        0.8 * inch, # Fundo
        1.0 * inch, # Outros
        1.2 * inch  # Total
    ]
    t = Table(dados_formatados, colWidths=col_widths) # Tabela com larguras definidas
    
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey), 
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke), 
        ('ALIGN', (0, 0), (1, -1), 'CENTER'),  # Alinha Comp. e Venc. ao centro
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'), # CORREÇÃO: Alinha valores monetários à direita (colunas 3 a 7)
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), 
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black), 
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey), 
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'), 
    ]))

    Story.append(t)
    
    # --- Conteúdo de Encerramento (Corpo do Documento) ---
    Story.append(Paragraph("<br/>", styles['Normal'])) 
    # CORREÇÃO DE LAYOUT: Aumenta o espaço pós-tabela para forçar a quebra de página mais cedo
    Story.append(Spacer(1,20)) 
    if num_carta == 1:
        Story.append(Paragraph("Solicitamos a pronta regularização de tal pagamento.<br/>Caso o referido boleto já tenha sido pago, solicitamos que a presente seja desconsiderada.<br/>Permanecemos à inteira disposição de V.Sas. para prestar quaisquer esclarecimentos adicionais que se fizerem necessários.", styles['Normal']))
    else:
        texto_medidas_cabiveis = (
        "Ressaltamos que a ausência de pagamento caracteriza inadimplência contratual, "
        "de ensejará a adoção das medidas cabíveis.<br/>"
        "Caso o referido boleto já tenha sido pago, solicitamos que a presente seja desconsiderada.<br/>"
        "Permanecemos à inteira disposição de V.Sas. para prestar quaisquer esclarecimentos adicionais que se fizerem necessários."
        )
        Story.append(Paragraph(texto_medidas_cabiveis, styles['Normal']))
    # CORREÇÃO DE LAYOUT: Ajusta o Spacer final
    Story.append(Spacer(1,20)) 
    Story.append(Paragraph("Atenciosamente,", styles['Normal']))
    Story.append(Paragraph(f"ADMINISTRAÇÃO<br/>Shopping {shopping}", styles['Normal']))

    # 5. Construir o documento
    doc.build(Story)
    print(f"PDF '{nome_arquivo}' gerado com sucesso!")

