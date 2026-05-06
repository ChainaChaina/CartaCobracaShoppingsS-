import pyodbc
import traceback
from datetime import datetime



# Configuração da conexão
conn_str_vs = (
    "DRIVER={SQL Server};"
    "SERVER=192.168.18.5;"
    "DATABASE=master;"
    "UID=relatorio;"
    "PWD=relatorio;"
)

conn_str_operacoes =(
    
    "DRIVER={SQL Server};"
    "SERVER=192.168.18.18;"
    "DATABASE=master;"
    "UID=operacoes;"
    "PWD=0P3R@Coes022;"
)

pwd_insights = 'Ra£0o37;]}?7'
escaped_password = pwd_insights.replace('}', '}}')
conn_str_insights = (
    "DRIVER=ODBC Driver 18 for SQL Server;"
    "SERVER=192.168.18.18\INSIGHTS;"
    "DATABASE=OPERACOES;"
    "UID=service.engenharia;"              
    f"PWD={{{escaped_password}}};"
    "TrustServerCertificate=Yes;"        
)


def boletos(banco=list):
    
    try:
        conn = pyodbc.connect(conn_str_vs)
        cursor = conn.cursor()

        query_boletos = f'''
        WITH BOLETOS_FINANCEIROS AS(
            SELECT 

                CONCAT(CONCAT(crs.NCON,'-'), crs.DCON) AS ContratoID, 
            CONCAT(crs.NRECCRS,crs.NSEQCRS,crs.MCRS,crs.ACRS) as CodigoPai,
                cri.NCODPLC    AS ContaID, 
                grc.NCODGRC as GrupoContas,
                CONCAT( crs.ACRS, CONCAT(crs.MCRS, CONCAT(crs.NCON, grc.NCODGRC))) as CodigoBoleto, 

                DATEFROMPARTS(CAST(crs.ACRS AS INT), CAST(crs.MCRS AS INT), 1) AS DataReferencia, 
                crs.NCODORG,
                crs.NCORCRS as Correlativo,
                crs.NCODPRT CodPortador,
                prt.XDSCPRT NomePortador,
                CASE 
                WHEN ISNUMERIC(crs.AVNCCRS) = 1 AND ISNUMERIC(crs.MVNCCRS) = 1 AND ISNUMERIC(crs.IVNCCRS) = 1 
                THEN DATEFROMPARTS(CAST(crs.AVNCCRS AS INT), CAST(crs.MVNCCRS AS INT), CAST(crs.IVNCCRS AS INT)) 
                ELSE NULL
                END AS DataVencimentoOriginal,
            CASE 
                WHEN ISNUMERIC(crs.AULTVNCCRS) = 1 AND ISNUMERIC(crs.MULTVNCCRS) = 1 AND ISNUMERIC(crs.IULTVNCCRS) = 1 
                THEN DATEFROMPARTS(CAST(crs.AULTVNCCRS AS INT), CAST(crs.MULTVNCCRS AS INT), CAST(crs.IULTVNCCRS AS INT)) 
                ELSE NULL
                END AS DataVencimentoAtualizada,
                CASE 
                    WHEN ISNUMERIC(crs.APGTCRS) = 1 AND ISNUMERIC(crs.MPGTCRS) = 1 AND ISNUMERIC(crs.IPGTCRS) = 1 
                    THEN DATEFROMPARTS(CAST(crs.APGTCRS AS INT), CAST(crs.MPGTCRS AS INT), CAST(crs.IPGTCRS AS INT)) 
                    ELSE NULL 
                    END AS DataPagamento, 
                    CASE 
                    WHEN crs.FTIPCRS = 'P' THEN 'Pago' 
                    WHEN crs.FTIPCRS = 'C' THEN 'Cancelado' 
                    WHEN crs.FTIPCRS = 'N' THEN 'Negocia��o de D�vida' 
                    WHEN crs.FTIPCRS = 'S' THEN 'Splitado' 
                    WHEN crs.FTIPCRS = 'D' THEN 'Negocia��o de D�vida' 
                    WHEN ISNUMERIC(crs.AULTVNCCRS) = 1 AND ISNUMERIC(crs.MULTVNCCRS) = 1 AND ISNUMERIC(crs.IULTVNCCRS) = 1 
                    AND (
                    (crs.AULTVNCCRS <> '' AND 
                    DATEFROMPARTS(CAST(crs.AULTVNCCRS AS INT), CAST(crs.MULTVNCCRS AS INT), CAST(crs.IULTVNCCRS AS INT)) < cast(GETDATE() as date))
                    )
                    AND crs.FTIPCRS != 'P'
                    THEN 'Vencido' 
                    ELSE 'Em Aberto' 
                    END AS StatusRecibo,
                    crs.NPARCRS as NumeroParcela,

                            crs.NCODNEG AS CodigoNegociacao, 
                            cnc.XDSCCNC AS MotivoCancelamento, 
                            cri.VPRIORICRI AS ValorOriginal,

                            cri.VPRIDEVCRI 
            + (cri.VCRMDEVCRI + cri.VJRSDEVCRI + cri.VMLTDEVCRI) /*Essa parte calcula os juros correntes do atual vencimento, ou seja, da linha RECI por exemplo, diferente dos consectários na CODI (são as linhas de C.Monet, Multa. Juros no front do VS). */
            + (cri.VJRSDEVNEG + cri.VMLTDEVNEG + cri.VCRMDEVNEG + cri.VJPRDEVNEG + cri.VACEDEVNEG) /*Essa parte dos juros só vai existir para boletos de confissão de divida (CODI), são os juros consectários / negociado. Se refere ao montante devido de juros, multa e correções até o momento da confissão de dívida (é a linha de Acr. Neg. no front do VS, só existe em CODI).*/
            AS ValorDevido,

                            CASE WHEN cri.VCRMDEVCRI = 0 THEN NULL ELSE cri.VCRMDEVCRI END AS ValorCorrecaoMonetariaDevido, 
                            CASE WHEN cri.VJRSDEVCRI = 0 THEN NULL ELSE cri.VJRSDEVCRI END AS JurosDevido, 
                            CASE WHEN cri.VMLTDEVCRI = 0 THEN NULL ELSE cri.VMLTDEVCRI END AS MultaDevida,
                            CASE WHEN cri.VPRIORICRI + cri.VJRSPAGNEG + cri.VMLTPAGNEG + cri.VCRMPAGNEG = 0 
                            THEN NULL ELSE cri.VPRIPAGCRI + cri.VCRMPAGCRI + cri.VJRSPAGCRI + cri.VMLTPAGCRI + cri.VCRMPAGNEG + cri.VJRSPAGNEG + cri.VMLTPAGNEG END AS ValorPago, 
                            CASE WHEN cri.VCRMPAGCRI = 0 THEN NULL ELSE cri.VCRMPAGCRI END AS ValorCorrecaoMonetariaPago, 
                            CASE WHEN cri.VJRSPAGCRI = 0 THEN NULL ELSE cri.VJRSPAGCRI END AS JurosPago, 
                            CASE WHEN cri.VMLTPAGCRI = 0 THEN NULL ELSE cri.VMLTPAGCRI END AS MultaPaga
                            FROM {banco}.dbo.CRS_CRS crs
                            INNER JOIN {banco}.dbo.CRS_CRI cri ON crs.NCODORG = cri.NCODORG 
                            AND crs.ACRS = cri.ACRS 
                            AND crs.MCRS = cri.MCRS 
                            AND crs.NRECCRS = cri.NRECCRS 
                            AND crs.NSEQCRS = cri.NSEQCRS 
                            AND crs.NPARCRS = cri.NPARCRS 
                            LEFT JOIN {banco}.dbo.CRS_CNC cnc ON crs.NCODCNC = cnc.NCODCNC 
                            LEFT JOIN {banco}.dbo.CRS_PRT prt ON prt.NCODPRT = crs.NCODPRT 
                            LEFT JOIN {banco}.dbo.CRS_PLC plc ON plc.NCODPLC = cri.NCODPLC and crs.NCODORG = plc.NCODORGPLC
                            LEFT JOIN {banco}.dbo.CRS_GRC grc ON grc.NCODGRC = plc.NCODGRCPLC
                            --  AQUI COME�A O JOIN COM A TABELA DE UPD PARA RECALCULAR JUROS, MULTA E CORRE��O MONETARIA



                -- Termino join UPD
                            WHERE 
                            cri.NCODPLC NOT IN (000100, 000200) 
                            /*
                            Os boletos que s�o Splitados, geram um novo boleto, fazendo com que o boleto que foi splitado seja considerado como cancelado,
                            Caso se mantenha os boletos marcados como splitados, pode-se enxergar uma duplicata de valor.

                            J� os boletos cancelados, deixam de gerar receita, por isso tambem s�o filtrados, para que nao impactem e gerem miopia do valor total
                            */
                            AND crs.FTIPCRS NOT IN ('S', 'C') 
                            --AND crs.STLUC not in ('SL') /*Filtro removido no dia 07/03/2025 pois precisaremos dos boletos de salas na vis�o de caixa (Patrick C. M. V.)*/
                            AND crs.NCODPRT  
            NOT IN (

                    SELECT prt.NCODPRT FROM {banco}.dbo.CRS_PRT prt WHERE prt.XDSCPRT
                        IN ('BAIXA CAUCAO                  ',
                        'BASA - EMPREEND (NI)          ',
                        'BNB.EMPR.- NI                 ',
                        'BNB. EMPRE - NI               ',
                        'BRAD.EMPR.C/C - NI            ',
                        'BRAD.SC2 - NI                 ',
                        'ITAU - DANIEL - NI            ',
                        'ITAU. FPP - NI                ',
                        'ITAU FPP - NI                 ',
                        'PERDA POR PRESCRI��O          ',
                        'RECIPROCIDADE                 ',
                        'SAFRA EMPREE - NI             ',
                        'PERMUTA                       ',
                        'SANT. EMPRE - NI              ',
                        'ITAU EMPREEND (NI)            ',
                        'ITAU - FUNDO - NI             ',
            'SANT.EMPR.- NI                '))
            ),
            PLANO_DE_CONTAS AS (
            SELECT DISTINCT
                MAX(C.NCODGRCPLC) AS CodigoGrupoConta
                ,C.NCODPLC AS CodigoConta
                ,MAX(G.XDSCGRC) AS DescricaoGrupo
                ,MAX(C.XDSCPLC) AS DescricaoConta
                FROM {banco}.dbo.CRS_PLC C
                INNER JOIN {banco}.dbo.CRS_GRC G ON G.NCODGRC = C.NCODGRCPLC
                GROUP BY C.NCODPLC 
                )
            select 
            PC.DescricaoGrupo [Grupo_Contas]
            , BF.ContratoID [Contrato_ID]
            , BF.Correlativo [Correlativo]
        , BF.CodigoPai [Codigo_Pai]
        , BF.NumeroParcela [Numero_Parcela]
            , BF.DataVencimentoOriginal [Data_Vencimento_Original]
        , BF.DataVencimentoAtualizada [Data_Vencimento_Atualizada]
            , SUM(BF.ValorOriginal) [Valor_Original]
            , SUM(BF.ValorDevido) [Valor_Devido]
        , CASE WHEN (select DISTINCT CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS) FROM {banco}.dbo.CRS_CRS Split where Split.FTIPCRS = 'S' and BF.CodigoPai = CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS)) is not null then 'Sim' else 'Nao' end [Split]
            from BOLETOS_FINANCEIROS BF
            LEFT JOIN PLANO_DE_CONTAS PC ON PC.CodigoConta = BF.ContaID
            where 
            StatusRecibo = 'Vencido'
            and DataVencimentoAtualizada <= DATEADD(day, -2, cast(GETDATE() as date)) and DataVencimentoAtualizada >= DATEADD(day, -30, cast(GETDATE() as date)) /*considera os ultimos 4 dias, a partir de d-2*/
            group by PC.DescricaoGrupo, BF.ContratoID, BF.Correlativo, BF.DataVencimentoAtualizada, BF.DataVencimentoOriginal, BF.CodigoPai, BF.NumeroParcela
            order by DataVencimentoAtualizada desc
    '''
            

        cursor.execute(query_boletos)
        resultados = cursor.fetchall()
        conn.close()

        return resultados

        

    except Exception as e:
        print(f"Erro ao executar no banco {banco}: {e}")



