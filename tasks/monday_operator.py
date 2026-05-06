from monday import MondayClient
from datetime import datetime
import logging
import numpy as np
from tasks.bd import boletos_pagos, new_log
from tasks.gerar_cartas_cobranca.main import carta_cobranca
from datetime import datetime, timedelta
import holidays

# Constantes globais
api_key = 'eyJhbGciOiJIUzI1NiJ9.eyJ0aWQiOjU3NjI3ODU2NCwiYWFpIjoxMSwidWlkIjo3MjQ5NDA4MCwiaWFkIjoiMjAyNS0xMC0yMFQxOTo0NjozNS4wMDBaIiwicGVyIjoibWU6d3JpdGUiLCJhY3RpZCI6NjUyNjk3OCwicmduIjoidXNlMSJ9.b2oCMdCIXjO2QumRYbbaVbF54byG40MV64viXMg3tZU'


# IDs das colunas no board
BOARDS = {
    "SVS_VSSC_TERESINA": 18402914701,
    "SVS_VSSC_MESTREALVARO" : 18392191183,
    "SVS_VSSC_MONTSERRAT": 18408646223,
    }

shopping_carta = {
    "SVS_VSSC_TERESINA": "Rio Poty",
    "SVS_VSSC_MESTREALVARO": "Mestre Alvaro",
    "SVS_VSSC_MONTSERRAT": "Montserrat"
}

COLUMN_IDS = {
    "name": "name",
    "nome": "text_mkrhxcwe",
    "rubrica": "text_mkrh2b12",
    "status": "status",
    "vencimento_original": "data",
    "vencimento_atualizado": "date_mks9vp6f",
    "dias_em_debito": "text_mkrs25x",
    "valor": "numeric_mkrheqp5",
    "splitado": "text_mksdgycx",
    "correlativo_original": "text_mkwc90pn",
    "codigo_pai": "text_mkx6n1yn",
    "parcela": "text_mkxttjep"
}


def get_column_text(column_values, column_id):
    """Retorna o texto de uma coluna nos valores de coluna retornados pela API do Monday.

    column_values: lista de dicts retornada em 'column_values'
    column_id: id da coluna (string)
    """
    for cv in column_values:
        if cv.get('id') == column_id:
            # usualmente o texto está em 'text'
            return cv.get('text')
    return None


# Logger setup



def primeiro_dia_util_mes_seguinte(data_referencia: str, considerar_feriados: bool = False) -> str:
    """
    Calcula o primeiro dia útil do mês seguinte a partir de uma data de referência.
    
    Args:
        data_referencia: String no formato 'YYYY-MM-DD'
        considerar_feriados: Se True, considera feriados brasileiros
    
    Returns:
        String no formato 'YYYY-MM-DD' com o primeiro dia útil do mês seguinte
    """
    data = datetime.strptime(data_referencia, '%Y-%m-%d')
    
    # Calcular o primeiro dia do mês seguinte
    if data.month == 12:
        primeiro_dia = datetime(data.year + 1, 1, 1)
    else:
        primeiro_dia = datetime(data.year, data.month + 1, 1)
    
    # Obter feriados brasileiros se necessário
    br_holidays = holidays.Brazil(years=primeiro_dia.year) if considerar_feriados else []
    
    # Encontrar o primeiro dia útil
    while primeiro_dia.weekday() >= 5 or (considerar_feriados and primeiro_dia.date() in br_holidays):
        primeiro_dia += timedelta(days=1)
    
    return primeiro_dia.strftime('%Y-%m-%d')

def ultimo_dia_util_mes_atual(data_referencia: str, considerar_feriados: bool = False) -> bool:
    """
    Verifica se a data de referência é o último dia útil do mês atual.
    
    Args:
        data_referencia: String no formato 'YYYY-MM-DD'
        considerar_feriados: Se True, considera feriados brasileiros
        
    Returns:
        True se a data é o último dia útil do mês, False caso contrário
    """
    data = datetime.strptime(data_referencia, '%Y-%m-%d')
    
    # Calcular o último dia do mês atual
    if data.month == 12:
        ultimo_dia = datetime(data.year, 12, 31)
    else:
        # Primeiro dia do próximo mês menos 1 dia
        primeiro_dia_proximo = datetime(data.year, data.month + 1, 1)
        ultimo_dia = primeiro_dia_proximo - timedelta(days=1)
    
    # Obter feriados brasileiros se necessário
    br_holidays = holidays.Brazil(years=data.year) if considerar_feriados else []
    
    # Encontrar o último dia útil do mês (retroagindo do último dia)
    while ultimo_dia.weekday() >= 5 or (considerar_feriados and ultimo_dia.date() in br_holidays):
        ultimo_dia -= timedelta(days=1)
    
    # Verificar se a data de referência é igual ao último dia útil encontrado
    return data.date() == ultimo_dia.date()


