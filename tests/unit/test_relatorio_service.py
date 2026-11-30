from datetime import datetime

import openpyxl

from schemas.execucao import RegistroExecucaoColaborador, StatusExecucao
from services.relatorio_service import RelatorioService


def test_gerar_relatorio_execucao_com_resumo_geral(tmp_path):
    momento = datetime(2026, 11, 23, 14, 30, 0)
    registros = [
        RegistroExecucaoColaborador(
            data_execucao="23/11/2026 14:30:00",
            matricula="101",
            colaborador="Ana Maria",
            email="ana@empresa.com",
            status=StatusExecucao.SUCESSO,
            motivo_erro="",
        ),
        RegistroExecucaoColaborador(
            data_execucao="23/11/2026 14:30:00",
            matricula="102",
            colaborador="Bruno Souza",
            email="bruno@empresa.com",
            status=StatusExecucao.SUCESSO,
            motivo_erro="",
        ),
        RegistroExecucaoColaborador(
            data_execucao="23/11/2026 14:30:00",
            matricula="103",
            colaborador="Carlos Lima",
            email="carlos@empresa.com",
            status=StatusExecucao.ERRO,
            motivo_erro="Cartão individual 103.pdf não encontrado.",
        ),
    ]

    caminho = RelatorioService.gerar_relatorio_execucao(
        registros=registros,
        pasta_destino=tmp_path,
        momento_execucao=momento,
        data_inicio_filtro="20/10/2026",
        data_fim_filtro="19/11/2026",
    )

    assert caminho.exists()

    planilha = openpyxl.load_workbook(caminho)
    assert planilha.sheetnames == ["Relatório de Execução", "Resumo Geral"]

    aba_execucao = planilha["Relatório de Execução"]
    assert aba_execucao.max_row == 4

    aba_resumo = planilha["Resumo Geral"]
    metricas = {
        aba_resumo.cell(row=linha, column=1).value: aba_resumo.cell(row=linha, column=2).value
        for linha in range(2, aba_resumo.max_row + 1)
    }

    assert aba_resumo.cell(row=1, column=1).value == "Métrica"
    assert aba_resumo.cell(row=1, column=2).value == "Valor"
    assert metricas["Data do Filtro - Início"] == "20/10/2026"
    assert metricas["Data do Filtro - Fim"] == "19/11/2026"
    assert metricas["Data da Execução"] == "23/11/2026 14:30:00"
    assert metricas["Total de Registros na Planilha"] == 3
    assert metricas["Total com Sucesso"] == 2
    assert metricas["Total com Falhas / Erros"] == 1