def cadastro(banco):

    try:
        conn = pyodbc.connect(conn_str_vs)
        cursor = conn.cursor()

        query_cadastro = f''' WITH CONTRATOS_JURIDICA AS(
        SELECT 
        L.NLUC [LUC]
        , ML.QABLLUC [AREA]
        , CONCAT(CONCAT(J.NCON,'-'),J.DCON) [CONTRATO]
        ,'JURIDICA' [TIPO_PESSOA]
        ,J.NCGCJUR [CNPJ_CPF]
        , C.XFANCON [NOME_FANTASIA]
        , J.YQUAPESCXJ [QUALIFICACAO]
        , JUR.XRAZSOCJUR [PESSOA]
        , CONCAT(RTRIM(JUR.XENDPESJUR), ' - ', RTRIM(JUR.NNUMENDJUR), ' ', RTRIM(JUR.XCOMENDJUR)) [ENDERECO]
        , JUR.XBAIPESJUR [BAIRRO]
        , JUR.XCIDPESJUR [CIDADE]
        , JUR.XESTPESJUR [UF]
        , CONCAT(RTRIM(JUR.NDDDPESJUR), ' ', RTRIM(JUR.NTELPESJUR)) [CONTATO]
        , CONCAT(RTRIM(JUR.NDDDCOMJUR), ' ', RTRIM(JUR.NTELCOMJUR)) [CONTATO2]
        , CONCAT(RTRIM(JUR.NDDDCELJUR), ' ', RTRIM(JUR.NCELPESJUR)) [CELULAR]
        , NULL [CELULAR2]
        , JUR.XENDTLXJUR [E-MAIL]
        , CONCAT(RTRIM(JUR.NCEPPESJUR), '-', RTRIM(JUR.NCODCEP)) [CEP]
        , JUR.NINSESTJUR [INSCRICAO_ESTADUAL]
        , JUR.NINSMUNJUR [INSCRICAO_MUNICIPAL]
        , DATEFROMPARTS(J.AINIPERCXJ, J.MINIPERCXJ, J.IINIPERCXJ) [INICIO_PARTICIPACAO_NO_CONTRATO]
        , DATEFROMPARTS(J.AFINPERCXJ, J.MFINPERCXJ, J.IFINPERCXJ) [FIM_PARTICIPACAO_NO_CONTRATO]
        from {banco}.dbo.CON_CXJ J
        INNER JOIN {banco}.dbo.CON_JUR JUR ON JUR.NCGCJUR = J.NCGCJUR
        LEFT JOIN {banco}.dbo.CON_CON C ON C.NCON = J.NCON 
        LEFT JOIN {banco}.dbo.CON_CXL L ON L.NCON = J.NCON
        LEFT JOIN {banco}.dbo.MIX_LUC ML ON ML.NLUC = L.NLUC
        WHERE J.NCON IS NOT NULL
        

        ),
        CONTRATOS_FISICA AS(
        select 
        L.NLUC [LUC]
        , ML.QABLLUC [AREA]
        , CONCAT(CONCAT(F.NCON,'-'),F.DCON) [CONTRATO]
        , 'FISICA' [TIPO_PESSOA]
        , F.NCPFFIS [CNPJ_CPF]
        , C.XFANCON [NOME_FANTASIA]
        , F.YQUAPESCXF [QUALIFICACAO]
        , FIS.XNOMPESFIS [PESSOA]
        , CONCAT(RTRIM(FIS.XENDPESFIS), ' - ', RTRIM(FIS.NNUMENDFIS), ' ', RTRIM(FIS.XCOMENDFIS)) [ENDERECO]
        , FIS.XBAIPESFIS [BAIRRO]
        , FIS.XCIDPESFIS [CIDADE]
        , FIS.XESTPESFIS [UF]
        , CONCAT(RTRIM(FIS.NDDDPESFIS), ' ', RTRIM(FIS.NTELPESFIS)) [CONTATO]
        , CONCAT(RTRIM(FIS.NDDDCOMFIS), ' ', RTRIM(FIS.NTELCOMFIS)) [CONTATO2]
        , CONCAT(RTRIM(FIS.NDDDCELFIS), ' ', RTRIM(FIS.NCELPESFIS)) [CELULAR]
        , CONCAT(RTRIM(FIS.NDDDCELFI2), ' ', RTRIM(FIS.NCELPESFI2)) [CELULAR2]
        , FIS.XEMLPESFIS [E-MAIL]
        , CONCAT(RTRIM(FIS.NCEPPESFIS), '-', RTRIM(FIS.NCODCEP)) [CEP]
        , NULL [INSCRICAO_ESTADUAL]
        , NULL [INSCRICAO_MUNICIPAL]
        , DATEFROMPARTS(F.AINIPERCXF, F.MINIPERCXF, F.IINIPERCXF) [INICIO_PARTICIPACAO_NO_CONTRATO]
        , DATEFROMPARTS(F.AFINPERCXF, F.MFINPERCXF, F.IFINPERCXF) [FIM_PARTICIPACAO_NO_CONTRATO]
        from {banco}.dbo.CON_CXF F
        INNER JOIN {banco}.dbo.CON_FIS FIS ON FIS.NCPFFIS = F.NCPFFIS 
        LEFT JOIN {banco}.dbo.CON_CON C ON C.NCON = F.NCON 
        LEFT JOIN {banco}.dbo.CON_CXL L ON L.NCON = F.NCON
        LEFT JOIN {banco}.dbo.MIX_LUC ML ON ML.NLUC = L.NLUC
        WHERE F.NCON IS NOT NULL
        

        ),
        TODOS_OS_CONTATOS AS(
        SELECT
            *
        FROM CONTRATOS_JURIDICA
        UNION ALL
        SELECT
            *
        FROM CONTRATOS_FISICA
        ),


      CONTATOS_RANKEADOS AS (
      SELECT 
        *,
        
        DENSE_RANK() OVER(
            PARTITION BY [CONTRATO] 
            ORDER BY
                
                CASE 
                    WHEN [INICIO_PARTICIPACAO_NO_CONTRATO] <= GETDATE() AND [FIM_PARTICIPACAO_NO_CONTRATO] >= GETDATE()
                    THEN 1 
                    ELSE 2 
                END ASC,

              
                [FIM_PARTICIPACAO_NO_CONTRATO] DESC 
        ) as rk 
      FROM TODOS_OS_CONTATOS
      )

    SELECT * FROM CONTATOS_RANKEADOS
    WHERE rk = 1
        '''
                    

        cursor.execute(query_cadastro)
        resultados = cursor.fetchall()

        return resultados

        

    except Exception as e:
        print(f"Erro ao executar no banco {banco}: {e}")


