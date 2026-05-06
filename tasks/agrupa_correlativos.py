from collections import defaultdict
import json 
import traceback

def cnpj_interno(cnpj: str, cnpjs_internos: set) -> bool:
    """
    Verifica se um CNPJ está na lista de internos já carregada.
    """
    return ''.join(filter(str.isdigit, cnpj or '')) in cnpjs_internos



def agrupa_correlativos(correlativos, cnpjs_internos, contratos_cadastrados, correlativos_cadastrados):
    try:
        nova_lista = []
        agrupado_por_correlativo = defaultdict(list)

        campos_cadastro = [
            "luc", "contrato", "tipo_pessoa", "documento", "nome_fantasia", "qualificacao",
            "pessoa", "endereco", "bairro", "cidade", "uf", "contato", "contato2", "celular",
            "celular2", "email", "cep", "inscricao_estadual", "inscricao_municipal",
            "inicio_participacao", "fim_participacao", "rk"
        ]

        # organiza os cadastros por contrato
        contratos_dict = defaultdict(list)
        for linha in contratos_cadastrados:
            linha_sem_area = linha[:1] + linha[2:]  # remove 'area'
            contratos_dict[linha[2]].append(dict(zip(campos_cadastro, linha_sem_area)))

        for item in correlativos:
            correlativo = item[2]
            agrupado_por_correlativo[correlativo].append(item)

        # loop por boletos (já organizados por número de correlativo)
        for correlativo, itens in agrupado_por_correlativo.items():
            base = next((i for i in itens if i[0].strip() == 'ALUGUEL'), itens[0])
            print(f'Analisando correlativo: {base[2]}')
            contrato = base[1]
            total_valor = sum(i[7] for i in itens)
            total_devido = sum(i[8] for i in itens)

            cadastros = contratos_dict.get(contrato)
            if not cadastros:
                print(f'O correlativo {base[2]} não será adicionado pois não possui cadastro relacionado.')
                continue

            if any(c["documento"].strip().replace('.', '').replace('/', '').replace('-', '') in cnpjs_internos for c in cadastros):
                print(f'O correlativo {base[2]} não será adicionado pois possui cadastro interno.')
                continue

            if any(card_monday['name'] == correlativo for card_monday in correlativos_cadastrados):
                print(f'Correlativo {base[2]} já adicionado ao Monday.')
                continue

            if len(itens) > 1:
                codi = "Sim"
                tipo_do_boleto = "CODI"
                # caso seja CODI, ignora
                continue
            else:
                codi = "Nao"
                tipo_do_boleto = base[0].strip()

            boleto = {
                "tipo": tipo_do_boleto,
                "contrato": base[1],
                "correlativo": base[2],
                "codigo": base[3],
                "parcela": base[4],
                "vencimento_original": base[5],
                "vencimento_atualizado": base[6],
                "valor_original": total_valor,
                "valor_devido": total_devido,
                "splitado": base[9],
                "CODI": codi
            }
            
            nova_lista.append({
                "boleto": boleto,
                "cadastro": cadastros
            })
    except Exception as excep:
        traceback.print_exc()
        return nova_lista



    return nova_lista

