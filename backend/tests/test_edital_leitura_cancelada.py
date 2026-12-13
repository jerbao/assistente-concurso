import tempfile
import threading
import time

import pytest

from assistente.api import tarefas
from assistente.conhecimento.edital import leitura
from tests.test_api_edital import CABECALHO, aguardar, enviarEdital

PAGINAS_DO_EXEMPLO = 55
ATRASO_POR_PAGINA = 0.2
TEXTO = "texto do edital " * 20  # lerPaginas recusa PDF com pouco texto


class LeitorLento:
    lidas = 0

    class _Pagina:
        def extract_text(self):
            time.sleep(ATRASO_POR_PAGINA)
            LeitorLento.lidas += 1
            return TEXTO

    def __init__(self, caminho):
        self.pages = [self._Pagina() for _ in range(PAGINAS_DO_EXEMPLO)]


class LeitorContado:
    lidas = 0

    class _Pagina:
        def extract_text(self):
            LeitorContado.lidas += 1
            return TEXTO

    def __init__(self, caminho):
        self.pages = [self._Pagina() for _ in range(3)]


def test_parar_ja_setado_levanta_leitura_cancelada_sem_ler_paginas(monkeypatch):
    LeitorContado.lidas = 0
    monkeypatch.setattr(leitura, "PdfReader", LeitorContado)
    parar = threading.Event()
    parar.set()

    with pytest.raises(leitura.LeituraCancelada):
        leitura.lerPaginas(None, parar)  # type: ignore[arg-type]

    assert LeitorContado.lidas == 0


@pytest.mark.parametrize("parar", [None, threading.Event()])
def test_sem_parar_ou_com_parar_livre_le_todas_as_paginas(monkeypatch, parar):
    LeitorContado.lidas = 0
    monkeypatch.setattr(leitura, "PdfReader", LeitorContado)

    assert leitura.lerPaginas(None, parar) == [TEXTO] * 3  # type: ignore[arg-type]
    assert LeitorContado.lidas == 3


def test_timeout_da_tarefa_faz_a_thread_de_leitura_parar_e_vira_504(cliente, monkeypatch, tmp_path):
    pasta = tmp_path / "temporarios"
    pasta.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(pasta))
    LeitorLento.lidas = 0
    monkeypatch.setattr(leitura, "PdfReader", LeitorLento)
    monkeypatch.setattr(tarefas, "TEMPO_MAXIMO_SEGUNDOS", 0.5)

    resposta = enviarEdital(cliente)
    estado = aguardar(cliente, resposta)

    assert estado["status"] == "erro"
    assert estado["codigo"] == 504  # LeituraCancelada não vira 422 nem 500
    time.sleep(1)
    lidasDepois = LeitorLento.lidas
    time.sleep(1)
    assert LeitorLento.lidas == lidasDepois
    assert lidasDepois < PAGINAS_DO_EXEMPLO // 2
    assert list(pasta.iterdir()) == []
    final = cliente.get(f"/tarefas/{resposta.json()['tarefa']}", headers=CABECALHO).json()
    assert (final["status"], final["codigo"]) == ("erro", 504)