def buscar_cnpjs_internos():
    """
    Busca todos os CNPJs internos do banco e retorna um set já normalizado.
    """
    try:
        conn = pyodbc.connect(conn_str_operacoes)
        cursor = conn.cursor()
        query = '''
            SELECT [NU_CNPJ]
            FROM [BI_SA_DW].[dbo].[DIM_EMPRESA]
            WHERE [NU_CNPJ] IS NOT NULL
        '''
        cursor.execute(query)
        resultados = cursor.fetchall()
        conn.close()

        return {
            ''.join(filter(str.isdigit, row[0]))
            for row in resultados if row[0]
        }

    except Exception as e:
        traceback.print_exc()
        print(f"Erro ao buscar CNPJs internos: {e}")
        return set()


def boletos_pagos(banco, correlativos):
    """
    Busca os boletos pagos.
    """
    try:
        conn = pyodbc.connect(conn_str_vs)
        cursor = conn.cursor()
        query = f'''
            WITH BOLETOS_FINANCEIROS AS(
    SELECT 

        CONCAT(CONCAT(crs.NCON,'-'), crs.DCON) AS ContratoID, 
    CONCAT(crs.NRECCRS,crs.NSEQCRS,crs.MCRS,crs.ACRS) as CodigoPai,
        cri.NCODPLC    AS ContaID, 
        grc.NCODGRC as GrupoContas,
        CONCAT( crs.ACRS, CONCAT(crs.MCRS, CONCAT(crs.NCON, grc.NCODGRC))) as CodigoBoleto, 

        DATEFROMPARTS(CAST(crs.ACRS AS INT), CAST(crs.MCRS AS INT), 1) AS DataReferencia, 
        crs.NCODORG,
        crs.NCORCRS as Correlativo,
        crs.NCODPRT CodPortador,
        prt.XDSCPRT NomePortador,
        CASE 
            WHEN ISNUMERIC(crs.APGTCRS) = 1 AND ISNUMERIC(crs.MPGTCRS) = 1 AND ISNUMERIC(crs.IPGTCRS) = 1 
            THEN DATEFROMPARTS(CAST(crs.APGTCRS AS INT), CAST(crs.MPGTCRS AS INT), CAST(crs.IPGTCRS AS INT)) 
            ELSE NULL 
            END AS DataPagamento, 
            CASE 
            WHEN crs.FTIPCRS = 'P' THEN 'Pago' 
            WHEN crs.FTIPCRS = 'C' THEN 'Cancelado' 
            WHEN crs.FTIPCRS = 'N' THEN 'Negocia??o de D?vida' 
            WHEN crs.FTIPCRS = 'S' THEN 'Splitado' 
            WHEN crs.FTIPCRS = 'D' THEN 'Negocia??o de D?vida' 
            WHEN ISNUMERIC(crs.AULTVNCCRS) = 1 AND ISNUMERIC(crs.MULTVNCCRS) = 1 AND ISNUMERIC(crs.IULTVNCCRS) = 1 
            AND (
            (crs.AULTVNCCRS <> '' AND 
            DATEFROMPARTS(CAST(crs.AULTVNCCRS AS INT), CAST(crs.MULTVNCCRS AS INT), CAST(crs.IULTVNCCRS AS INT)) < cast(GETDATE() as date))
            )
            AND crs.FTIPCRS != 'P'
            THEN 'Vencido' 
            ELSE 'Em Aberto' 
            END AS StatusRecibo,
            crs.NPARCRS as NumeroParcela,

                    crs.NCODNEG AS CodigoNegociacao, 
                    cnc.XDSCCNC AS MotivoCancelamento, 
                    cri.VPRIORICRI AS ValorOriginal,

                    cri.VPRIDEVCRI 
     + (cri.VCRMDEVCRI + cri.VJRSDEVCRI + cri.VMLTDEVCRI) /*Essa parte calcula os juros correntes do atual vencimento, ou seja, da linha RECI por exemplo, diferente dos consectários na CODI (são as linhas de C.Monet, Multa. Juros no front do VS). */
     + (cri.VJRSDEVNEG + cri.VMLTDEVNEG + cri.VCRMDEVNEG + cri.VJPRDEVNEG + cri.VACEDEVNEG) /*Essa parte dos juros só vai existir para boletos de confissão de divida (CODI), são os juros consectários / negociado. Se refere ao montante devido de juros, multa e correções até o momento da confissão de dívida (é a linha de Acr. Neg. no front do VS, só existe em CODI).*/
     AS ValorDevido,

                    CASE WHEN cri.VCRMDEVCRI = 0 THEN NULL ELSE cri.VCRMDEVCRI END AS ValorCorrecaoMonetariaDevido, 
                    CASE WHEN cri.VJRSDEVCRI = 0 THEN NULL ELSE cri.VJRSDEVCRI END AS JurosDevido, 
                    CASE WHEN cri.VMLTDEVCRI = 0 THEN NULL ELSE cri.VMLTDEVCRI END AS MultaDevida,
                    CASE WHEN cri.VPRIORICRI + cri.VJRSPAGNEG + cri.VMLTPAGNEG + cri.VCRMPAGNEG = 0 
                    THEN NULL ELSE cri.VPRIPAGCRI + cri.VCRMPAGCRI + cri.VJRSPAGCRI + cri.VMLTPAGCRI + cri.VCRMPAGNEG + cri.VJRSPAGNEG + cri.VMLTPAGNEG END AS ValorPago, 
                    CASE WHEN cri.VCRMPAGCRI = 0 THEN NULL ELSE cri.VCRMPAGCRI END AS ValorCorrecaoMonetariaPago, 
                    CASE WHEN cri.VJRSPAGCRI = 0 THEN NULL ELSE cri.VJRSPAGCRI END AS JurosPago, 
                    CASE WHEN cri.VMLTPAGCRI = 0 THEN NULL ELSE cri.VMLTPAGCRI END AS MultaPaga
                    FROM {banco}.dbo.CRS_CRS crs
                    INNER JOIN {banco}.dbo.CRS_CRI cri ON crs.NCODORG = cri.NCODORG 
                    AND crs.ACRS = cri.ACRS 
                    AND crs.MCRS = cri.MCRS 
                    AND crs.NRECCRS = cri.NRECCRS 
                    AND crs.NSEQCRS = cri.NSEQCRS 
                    AND crs.NPARCRS = cri.NPARCRS 
                    LEFT JOIN {banco}.dbo.CRS_CNC cnc ON crs.NCODCNC = cnc.NCODCNC 
                    LEFT JOIN {banco}.dbo.CRS_PRT prt ON prt.NCODPRT = crs.NCODPRT 
                    LEFT JOIN {banco}.dbo.CRS_PLC plc ON plc.NCODPLC = cri.NCODPLC and crs.NCODORG = plc.NCODORGPLC
                    LEFT JOIN {banco}.dbo.CRS_GRC grc ON grc.NCODGRC = plc.NCODGRCPLC
                    --  AQUI COME?A O JOIN COM A TABELA DE UPD PARA RECALCULAR JUROS, MULTA E CORRE??O MONETARIA



        -- Termino join UPD
                    WHERE 
                    cri.NCODPLC NOT IN (000100, 000200) 
                    /*
                    Os boletos que s?o Splitados, geram um novo boleto, fazendo com que o boleto que foi splitado seja considerado como cancelado,
                    Caso se mantenha os boletos marcados como splitados, pode-se enxergar uma duplicata de valor.

                    J? os boletos cancelados, deixam de gerar receita, por isso tambem s?o filtrados, para que nao impactem e gerem miopia do valor total
                    */
                    AND crs.FTIPCRS NOT IN ('S', 'C') 
                    --AND crs.STLUC not in ('SL') /*Filtro removido no dia 07/03/2025 pois precisaremos dos boletos de salas na vis?o de caixa (Patrick C. M. V.)*/
                    AND crs.NCODPRT  
    NOT IN (

            SELECT prt.NCODPRT FROM {banco}.dbo.CRS_PRT prt WHERE prt.XDSCPRT
                IN ('BAIXA CAUCAO                  ',
                'BASA - EMPREEND (NI)          ',
                'BNB.EMPR.- NI                 ',
                'BNB. EMPRE - NI               ',
                'BRAD.EMPR.C/C - NI            ',
                'BRAD.SC2 - NI                 ',
                'ITAU - DANIEL - NI            ',
                'ITAU. FPP - NI                ',
                'ITAU FPP - NI                 ',
                'PERDA POR PRESCRI??O          ',
                'RECIPROCIDADE                 ',
                'SAFRA EMPREE - NI             ',
                'PERMUTA                       ',
                'SANT. EMPRE - NI              ',
                'ITAU EMPREEND (NI)            ',
                'ITAU - FUNDO - NI             ',
    'SANT.EMPR.- NI                '))
    ),
    PLANO_DE_CONTAS AS (
    SELECT DISTINCT
        MAX(C.NCODGRCPLC) AS CodigoGrupoConta
        ,C.NCODPLC AS CodigoConta
        ,MAX(G.XDSCGRC) AS DescricaoGrupo
        ,MAX(C.XDSCPLC) AS DescricaoConta
        FROM {banco}.dbo.CRS_PLC C
        INNER JOIN {banco}.dbo.CRS_GRC G ON G.NCODGRC = C.NCODGRCPLC
        GROUP BY C.NCODPLC 
        )
    select 
    PC.DescricaoGrupo [Grupo_Contas]
    , BF.ContratoID [Contrato_ID]
    , BF.Correlativo [Correlativo]
    , BF.CodigoPai [Codigo_Pai]
    , BF.DataPagamento [Data_Pagamento]
    , SUM(BF.ValorPago) [Valor_Pago]
    , SUM(BF.ValorOriginal) [Valor_Original]
    , SUM(BF.ValorDevido) [Valor_Devido]
    , CASE WHEN (select DISTINCT CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS) FROM {banco}.dbo.CRS_CRS Split where Split.FTIPCRS = 'S' and BF.CodigoPai = CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS)) is not null then 'Sim' else 'Nao' end [Split]
    from BOLETOS_FINANCEIROS BF
    LEFT JOIN PLANO_DE_CONTAS PC ON PC.CodigoConta = BF.ContaID
    where 
    StatusRecibo = 'Pago'
    --and DataVencimento = DATEADD(day, -2, cast(GETDATE() as date))
    --and DataVencimentoAtualizada <= DATEADD(day, -2, cast(GETDATE() as date)) and DataVencimentoAtualizada >= DATEADD(day, -30, cast(GETDATE() as date)) /*considera os ultimos 30 dias, a partir de d-2*/
    and Correlativo in {correlativos}
    group by PC.DescricaoGrupo, BF.ContratoID, BF.Correlativo, BF.DataPagamento, BF.CodigoPai
    order by DataPagamento desc
        '''
        cursor.execute(query)
        resultados = cursor.fetchall()
        conn.close()

        return resultados
    except Exception as e:
        traceback.print_exc()
        print(f"Erro ao buscar boletos pagos: {e}")

