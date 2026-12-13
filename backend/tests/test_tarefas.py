import asyncio
import threading
import time

import pytest

from assistente.api import tarefas
from assistente.conhecimento.edital import extracao, leitura
from tests.conftest import CAMINHO_EDITAL_EXEMPLO
from tests.test_api_edital import CABECALHO, aguardar, enviarEdital, esperar


def test_ler_tarefa_pronta_duas_vezes_devolve_o_mesmo_resultado(cliente, extracaoFalsa):
    resposta = enviarEdital(cliente)
    estado = aguardar(cliente, resposta)
    url = f"/tarefas/{resposta.json()['tarefa']}"

    assert estado["status"] == "pronta"
    assert estado["resultado"]["resumo"]["cargos"] == ["Analista Judiciário"]
    assert cliente.get(url, headers=CABECALHO).json() == estado
    assert cliente.get(url, headers=CABECALHO).json() == estado


def test_tarefa_de_outro_usuario_da_404_e_nao_apaga_a_do_dono(cliente, extracaoFalsa):
    tarefa = enviarEdital(cliente).json()["tarefa"]

    assert cliente.get(f"/tarefas/{tarefa}", headers={"X-Usuario": "bia"}).status_code == 404
    assert cliente.get("/tarefas/inexistente", headers=CABECALHO).status_code == 404
    assert esperar(cliente, tarefa)["status"] == "pronta"


def test_excecao_inesperada_vira_erro_500_sem_derrubar_a_api(cliente, monkeypatch):
    async def quebrar(paginas, modelo=None):
        raise RuntimeError("boom")

    monkeypatch.setattr(extracao, "extrairResumo", quebrar)

    estado = aguardar(cliente, enviarEdital(cliente))

    assert estado["status"] == "erro"
    assert estado["codigo"] == 500
    assert "boom" not in estado["erro"]
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404


def devagar(segundos):
    async def resumo(paginas, modelo=None):
        await asyncio.sleep(segundos)
        raise extracao.ErroExtracao("sem cargos")

    return resumo


def test_segundo_envio_do_mesmo_usuario_da_429_sem_apagar_rascunho_e_outro_usuario_passa(
    cliente, extracaoFalsa, monkeypatch
):
    primeira = aguardar(cliente, enviarEdital(cliente))
    assert primeira["status"] == "pronta"
    monkeypatch.setattr(extracao, "extrairResumo", devagar(0.3))
    rodando = enviarEdital(cliente)
    assert rodando.status_code == 202

    barrado = enviarEdital(cliente)
    outro = cliente.post(
        "/material",
        headers={"X-Usuario": "bia"},
        files={"arquivo": ("edital.pdf", b"x", "application/pdf")},
        data={"tipo": "edital"},
    )

    assert barrado.status_code == 429
    assert "Ainda estou lendo" in barrado.json()["detail"]
    assert outro.status_code != 429
    assert aguardar(cliente, rodando)["status"] == "erro"


def test_429_nao_apaga_o_rascunho(cliente, extracaoFalsa, monkeypatch):
    aguardar(cliente, enviarEdital(cliente))

    async def cargoLento(paginas, cargo, modelo=None):
        await asyncio.sleep(0.3)
        raise extracao.ErroExtracao("sem cargos")

    monkeypatch.setattr(extracao, "extrairCargo", cargoLento)
    rodando = cliente.post("/edital/extrair", headers=CABECALHO, json={"cargo": "Analista"})

    assert enviarEdital(cliente).status_code == 429
    assert aguardar(cliente, rodando)["codigo"] == 422
    assert cliente.post("/edital/extrair", headers=CABECALHO, json={"cargo": "Analista"}).status_code == 202


def test_timeout_vira_erro_504(cliente, monkeypatch):
    monkeypatch.setattr(tarefas, "TEMPO_MAXIMO_SEGUNDOS", 0.05)
    monkeypatch.setattr(extracao, "extrairResumo", devagar(2))

    estado = aguardar(cliente, enviarEdital(cliente))

    assert estado["status"] == "erro"
    assert estado["codigo"] == 504


