import logging
from datetime import datetime
from pathlib import Path
from typing import List

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from core.config import settings
from schemas.execucao import RegistroExecucaoColaborador, StatusExecucao

logger = logging.getLogger(__name__)

CABECALHOS_RELATORIO = [
    "Data Execução",
    "Matrícula",
    "Colaborador",
    "Email",
    "Status",
    "MotivoErro",
]

CABECALHOS_RESUMO = ["Métrica", "Valor"]

PREENCHIMENTO_CABECALHO = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
FONTE_CABECALHO = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
FONTE_NEGRITO = Font(name="Calibri", size=11, bold=True)
BORDA_FINA = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)
ALINHAMENTO_CENTRO = Alignment(horizontal="center", vertical="center")
ALINHAMENTO_ESQUERDA = Alignment(horizontal="left", vertical="center")


def _aplicar_estilo_cabecalho(aba, quantidade_colunas: int) -> None:
    """Aplica estilo padronizado na linha de cabeçalho da aba."""
    for indice_coluna in range(1, quantidade_colunas + 1):
        celula = aba.cell(row=1, column=indice_coluna)
        celula.fill = PREENCHIMENTO_CABECALHO
        celula.font = FONTE_CABECALHO
        celula.alignment = ALINHAMENTO_CENTRO


def _ajustar_largura_colunas(aba) -> None:
    """Ajusta automaticamente a largura das colunas com base no conteúdo."""
    for coluna in aba.columns:
        largura_maxima = max(len(str(celula.value or "")) for celula in coluna)
        letra_coluna = coluna[0].column_letter
        aba.column_dimensions[letra_coluna].width = max(largura_maxima + 4, 14)


class RelatorioService:
    """Serviço responsável pela geração da planilha de controle de execução."""

    @staticmethod
    def gerar_nome_arquivo(momento_execucao: datetime | None = None) -> str:
        """Retorna o nome padronizado da planilha de controle conforme PDD."""
        data_hora = momento_execucao or datetime.now()
        marca_tempo = data_hora.strftime("%d%m%Y-%H%M")
        return f"{marca_tempo}– Envio de Cartão Ponto.xlsx"

    @staticmethod
    def _preencher_aba_resumo(
        planilha: openpyxl.Workbook,
        registros: List[RegistroExecucaoColaborador],
        data_hora: datetime,
        data_inicio_filtro: str | None,
        data_fim_filtro: str | None,
    ) -> None:
        """Cria e preenche a aba 'Resumo Geral' com as métricas consolidadas da execução."""
        aba_resumo = planilha.create_sheet(title="Resumo Geral")

        total_registros = len(registros)
        total_sucesso = sum(
            1
            for registro in registros
            if (registro.status.value if hasattr(registro.status, "value") else str(registro.status))
            == StatusExecucao.SUCESSO.value
        )
        total_erros = total_registros - total_sucesso

        aba_resumo.append(CABECALHOS_RESUMO)
        _aplicar_estilo_cabecalho(aba_resumo, len(CABECALHOS_RESUMO))

        linhas_metricas = [
            ("Data do Filtro - Início", data_inicio_filtro or "Não informado"),
            ("Data do Filtro - Fim", data_fim_filtro or "Não informado"),
            ("Data da Execução", data_hora.strftime("%d/%m/%Y %H:%M:%S")),
            ("Total de Registros na Planilha", total_registros),
            ("Total com Sucesso", total_sucesso),
            ("Total com Falhas / Erros", total_erros),
        ]

        for metrica, valor in linhas_metricas:
            aba_resumo.append([metrica, valor])
            linha_atual = aba_resumo.max_row
            celula_metrica = aba_resumo.cell(row=linha_atual, column=1)
            celula_valor = aba_resumo.cell(row=linha_atual, column=2)

            celula_metrica.font = FONTE_NEGRITO
            celula_metrica.border = BORDA_FINA
            celula_metrica.alignment = ALINHAMENTO_ESQUERDA

            celula_valor.border = BORDA_FINA
            celula_valor.alignment = (
                ALINHAMENTO_CENTRO if isinstance(valor, int) else ALINHAMENTO_ESQUERDA
            )

        _ajustar_largura_colunas(aba_resumo)

    @classmethod
    def gerar_relatorio_execucao(
        cls,
        registros: List[RegistroExecucaoColaborador],
        pasta_destino: str | Path | None = None,
        momento_execucao: datetime | None = None,
        data_inicio_filtro: str | None = None,
        data_fim_filtro: str | None = None,
    ) -> Path:
        """Gera a planilha Excel formatada com o resultado dos envios e resumo geral."""
        data_hora = momento_execucao or datetime.now()
        destino = Path(pasta_destino or settings.REDE_PASTA_RELATORIOS)
        destino.mkdir(parents=True, exist_ok=True)
        caminho_final = destino / cls.gerar_nome_arquivo(data_hora)

        planilha = openpyxl.Workbook()
        aba = planilha.active
        aba.title = "Relatório de Execução"

        aba.append(CABECALHOS_RELATORIO)
        _aplicar_estilo_cabecalho(aba, len(CABECALHOS_RELATORIO))

        for registro in registros:
            status_texto = registro.status.value if hasattr(registro.status, "value") else str(registro.status)
            aba.append([
                registro.data_execucao,
                registro.matricula,
                registro.colaborador,
                registro.email,
                status_texto,
                registro.motivo_erro or "",
            ])
            linha_atual = aba.max_row
            for indice_coluna in range(1, len(CABECALHOS_RELATORIO) + 1):
                celula = aba.cell(row=linha_atual, column=indice_coluna)
                celula.border = BORDA_FINA
                celula.alignment = ALINHAMENTO_CENTRO if indice_coluna in (1, 2, 5) else ALINHAMENTO_ESQUERDA

        _ajustar_largura_colunas(aba)

        cls._preencher_aba_resumo(
            planilha=planilha,
            registros=registros,
            data_hora=data_hora,
            data_inicio_filtro=data_inicio_filtro,
            data_fim_filtro=data_fim_filtro,
        )

        planilha.save(caminho_final)
        logger.info(f"Relatório de execução salvo em: {caminho_final}")
        return caminho_final
