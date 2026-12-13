import asyncio
import logging
import time
import uuid
from collections.abc import Coroutine
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from assistente.api.schemas import RespostaUploadEdital, UsuarioId
from assistente.conhecimento.edital.modelos import ResultadoExtracao

roteador = APIRouter(prefix="/tarefas", tags=["tarefas"])

MAXIMO_SIMULTANEAS = 2
TEMPO_MAXIMO_SEGUNDOS = 300
GUARDAR_PRONTA_SEGUNDOS = 600

# shortcut: tarefas só na memória do processo, somem num restart e exigem 1 réplica; trocar por fila se o backend escalar
_tarefas: dict[str, dict] = {}
# fila sem tamanho máximo, aceito para a demo: quem troca o X-Usuario enfileira PDFs na memória
_vagas = asyncio.Semaphore(MAXIMO_SIMULTANEAS)


class RespostaTarefa(BaseModel):
    tarefa: str


class EstadoTarefa(BaseModel):
    status: Literal["fila", "rodando", "pronta", "erro"]
    resultado: RespostaUploadEdital | ResultadoExtracao | None = None
    erro: str | None = None
    codigo: int | None = None


def _limparAntigas() -> None:
    limite = time.monotonic() - GUARDAR_PRONTA_SEGUNDOS
    for tarefaId in [t for t, r in _tarefas.items() if r.get("fim", limite + 1) < limite]:
        del _tarefas[tarefaId]


def exigirLivre(usuarioId: str) -> None:
    """Uma tarefa por usuário: evita que um envio antigo grave o rascunho por cima do novo."""
    _limparAntigas()
    if any(r["usuario"] == usuarioId and r["estado"].status in ("fila", "rodando") for r in _tarefas.values()):
        raise HTTPException(status_code=429, detail="Ainda estou lendo o edital anterior. Espere terminar.")


def iniciar(usuarioId: str, trabalho: Coroutine[Any, Any, RespostaUploadEdital | ResultadoExtracao]) -> RespostaTarefa:
    try:
        exigirLivre(usuarioId)
    except HTTPException:
        trabalho.close()
        raise
    tarefaId = uuid.uuid4().hex
    registro: dict = {"usuario": usuarioId, "estado": EstadoTarefa(status="fila")}

    async def rodar():
        try:
            async with _vagas:
                registro["estado"] = EstadoTarefa(status="rodando")
                async with asyncio.timeout(TEMPO_MAXIMO_SEGUNDOS):
                    resultado = await trabalho
            registro["estado"] = EstadoTarefa(status="pronta", resultado=resultado)
        except HTTPException as erro:
            registro["estado"] = EstadoTarefa(status="erro", erro=str(erro.detail), codigo=erro.status_code)
        except TimeoutError:
            registro["estado"] = EstadoTarefa(status="erro", erro="A leitura do edital demorou demais.", codigo=504)
        except Exception:
            logging.getLogger(__name__).exception("Falha na tarefa %s", tarefaId)
            registro["estado"] = EstadoTarefa(status="erro", erro="Falha inesperada ao processar o edital.", codigo=500)
        finally:
            registro["fim"] = time.monotonic()

    registro["task"] = asyncio.create_task(rodar())
    _tarefas[tarefaId] = registro
    return RespostaTarefa(tarefa=tarefaId)


@roteador.get("/{tarefaId}", response_model=EstadoTarefa, response_model_exclude_none=True)
async def consultarTarefa(tarefaId: str, usuarioId: UsuarioId) -> EstadoTarefa:
    registro = _tarefas.get(tarefaId)
    if registro is None or registro["usuario"] != usuarioId:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    # a tarefa pronta fica até a limpeza: se a resposta se perder, a próxima consulta ainda a encontra
    return registro["estado"]