def procura_grupo(banco, group_name):
    """Retorna o ID do grupo, se existir."""
    client = MondayClient(api_key)
    groups = client.groups.get_groups_by_board(BOARDS[banco])
    for grupo in groups['data']['boards'][0]['groups']:
        if grupo['title'] == group_name:
            return grupo['id']
    return None

def adiciona_correlativo(banco, group_name, correlativo):
    """Cria grupo (se necessário) e adiciona item com os dados do correlativo."""
    client = MondayClient(api_key)
    group_id = procura_grupo(banco, group_name)
    if group_id:
        print(f"Grupo já existente: {group_name}")
    else:
        new_group = client.groups.create_group(board_id=BOARDS[banco], group_name=group_name)
        group_id = new_group['data']['create_group']['id']
        print(f"Grupo criado: {group_name}")

    # Cria o item (linha) no grupo
    item = client.items.create_item(board_id=BOARDS[banco], group_id=group_id, item_name=correlativo['name'])
    item_id = item['data']['create_item']['id']

    '''# Define status inicial
    items_do_grupo = client.groups.get_items_by_group(board_id, group_id)['data']['boards'][0]['groups'][0]['items_page']['items']
    print(items_do_grupo)
    # verifica se algum item do grupo já está com status "A negativar" ou "Negativado"
    tem_itens_em_negativacao = any(
        item.get('column_values') and
        any(cv['id'] == 'status' and cv.get('text') in ['A negativar', 'Negativado'] for cv in item['column_values'])
        for item in items_do_grupo
    )
    status_inicial = "A negativar" if tem_itens_em_negativacao else "Em débito"'''
    status_inicial = "Em débito"
    # Calcula dias 
    vencimento = datetime.strptime(correlativo['vencimento_atualizado'], "%Y-%m-%d").date()
    hoje = datetime.now().date()
    dias_em_debito = str(np.busday_count(min(vencimento, hoje), max(vencimento, hoje)))

    # Define valores para cada coluna
    valores_colunas = {
        COLUMN_IDS['status']: status_inicial,
        COLUMN_IDS['vencimento_original']: {"date": correlativo['vencimento_original']},
        COLUMN_IDS['vencimento_atualizado']: {"date": correlativo['vencimento_atualizado']},
        COLUMN_IDS['nome']: correlativo['nome'],
        COLUMN_IDS['rubrica']: correlativo['rubrica'],
        COLUMN_IDS['valor']: float(correlativo['valor']),
        COLUMN_IDS['dias_em_debito']: dias_em_debito,
        COLUMN_IDS['splitado']: correlativo['splitado'],
        COLUMN_IDS['correlativo_original']: correlativo['correlativo_original'],
        COLUMN_IDS['codigo_pai']: correlativo['codigo_pai'],
        COLUMN_IDS['parcela']: correlativo['parcela']
    }

    client.items.change_multiple_column_values(
        board_id=BOARDS[banco],
        item_id=item_id,
        column_values=valores_colunas
    )

    # Adiciona um update
    client.updates.create_update(item_id, correlativo['update'])
    print(f"Item criado: {correlativo['name']} (id={item_id}) no grupo {group_name}")


        
