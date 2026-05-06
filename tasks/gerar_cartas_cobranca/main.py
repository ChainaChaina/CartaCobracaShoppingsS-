from tasks.gerar_cartas_cobranca.bd import boletos, cadastro, buscar_cnpjs_internos
from tasks.gerar_cartas_cobranca.novo_generate import agrupar_por_contrato, gerar_pdf_inadimplencia
'''from bd import boletos, cadastro, buscar_cnpjs_internos
from novo_generate import agrupar_por_contrato, gerar_pdf_inadimplencia'''
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from monday import MondayClient
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

api_key = 'eyJhbGciOiJIUzI1NiJ9.eyJ0aWQiOjU3NjI3ODU2NCwiYWFpIjoxMSwidWlkIjo3MjQ5NDA4MCwiaWFkIjoiMjAyNS0xMC0yMFQxOTo0NjozNS4wMDBaIiwicGVyIjoibWU6d3JpdGUiLCJhY3RpZCI6NjUyNjk3OCwicmduIjoidXNlMSJ9.b2oCMdCIXjO2QumRYbbaVbF54byG40MV64viXMg3tZU'
client = MondayClient(api_key)


# --------- EMAIL SETTINGS --------
# Outlook SMTP settings
smtp_server = "smtp.office365.com"
port = 587  # TLS port for Outlook
sender_email = {'SVS_VSSC_TERESINA': "financeirosrp@sacavalcante.com.br", 'SVS_VSSC_MESTREALVARO': "cobranca.sma@sacavalcante.com.br"}
password = {'SVS_VSSC_TERESINA': "Caw04453", 'SVS_VSSC_MESTREALVARO': "Pe?@uuVe#x?gn3QF76x9k"}



