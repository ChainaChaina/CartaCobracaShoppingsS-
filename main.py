from tasks.bd import boletos, cadastro, buscar_cnpjs_internos, insert_log
from tasks.agrupa_correlativos import agrupa_correlativos
from tasks.monday_operator import adiciona_correlativo, organiza_cards, correlativos_cadastrados_monday, organiza_boletos_pagos
import traceback

# Shoppings (bancos) a serem executados.
bds = [
    "SVS_VSSC_TERESINA",
    "SVS_VSSC_MESTREALVARO",
    # "SVS_VSSC_MONTSERRAT"
]

def post_monday(banco, correlativos_cadastrados):

    correlativos = boletos(banco)
    cnpjs_internos = buscar_cnpjs_internos()
    contratos_cadastrados = cadastro(banco)  # sem o segundo parâmetro
    correlativos_agrupados = agrupa_correlativos(correlativos, cnpjs_internos, contratos_cadastrados, correlativos_cadastrados)
    
    
    for item in correlativos_agrupados:
        try:
            boleto = item["boleto"]
            cadastros = item["cadastro"]
            # dados do boleto
            tipo = boleto["tipo"]
            contrato = boleto["contrato"]
            correlativo = boleto["correlativo"]
            codigo_pai = boleto["codigo"]
            parcela = boleto["parcela"]
            vencimento_original = boleto["vencimento_original"]
            vencimento_atualizado = boleto["vencimento_atualizado"]
            valor_original = boleto["valor_original"]
            valor_devido = boleto["valor_devido"]
            splitado = boleto["splitado"]
            CODI = boleto["CODI"]

            post_boleto = f'''
                Tipo de Boleto: {tipo}
                Contrato: {contrato}
                Correlativo: {correlativo}
                Data de Vencimento Original: {vencimento_original}
                Data de Vencimento Atualizado: {vencimento_atualizado}
                Valor Original: R$ {valor_original}
                Valor Devido: R$ {valor_devido}
                É um boleto splitado: {splitado}
                CODI: {CODI}'''
            post_cadastro = ''

            # `cadastros` é uma lista de dicionários com os dados do(s) responsável(is)
            for pessoa in cadastros:
                luc = pessoa["luc"]
                contrato_pessoa = pessoa["contrato"]
                tipo_pessoa = pessoa["tipo_pessoa"]
                documento = pessoa["documento"]
                nome_fantasia = pessoa["nome_fantasia"]
                qualificacao = pessoa["qualificacao"]
                pessoa_nome = pessoa["pessoa"]
                endereco = pessoa["endereco"]
                bairro = pessoa["bairro"]
                cidade = pessoa["cidade"]
                uf = pessoa["uf"]
                contato = pessoa["contato"]
                contato2 = pessoa["contato2"]
                celular = pessoa["celular"]
                email = pessoa["email"]
                cep = pessoa["cep"]
                inscricao_estadual = pessoa["inscricao_estadual"]
                inscricao_municipal = pessoa["inscricao_municipal"]
                inicio_participacao = pessoa["inicio_participacao"]
                fim_participacao = pessoa["fim_participacao"]

                post_cadastro += f"""
                
                    Cadastro Relacionado:
                    ▪️ LUC: {luc}
                    ▪️ Contrato (Cadastro): {contrato_pessoa}
                    ▪️ Tipo de Pessoa: {tipo_pessoa}
                    ▪️ CNPJ/CPF: {documento}
                    ▪️ Nome Fantasia: {nome_fantasia}
                    ▪️ Qualificação: {qualificacao}
                    ▪️ Pessoa: {pessoa_nome}
                    ▪️ Endereço: {endereco}
                    ▪️ Bairro: {bairro}
                    ▪️ Cidade: {cidade}
                    ▪️ UF: {uf}
                    ▪️ Contato: {contato}
                    ▪️ Contato 2: {contato2}
                    ▪️ Celular: {celular}
                    ▪️ E-mail: {email}
                    ▪️ CEP: {cep}
                    ▪️ Inscrição Estadual: {inscricao_estadual}
                    ▪️ Inscrição Municipal: {inscricao_municipal}
                    ▪️ Início do Contrato: {inicio_participacao}
                    ▪️ Fim do Contrato: {fim_participacao}
                    ===============================

                    """
            post_completo = post_boleto + post_cadastro
            adiciona_correlativo(banco, contrato, {
                            "name": correlativo, 
                            "status": "Em débito",
                            "vencimento_original": vencimento_original,
                            "vencimento_atualizado":vencimento_atualizado,
                            "nome": nome_fantasia, 
                            "rubrica": tipo,
                            "valor": valor_devido,
                            "update": post_completo,
                            "splitado": splitado,
                            "correlativo_original": correlativo,
                            "codigo_pai": codigo_pai,
                            "parcela": parcela
                            })
            #insert_log(correlativo, banco, contrato, luc, vencimento_original, valor_devido, "Em débito", tipo, codigo_pai)

        except Exception:
            traceback.print_exc()


def main():
    for banco in bds:
        print(banco)
        correlativos_cadastrados = correlativos_cadastrados_monday(banco)
        post_monday(banco, correlativos_cadastrados)
        organiza_cards(banco)
        organiza_boletos_pagos(correlativos_cadastrados, banco)


main()