def organiza_cards(banco):
    '''Envia cards com mais de 10 dias no status "Em débito" e cards com mais de 90 dias no status "Em negociação" para o status de "A negativar"
    '''
    client = MondayClient(api_key)
    grupos = client.groups.get_groups_by_board(BOARDS[banco])['data']['boards'][0]['groups']
    for grupo in grupos:
        itens = client.groups.get_items_by_group(BOARDS[banco], grupo['id'])['data']['boards'][0]['groups'][0]['items_page']['items']
        grupo_tratado = ''
        
        
        
        for item in itens:
            if grupo['title'] == grupo_tratado:
                continue
            colunas = client.items.fetch_items_by_id(item['id'])['data']['items'][0]['column_values']
            # obter valores por id (mais robusto que assumir índices)
            status = get_column_text(colunas, COLUMN_IDS['status'])

            # caso seja pago ou não tenha vencimento, é ignorado
            if status == 'Pago' or status == 'Erro':
                continue

            # pega as informações das colunas
            correlativo_id = item['id']
            correlativo_referencia = item['name']
            vencimento_referencia = get_column_text(colunas, COLUMN_IDS['vencimento_atualizado'])
            contrato_referencia = grupo['title']
            vencimento_atualizado = get_column_text(colunas, COLUMN_IDS['vencimento_atualizado'])
            data_de_envio_segunda_carta = primeiro_dia_util_mes_seguinte(vencimento_atualizado, True)
            shopping = shopping_carta[banco]
            vencimento = vencimento_atualizado

            # organiza correlativos de lojista em que não deve ser enviada a carta
            if status == 'Não enviar':
                print(f"{contrato_referencia} está como 'Não enviar'")
                verifica_grupo(banco, contrato_referencia, "Em débito", "Não enviar")
                # se o item atual foi atualizado pelo verifica_grupo, pular (status mudou)
                grupo_tratado = grupo['title']
                continue
                

            # calcula dias em débito
            vencimento = datetime.strptime(vencimento, "%Y-%m-%d").date()
            hoje = datetime.now().date()
            dias_em_debito = str(np.busday_count(min(vencimento, hoje), max(vencimento, hoje)))
            # caso já esteja atualizado
            dias_col_text = get_column_text(colunas, COLUMN_IDS['dias_em_debito'])
            if str(dias_em_debito) != str(dias_col_text):
                # altera valor de dias em débito no Monday
                client.items.change_multiple_column_values(
                    board_id=BOARDS[banco],
                    item_id=item['id'],
                    column_values={
                        COLUMN_IDS['dias_em_debito']: dias_em_debito,
                    })
                print(f"Dias em débito atualizado: item={item['name']} id={item['id']} dias={dias_em_debito}")

            # se deve ser enviado carta compilada (ultmo dia util do mes)
            '''hoje = datetime.now().strftime('%Y-%m-%d')
            if ultimo_dia_util_mes_atual(hoje, True) and "Em débito" == status:
                #if "Em débito" == status:
                # cria carta, envia e-mail com a mesma e muda status
                print(f"{contrato_referencia} deve enviar a primeira carta (ultimo dia util) (item={correlativo_referencia} id={correlativo_id})")

                if carta_cobranca(banco, vencimento_referencia, correlativo_referencia, contrato_referencia, 1, shopping, correlativo_id):
                    verifica_grupo(banco, contrato_referencia, "Em débito", "Primeira carta")
                else:
                    verifica_grupo(banco, contrato_referencia, "Em débito", "Erro")
                grupo_tratado = grupo['title']
                continue

            # se deve ser enviada a primeira carta (9 dias depois)
            #if int(dias_em_debito) >= 9 and "Em débito" == status:
            if "Em débito" == status:
                print(f"{contrato_referencia} deve enviar a primeira carta (9 dias) (item={correlativo_referencia} id={correlativo_id})")
                # cria carta, envia e-mail com a mesma e muda status
                if carta_cobranca(banco, vencimento_referencia, correlativo_referencia, contrato_referencia, 1, shopping, correlativo_id):
                    verifica_grupo(banco, contrato_referencia, "Em débito", "Primeira carta")
                else:
                    verifica_grupo(banco, contrato_referencia, "Em débito", "Erro")
                grupo_tratado = grupo['title']
                continue

            # se deve ser enviada a segunda carta (primeiro dia útil do mês seguinte)
            if "Primeira carta" == status and hoje == data_de_envio_segunda_carta:
                # cria carta, envia e-mail com a mesma e muda status
                if carta_cobranca(banco, vencimento_referencia, correlativo_referencia, contrato_referencia, 2, shopping, correlativo_id):
                    verifica_grupo(banco, contrato_referencia, "Primeira carta", "Segunda carta")
                else:
                    verifica_grupo(banco, contrato_referencia, "Primeira carta", "Erro")
                grupo_tratado = grupo['title']
'''