def carta_cobranca(banco, vencimento_referencia, correlativo_referencia, contrato_referencia, num_carta, shopping, correlativo_id):
    registros_por_contrato = agrupar_por_contrato(boletos(banco, correlativo_referencia, vencimento_referencia, contrato_referencia))  
    cadastros_vs =   cadastro(banco)
    cnpjs_internos = buscar_cnpjs_internos()


    # correlativos por contrato
    for contrato in registros_por_contrato:

        # ------------- CADASTROS -------------
        campos_cadastro = [
                "luc", "contrato", "tipo_pessoa", "documento", "nome_fantasia", "qualificacao",
            "pessoa", "endereco", "bairro", "cidade", "uf", "contato", "contato2", "celular",
            "celular2", "email", "cep", "inscricao_estadual", "inscricao_municipal",
            "inicio_participacao", "fim_participacao", "rk"
            ]

        # organiza cadastros por contrato
        contratos_dict = defaultdict(list)
        for linha in cadastros_vs:
            linha_sem_area = linha[:1] + linha[2:]  # remove 'area'
            contratos_dict[linha[2]].append(dict(zip(campos_cadastro, linha_sem_area)))

        cadastros_contrato_atual = contratos_dict.get(contrato)
        if not cadastros_contrato_atual:
            continue
        
        # Filtra CNPJs internos
        if any(c["documento"].strip().replace('.', '').replace('/', '').replace('-', '') in cnpjs_internos for c in cadastros_contrato_atual):
            continue
        
        # define locatário, fiadores e coleta email
        fiadores =  []
        locatario_nome = None
        luc = None
        nome_fantasia = None

        for cadastro_item in cadastros_contrato_atual:
            # print(cadastro_item)
            if 'L' in str(cadastro_item['qualificacao']).strip():
                locatario_nome = str(cadastro_item['pessoa']).strip()
                # Coleta o email do locatário

            if 'F' in str(cadastro_item['qualificacao']).strip():
                fiadores.append(str(cadastro_item['pessoa']).strip())

            # Define LUC e Nome Fantasia apenas uma vez (assume que é o mesmo para todas as linhas de cadastro do mesmo contrato)
            if not luc:
                luc = str(cadastro_item['luc']).strip()
            if not nome_fantasia:
                nome_fantasia = str(cadastro_item['nome_fantasia']).strip()
                
        if locatario_nome is None:
            print(f"Aviso: Locatário não encontrado para o contrato {contrato}. Pulando.")
            continue

        contrato_nome = f"{luc}-{nome_fantasia}"

        # ------------- VALORES (USANDO DECIMAL) -------------
        linhas_da_tabela = []
        # Zera os totais usando Decimal para precisão monetária
        valor_total_aluguel = Decimal('0.00')
        valor_total_encargo = Decimal('0.00')
        valor_total_fundo = Decimal('0.00')
        valor_total_outros = Decimal('0.00')
        valor_total = Decimal('0.00')
        zero = Decimal('0.00')

        for correlativo in registros_por_contrato[contrato]:
            data_vencimento = correlativo[6] # DataVencimentoAtualizada (índice 6)

            # --- Tratamento de data e extração de Competência ---
            if data_vencimento is None:
                print(f"Aviso: Data de vencimento nula para o contrato {contrato}. Correlativo: {correlativo[2]}. Pulando registro.")
                continue 
            
            if isinstance(data_vencimento, str):
                try:
                    # O ReportLab aceita objetos datetime
                    data_vencimento = datetime.strptime(data_vencimento.split(' ')[0], '%Y-%m-%d').date()
                except ValueError:
                    print(f"Aviso: Data de vencimento ('{data_vencimento}') é uma string inválida para o contrato {contrato}. Correlativo: {correlativo[2]}. Pulando registro.")
                    continue

            # Data de vencimento formatada
            competencia = data_vencimento.strftime("%m/%Y") 
            vencimento_atualizado = data_vencimento.strftime("%d/%m/%Y")
            
            # Converte para Decimal
            valor_devido = Decimal(str(correlativo[8]))

            valor_total += valor_devido
            
            grupo_contas = str(correlativo[0]).strip()

            if grupo_contas == 'ALUGUEL':
                # Passa o Decimal diretamente, a função formatar_moeda_br o converterá para string formatada na tabela
                linhas_da_tabela.append([competencia, vencimento_atualizado, valor_devido, zero, zero, zero, valor_devido])
                valor_total_aluguel += valor_devido
            elif grupo_contas == 'CONDOMINIO':
                linhas_da_tabela.append([competencia, vencimento_atualizado, zero, valor_devido, zero, zero, valor_devido])
                valor_total_encargo += valor_devido
            elif grupo_contas == 'FUNDO':
                linhas_da_tabela.append([competencia, vencimento_atualizado, zero, zero, valor_devido, zero, valor_devido])
                valor_total_fundo += valor_devido
            elif grupo_contas == 'MULTAS':
                linhas_da_tabela.append([competencia, vencimento_atualizado, zero, zero, zero, valor_devido, valor_devido])
                valor_total_outros += valor_devido
            else:
                # Trata outros grupos como "Outros"
                linhas_da_tabela.append([competencia, vencimento_atualizado, zero, zero, zero, valor_devido, valor_devido])
                valor_total_outros += valor_devido

        # adiciona a linha de Total 
        linhas_da_tabela.append([
            "**Total**", 
            "", 
            valor_total_aluguel, 
            valor_total_encargo, 
            valor_total_fundo, 
            valor_total_outros, 
            valor_total
        ])

        # gera pdf
        caminho_pdf = f"C:/RPA/rpa-serasa/inclusao-cartas-cobranca/cartas/cartadecobranca.pdf"
        nome_arquivo_pdf = f"cartadecobranca.pdf"


        # ------------- LÓGICA DE ENVIO DE EMAIL -------------
        
        email = ''
        receiver_list = []

        for cadastro_item in cadastros_contrato_atual:
            if email == cadastro_item['email'].strip():
                continue
            
            email = cadastro_item['email'].strip()
            if email:
                if ';' in email:
                    lista_emails = str(email).split(';')
                    for email in lista_emails:
                        receiver_list.append(email)
                else:
                    receiver_list.append(email)
        if receiver_list:
            print('vai enviar')
            gerar_pdf_inadimplencia(caminho_pdf, linhas_da_tabela, locatario_nome, fiadores, contrato_nome, num_carta, shopping)
            body = f"""
            Prezado(a),

            Em anexo, segue a Carta de Cobrança referente aos débitos em aberto do Contrato de Locação {contrato_nome} no Shopping {shopping}.
            Por favor, providencie a regularização imediata do pagamento.
            Caso o pagamento já tenha sido efetuado, por favor, desconsidere este e-mail.

            Atenciosamente,
            ADMINISTRAÇÃO
            Shopping {shopping}
            """

            # envio de e-mail
            '''try:
                # Create message
                message = MIMEMultipart()
                message["From"] = sender_email[banco]
                message["To"] = ", ".join(receiver_list)
                print(f"Enviando email para: {message['To']}")
                message["Subject"] = f"Notificação de Débito - Contrato {contrato_nome}"
                message.attach(MIMEText(body, "plain"))

                try:
                    with open(caminho_pdf, "rb") as attachment:
                        # Criar objeto MIMEBase
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(attachment.read())
                    
                    # Codificar o arquivo em base64
                    encoders.encode_base64(part)
                    
                    # Adicionar header com o nome do arquivo
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename= {nome_arquivo_pdf}",
                    )
                    
                    # Anexar ao email
                    message.attach(part)
                    
                except FileNotFoundError:
                    print(f"Arquivo não encontrado: {caminho_pdf}")

                # envio
                server = smtplib.SMTP(smtp_server, port)
                server.starttls()
                server.login(sender_email[banco], password[banco])
                server.sendmail(sender_email[banco], receiver_list, message.as_string())
                print("Email sent successfully!")
                return True
            except Exception as e:
                client.updates.create_update(correlativo_id, 'Erro técnico ao enviar e-mail.')
                print(f"Error: {e}")
            finally:
                server.quit()
            print(receiver_list)
        else:
            client.updates.create_update(correlativo_id, 'Não foi possível enviar a carta de cobrança, contrato não possui e-mail cadastrado no VS.')
            return False'''

