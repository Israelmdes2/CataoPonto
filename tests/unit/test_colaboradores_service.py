import os
import time

import openpyxl
import pytest

from services.colaboradores_service import ColaboradoresService


def _criar_planilha_colaboradores(caminho, matricula="1234", nome="Maria Silva", email="maria@unimed.coop.br"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.cell(3, 1, "Cadastro")
    ws.cell(3, 3, "Nome")
    ws.cell(3, 7, "E-mail")
    ws.cell(4, 1, matricula)
    ws.cell(4, 3, nome)
    ws.cell(4, 7, email)
    wb.save(caminho)
    wb.close()


def test_carregar_colaboradores_nome_com_sufixo(tmp_path):
    arquivo_real = tmp_path / "colaboradores (21.12).xlsx"
    _criar_planilha_colaboradores(arquivo_real, matricula="1001", nome="João Souza", email="joao@unimed.coop.br")

    # Cria arquivo temporário de lock do Excel que deve ser ignorado
    arquivo_temp = tmp_path / "~$colaboradores (21.12).xlsx"
    arquivo_temp.write_text("lock", encoding="utf-8")

    caminho_configurado = tmp_path / "colaboradores.xlsx"
    colaboradores = ColaboradoresService.carregar_colaboradores(str(caminho_configurado))

    assert len(colaboradores) == 1
    assert colaboradores[0].matricula == "1001"
    assert colaboradores[0].nome == "João Souza"
    assert colaboradores[0].email == "joao@unimed.coop.br"


def test_carregar_colaboradores_seleciona_mais_recente(tmp_path):
    antiga = tmp_path / "colaboradores (10.12).xlsx"
    recente = tmp_path / "colaboradores (21.12).xlsx"
    _criar_planilha_colaboradores(antiga, matricula="1001", email="antiga@unimed.coop.br")
    _criar_planilha_colaboradores(recente, matricula="2002", email="recente@unimed.coop.br")

    agora = time.time()
    os.utime(antiga, (agora - 100, agora - 100))
    os.utime(recente, (agora, agora))

    colaboradores = ColaboradoresService.carregar_colaboradores(str(tmp_path / "colaboradores.xlsx"))

    assert len(colaboradores) == 1
    assert colaboradores[0].matricula == "2002"
    assert colaboradores[0].email == "recente@unimed.coop.br"


def test_carregar_colaboradores_arquivo_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        ColaboradoresService.carregar_colaboradores(str(tmp_path / "colaboradores.xlsx"))