def insert_log(numero_correlativo, shopping, numero_contrato, luc, data_vencimento_correlativo, valor_correlativo, status_correlativo, rubrica_correlativo, codigo_pai):
    """
    Insere os logs dos correlativos no banco de dados.
    """
    try:
        conn = pyodbc.connect(conn_str_insights)
        cursor = conn.cursor()
        dados = {
            "data_hora_execucao": datetime.now(),
            "numero_correlativo": numero_correlativo,
            "shopping": shopping,
            "numero_contrato": numero_contrato,
            "luc": luc,
            "data_vencimento_correlativo": data_vencimento_correlativo,
            "valor_correlativo": valor_correlativo,
            "status_correlativo": status_correlativo,
            "rubrica_correlativo": rubrica_correlativo,
            "codigo_pai": codigo_pai
        }

        query = """
        INSERT INTO rpa.log_serasa (
            data_hora_execucao,
            numero_correlativo,
            shopping,
            numero_contrato,
            luc,
            data_vencimento_correlativo,
            valor_correlativo,
            status_correlativo,
            rubrica_correlativo,
            codigo_pai
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        # insert  no banco
        cursor.execute(query, (
            dados["data_hora_execucao"],
            dados["numero_correlativo"],
            dados["shopping"],
            dados["numero_contrato"],
            dados["luc"],
            dados["data_vencimento_correlativo"],
            dados["valor_correlativo"],
            dados["status_correlativo"],
            dados["rubrica_correlativo"],
            dados["codigo_pai"]
        ))
        conn.commit()

        print("Registro inserido com sucesso!")

        # fechar conexão
        cursor.close()
        conn.close()
        
    except Exception as error:
        print('ERRO NA INSERÇÃO')
        print(error)


def new_log(numero_correlativo='', shopping='', numero_contrato='', luc='', data_vencimento_correlativo='', valor_correlativo='', rubrica_correlativo='', codigo_pai='', novo_status=''):
    """
    Duplica uma linha existente na tabela log_serasa com base no numero_correlativo,
    alterando apenas o status_correlativo e a data_hora_execucao.
    """
    

    
    try:
        conn = pyodbc.connect(conn_str_insights)
        cursor = conn.cursor()

        # 1. Busca o registro original mais recente
        cursor.execute("""
            SELECT 
                numero_correlativo,
                shopping,
                numero_contrato,
                luc,
                data_vencimento_correlativo,
                valor_correlativo,
                rubrica_correlativo,
                codigo_pai
            FROM rpa.log_serasa
            WHERE codigo_pai = ?
            ORDER BY data_hora_execucao DESC
        """, (codigo_pai))

        registro = cursor.fetchone()

        if not registro:
            print(f"[SEM REGISTRO] Nenhum registro encontrado com o codigo_pai = {codigo_pai}, linha será adicionada")
            try:
                insert_log(numero_correlativo, shopping, numero_contrato, luc, data_vencimento_correlativo, float(valor_correlativo), novo_status, rubrica_correlativo, codigo_pai)
            except:
                print(f"[ERRO] Verificar registro do código = {codigo_pai}")
            return


        cursor.execute("""
            INSERT INTO rpa.log_serasa (
                data_hora_execucao,
                numero_correlativo,
                shopping,
                numero_contrato,
                luc,
                data_vencimento_correlativo,
                valor_correlativo,
                status_correlativo,
                rubrica_correlativo,
                codigo_pai
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(),
            registro[0], # numero_correlativo
            registro[1], # shopping
            registro[2], # numero_contrato
            registro[3], # luc
            registro[4], # data_vencimento_correlativo
            registro[5], # valor_correlativo
            novo_status,
            registro[6], # rubrica_correlativo
            registro[7] # codigo_pai
        ))

        conn.commit()
        print(f"[OK] Nova linha criada para correlativo {codigo_pai} com status '{novo_status}'.")

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[ERRO] Falha ao replicar registro: {e}")

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def codigo_pai(banco, codigo):

    conn = pyodbc.connect(conn_str_vs)
    cursor = conn.cursor()
    query =  f'''
    WITH BOLETOS_FINANCEIROS AS(
        SELECT
            CONCAT(CONCAT(crs.NCON,'-'), crs.DCON) AS ContratoID,

        CONCAT(crs.NRECCRS,crs.NSEQCRS,crs.MCRS,crs.ACRS) as CodigoPai,

            cri.NCODPLC    AS ContaID,

            grc.NCODGRC as GrupoContas,

            CONCAT( crs.ACRS, CONCAT(crs.MCRS, CONCAT(crs.NCON, grc.NCODGRC))) as CodigoBoleto,



            DATEFROMPARTS(CAST(crs.ACRS AS INT), CAST(crs.MCRS AS INT), 1) AS DataReferencia,

            crs.NCODORG,

            crs.NCORCRS as Correlativo,

            crs.NCODPRT CodPortador,

            prt.XDSCPRT NomePortador,

            CASE

            WHEN ISNUMERIC(crs.AVNCCRS) = 1 AND ISNUMERIC(crs.MVNCCRS) = 1 AND ISNUMERIC(crs.IVNCCRS) = 1

            THEN DATEFROMPARTS(CAST(crs.AVNCCRS AS INT), CAST(crs.MVNCCRS AS INT), CAST(crs.IVNCCRS AS INT))

            ELSE NULL

            END AS DataVencimentoOriginal,

        CASE

            WHEN ISNUMERIC(crs.AULTVNCCRS) = 1 AND ISNUMERIC(crs.MULTVNCCRS) = 1 AND ISNUMERIC(crs.IULTVNCCRS) = 1

            THEN DATEFROMPARTS(CAST(crs.AULTVNCCRS AS INT), CAST(crs.MULTVNCCRS AS INT), CAST(crs.IULTVNCCRS AS INT))

            ELSE NULL

            END AS DataVencimentoAtualizada,

            CASE

                WHEN ISNUMERIC(crs.APGTCRS) = 1 AND ISNUMERIC(crs.MPGTCRS) = 1 AND ISNUMERIC(crs.IPGTCRS) = 1

                THEN DATEFROMPARTS(CAST(crs.APGTCRS AS INT), CAST(crs.MPGTCRS AS INT), CAST(crs.IPGTCRS AS INT))

                ELSE NULL

                END AS DataPagamento,

                CASE

                WHEN crs.FTIPCRS = 'P' THEN 'Pago'

                WHEN crs.FTIPCRS = 'C' THEN 'Cancelado'

                WHEN crs.FTIPCRS = 'N' THEN 'Negocia��o de D�vida'

                WHEN crs.FTIPCRS = 'S' THEN 'Splitado'

                WHEN crs.FTIPCRS = 'D' THEN 'Negocia��o de D�vida'

                WHEN ISNUMERIC(crs.AULTVNCCRS) = 1 AND ISNUMERIC(crs.MULTVNCCRS) = 1 AND ISNUMERIC(crs.IULTVNCCRS) = 1

                AND (

                (crs.AULTVNCCRS <> '' AND

                DATEFROMPARTS(CAST(crs.AULTVNCCRS AS INT), CAST(crs.MULTVNCCRS AS INT), CAST(crs.IULTVNCCRS AS INT)) < cast(GETDATE() as date))

                )

                AND crs.FTIPCRS != 'P'

                THEN 'Vencido'

                ELSE 'Em Aberto'

                END AS StatusRecibo,

                crs.NPARCRS as NumeroParcela,



                        crs.NCODNEG AS CodigoNegociacao,

                        cnc.XDSCCNC AS MotivoCancelamento,

                        cri.VPRIORICRI AS ValorOriginal,



                        cri.VPRIDEVCRI

        + (cri.VCRMDEVCRI + cri.VJRSDEVCRI + cri.VMLTDEVCRI) /*Essa parte calcula os juros correntes do atual vencimento, ou seja, da linha RECI por exemplo, diferente dos consectários na CODI (são as linhas de C.Monet, Multa. Juros no front do VS). */

        + (cri.VJRSDEVNEG + cri.VMLTDEVNEG + cri.VCRMDEVNEG + cri.VJPRDEVNEG + cri.VACEDEVNEG) /*Essa parte dos juros só vai existir para boletos de confissão de divida (CODI), são os juros consectários / negociado. Se refere ao montante devido de juros, multa e correções até o momento da confissão de dívida (é a linha de Acr. Neg. no front do VS, só existe em CODI).*/

        AS ValorDevido,



                        CASE WHEN cri.VCRMDEVCRI = 0 THEN NULL ELSE cri.VCRMDEVCRI END AS ValorCorrecaoMonetariaDevido,

                        CASE WHEN cri.VJRSDEVCRI = 0 THEN NULL ELSE cri.VJRSDEVCRI END AS JurosDevido,

                        CASE WHEN cri.VMLTDEVCRI = 0 THEN NULL ELSE cri.VMLTDEVCRI END AS MultaDevida,

                        CASE WHEN cri.VPRIORICRI + cri.VJRSPAGNEG + cri.VMLTPAGNEG + cri.VCRMPAGNEG = 0

                        THEN NULL ELSE cri.VPRIPAGCRI + cri.VCRMPAGCRI + cri.VJRSPAGCRI + cri.VMLTPAGCRI + cri.VCRMPAGNEG + cri.VJRSPAGNEG + cri.VMLTPAGNEG END AS ValorPago,

                        CASE WHEN cri.VCRMPAGCRI = 0 THEN NULL ELSE cri.VCRMPAGCRI END AS ValorCorrecaoMonetariaPago,

                        CASE WHEN cri.VJRSPAGCRI = 0 THEN NULL ELSE cri.VJRSPAGCRI END AS JurosPago,

                        CASE WHEN cri.VMLTPAGCRI = 0 THEN NULL ELSE cri.VMLTPAGCRI END AS MultaPaga

                        FROM {banco}.dbo.CRS_CRS crs

                        INNER JOIN {banco}.dbo.CRS_CRI cri ON crs.NCODORG = cri.NCODORG

                        AND crs.ACRS = cri.ACRS

                        AND crs.MCRS = cri.MCRS

                        AND crs.NRECCRS = cri.NRECCRS

                        AND crs.NSEQCRS = cri.NSEQCRS

                        AND crs.NPARCRS = cri.NPARCRS

                        LEFT JOIN {banco}.dbo.CRS_CNC cnc ON crs.NCODCNC = cnc.NCODCNC

                        LEFT JOIN {banco}.dbo.CRS_PRT prt ON prt.NCODPRT = crs.NCODPRT

                        LEFT JOIN {banco}.dbo.CRS_PLC plc ON plc.NCODPLC = cri.NCODPLC and crs.NCODORG = plc.NCODORGPLC

                        LEFT JOIN {banco}.dbo.CRS_GRC grc ON grc.NCODGRC = plc.NCODGRCPLC

                        --  AQUI COME�A O JOIN COM A TABELA DE UPD PARA RECALCULAR JUROS, MULTA E CORRE��O MONETARIA







            -- Termino join UPD

                        WHERE

                        cri.NCODPLC NOT IN (000100, 000200)

                        /*

                        Os boletos que s�o Splitados, geram um novo boleto, fazendo com que o boleto que foi splitado seja considerado como cancelado,

                        Caso se mantenha os boletos marcados como splitados, pode-se enxergar uma duplicata de valor.



                        J� os boletos cancelados, deixam de gerar receita, por isso tambem s�o filtrados, para que nao impactem e gerem miopia do valor total

                        */

                        AND crs.FTIPCRS NOT IN ('S', 'C')

                        --AND crs.STLUC not in ('SL') /*Filtro removido no dia 07/03/2025 pois precisaremos dos boletos de salas na vis�o de caixa (Patrick C. M. V.)*/

                        AND crs.NCODPRT  

        NOT IN (



                SELECT prt.NCODPRT FROM {banco}.dbo.CRS_PRT prt WHERE prt.XDSCPRT

                    IN ('BAIXA CAUCAO                  ',

                    'BASA - EMPREEND (NI)          ',

                    'BNB.EMPR.- NI                 ',

                    'BNB. EMPRE - NI               ',

                    'BRAD.EMPR.C/C - NI            ',

                    'BRAD.SC2 - NI                 ',

                    'ITAU - DANIEL - NI            ',

                    'ITAU. FPP - NI                ',

                    'ITAU FPP - NI                 ',

                    'PERDA POR PRESCRI��O          ',

                    'RECIPROCIDADE                 ',

                    'SAFRA EMPREE - NI             ',

                    'PERMUTA                       ',

                    'SANT. EMPRE - NI              ',

                    'ITAU EMPREEND (NI)            ',

                    'ITAU - FUNDO - NI             ',

        'SANT.EMPR.- NI                '))

        ),

        PLANO_DE_CONTAS AS (

        SELECT DISTINCT

            MAX(C.NCODGRCPLC) AS CodigoGrupoConta

            ,C.NCODPLC AS CodigoConta

            ,MAX(G.XDSCGRC) AS DescricaoGrupo

            ,MAX(C.XDSCPLC) AS DescricaoConta

            FROM {banco}.dbo.CRS_PLC C

            INNER JOIN {banco}.dbo.CRS_GRC G ON G.NCODGRC = C.NCODGRCPLC

            GROUP BY C.NCODPLC

            ),
-- ESTA NOVA CTE RESOLVE O ERRO DE OBJETO INEXISTENTE ('query_final')
QUERY_INTERMEDIARIA AS (
    SELECT
        PC.DescricaoGrupo [Grupo_Contas],
        BF.ContratoID [Contrato_ID],
        BF.Correlativo [Correlativo],
        BF.CodigoPai [Codigo_Pai],
        BF.NumeroParcela [Numero_Parcela],
        BF.DataVencimentoOriginal [Data_Vencimento_Original],
        BF.DataVencimentoAtualizada [Data_Vencimento_Atualizada],
        SUM(BF.ValorOriginal) [Valor_Original],
        SUM(BF.ValorDevido) [Valor_Devido],
        CASE WHEN (SELECT DISTINCT CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS) FROM {banco}.dbo.CRS_CRS Split WHERE Split.FTIPCRS = 'S' AND BF.CodigoPai = CONCAT(Split.NRECCRS, Split.NSEQCRS, Split.MCRS, Split.ACRS)) IS NOT NULL THEN 'Sim' ELSE 'Nao' END [Split],
        BF.StatusRecibo [Status_Recibo]
    FROM
        BOLETOS_FINANCEIROS BF
    LEFT JOIN
        PLANO_DE_CONTAS PC ON PC.CodigoConta = BF.ContaID
    GROUP BY
        PC.DescricaoGrupo, BF.ContratoID, BF.Correlativo, BF.DataVencimentoAtualizada, BF.DataVencimentoOriginal, BF.CodigoPai, BF.NumeroParcela, BF.StatusRecibo
)
 
SELECT
    QI.*
FROM QUERY_INTERMEDIARIA QI --
WHERE
    QI.Codigo_Pai = '{codigo}'
ORDER BY
    Data_Vencimento_Atualizada DESC;
    
    '''
    cursor.execute(query)
    resultados = cursor.fetchall()
    conn.close()

    return resultados