def correlativos_cadastrados_monday(banco):
    client = MondayClient(api_key)
    grupos = client.groups.get_groups_by_board(BOARDS[banco])['data']['boards'][0]['groups']
    correlativos_monday = []
    for grupo in grupos:
        itens = client.groups.get_items_by_group(BOARDS[banco], grupo['id'])['data']['boards'][0]['groups'][0]['items_page']['items']
        for item in itens:
            col_vals = client.items.fetch_items_by_id(item['id'])['data']['items'][0]['column_values']
            status = get_column_text(col_vals, COLUMN_IDS['status'])
            item['status'] = status
            if status == 'Pago':
                print(f"pulando item pago: {item.get('name')} id={item.get('id')}")
                continue
            correlativos_monday.append(item)
            print(f"Cadastrado: name={item.get('name')} id={item.get('id')} status={status}")

    return correlativos_monday
 
def mover_para_pago(correlativo_id, banco):
    print(f"mover_para_pago called for item_id={correlativo_id} banco={banco}")
    client = MondayClient(api_key)
    client.items.change_multiple_column_values(
            board_id=BOARDS[banco],
            item_id=correlativo_id,
            column_values={
            COLUMN_IDS['status']: 'Pago',
            })
    print(f"[PAGO] Correlativo {correlativo_id} atualizado para 'Pago'.")

def retirar_negativacao(correlativo_id, banco):
    client = MondayClient(api_key)
    client.items.change_multiple_column_values(
        board_id=BOARDS[banco],
        item_id=correlativo_id,
        column_values={
        COLUMN_IDS['status']: 'Retirar negativação',
        })
    print(f"[RETIRAR] Correlativo {correlativo_id} será retirado da negativação.")
    

def organiza_boletos_pagos(correlativos_lista, banco):
    # Mapeia correlativo (name) → {status, id}
    print('Iniciando organização de boletos pagos')
    info_map = {
        item["name"]: {
            "status": item["status"],
            "id": item["id"]
        } for item in correlativos_lista
    }

    # Prepara a cláusula IN para o SQL
    nomes = [f"'{item['name']}'" for item in correlativos_lista]
    correlativos_sql = f"({', '.join(nomes)})"

    # Executa a query
    pagos = boletos_pagos(banco, correlativos_sql)

    for boleto in pagos:
        correlativo = boleto[2]  # ex: '0000103284'

        info = info_map.get(correlativo)
        if not info:
            print(f"[IGNORADO] Correlativo {correlativo} não encontrado na lista original.")
            continue

        correlativo_id = info["id"]
        mover_para_pago(correlativo_id, banco)
        #new_log(codigo_pai=boleto[3], novo_status="Pago") # gravar na tabela de cartas

        print('movido para pago e prosseguindo')

def verifica_grupo(banco, grupo_indicado, primeiro_status, segundo_status):
    client = MondayClient(api_key)
    grupos = client.groups.get_groups_by_board(BOARDS[banco])['data']['boards'][0]['groups']
    updated_ids = []

    for grupo in grupos:
        # se é o grupo indicado
        if grupo_indicado == grupo['title']:
            itens = client.groups.get_items_by_group(BOARDS[banco], grupo['id'])['data']['boards'][0]['groups'][0]['items_page']['items']

            for item in itens:
                # Busca o status da coluna pelo id da coluna (mais robusto que usar um índice fixo)
                col_vals = client.items.fetch_items_by_id(item['id'])['data']['items'][0]['column_values']
                status = get_column_text(col_vals, COLUMN_IDS['status'])

                # debug
                print(f"verifica_grupo: item={item.get('name')} id={item.get('id')} status='{status}' procurando '{primeiro_status}'")

                if status == primeiro_status:
                    client.items.change_multiple_column_values(
                        board_id=BOARDS[banco],
                        item_id=item['id'],
                        column_values={
                            COLUMN_IDS['status']: segundo_status,
                        })
                    updated_ids.append(item['id'])
                    print(f"Atualizado item {item.get('name')} ({item.get('id')}) de '{primeiro_status}' para '{segundo_status}'")

    return updated_ids

                

# ----------------------------------
'''client = MondayClient(api_key)
grupos = client.groups.get_groups_by_board(18402914701)['data']['boards'][0]['groups']
for grupo in grupos:
    client.groups.delete_group(18402914701, grupo['id'])
    print(f'Excluído o grupo {grupo["title"]}')'''