def test_tarefa_pronta_e_nao_lida_some_depois_de_GUARDAR_PRONTA_SEGUNDOS(cliente, extracaoFalsa, monkeypatch):
    velha = enviarEdital(cliente).json()["tarefa"]
    fim = time.monotonic() + 30  # a leitura do PDF de exemplo (~3 s) roda dentro da tarefa
    while "fim" not in tarefas._tarefas[velha] and time.monotonic() < fim:
        time.sleep(0.01)
    monkeypatch.setattr(tarefas, "GUARDAR_PRONTA_SEGUNDOS", -1)

    assert aguardar(cliente, enviarEdital(cliente))["status"] == "pronta"

    assert cliente.get(f"/tarefas/{velha}", headers=CABECALHO).status_code == 404


def enviarComo(cliente, usuario):
    return cliente.post(
        "/material",
        headers={"X-Usuario": usuario},
        files={"arquivo": ("edital.pdf", CAMINHO_EDITAL_EXEMPLO.read_bytes(), "application/pdf")},
        data={"tipo": "edital"},
    )


def status(cliente, resposta, usuario):
    return cliente.get(f"/tarefas/{resposta.json()['tarefa']}", headers={"X-Usuario": usuario}).json()["status"]


def esperarStatus(cliente, resposta, usuario, aceitos):
    fim = time.monotonic() + 30  # a leitura do PDF de exemplo (~3 s) roda dentro da tarefa
    while time.monotonic() < fim:
        atual = status(cliente, resposta, usuario)
        if atual in aceitos:
            return atual
        time.sleep(0.01)
    raise AssertionError(f"status nunca chegou a {aceitos}")


@pytest.fixture
def vagasOcupadas(cliente, extracaoFalsa, monkeypatch):
    resumoFalso = extracao.extrairResumo
    liberar = threading.Event()
    chamadas = []

    async def resumo(paginas, modelo=None):
        chamadas.append(1)
        if len(chamadas) <= 2:
            while not liberar.is_set():
                await asyncio.sleep(0.01)
        return await resumoFalso(paginas, modelo)

    monkeypatch.setattr(extracao, "extrairResumo", resumo)
    monkeypatch.setattr(tarefas, "_vagas", asyncio.Semaphore(tarefas.MAXIMO_SIMULTANEAS))
    for usuario in ("bia", "caro"):
        esperarStatus(cliente, enviarComo(cliente, usuario), usuario, ("rodando",))
    cliente.liberar = liberar.set
    yield cliente
    liberar.set()


def test_com_vagas_ocupadas_fica_na_fila_sem_504_e_depois_roda(vagasOcupadas, monkeypatch):
    # a leitura do PDF conta no prazo da tarefa: 0,2 s de leitura cabem em 1 s, a fila (1,6 s) não cabe
    paginas = leitura.lerPaginas(CAMINHO_EDITAL_EXEMPLO)

    def lerDevagar(caminho, parar=None):
        time.sleep(0.2)
        return paginas

    monkeypatch.setattr(leitura, "lerPaginas", lerDevagar)
    monkeypatch.setattr(tarefas, "TEMPO_MAXIMO_SEGUNDOS", 1.0)
    ana = enviarComo(vagasOcupadas, "ana")

    time.sleep(1.6)
    assert status(vagasOcupadas, ana, "ana") == "fila"

    vagasOcupadas.liberar()
    assert esperarStatus(vagasOcupadas, ana, "ana", ("rodando", "pronta", "erro")) in ("rodando", "pronta")
    assert esperarStatus(vagasOcupadas, ana, "ana", ("pronta", "erro")) == "pronta"


def test_segundo_post_do_mesmo_usuario_com_tarefa_na_fila_da_429(vagasOcupadas):
    ana = enviarComo(vagasOcupadas, "ana")
    assert status(vagasOcupadas, ana, "ana") == "fila"

    assert enviarComo(vagasOcupadas, "ana").status_code == 429
