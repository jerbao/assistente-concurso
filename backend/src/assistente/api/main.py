import asyncio
import logging
import tempfile
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, Response, UploadFile

from assistente.agentes import agente, multiagente, workflow
from assistente.api.rotas_cadernos import roteador as roteadorCadernos
from assistente.api.rotas_edital import processarEnvioEdital
from assistente.api.rotas_edital import roteador as roteadorEdital
from assistente.api.rotas_estudo import roteador as roteadorEstudo
from assistente.api.schemas import (
    ItemMaterial,
    PedidoAprovacao,
    PedidoChat,
    PedidoMaterialWeb,
    RespostaChat,
    RespostaHealth,
    RespostaMaterialWeb,
    RespostaRemocaoMaterial,
    RespostaUploadMaterial,
    UsuarioId,
)
from assistente.api.tarefas import RespostaTarefa
from assistente.api.tarefas import roteador as roteadorTarefas
from assistente.conhecimento import material, material_web
from assistente.infra import config, observabilidade

_ = config.PASTA_DADOS

ARQUITETURAS = {
    "workflow": workflow,
    "agente": agente,
    "multiagente": multiagente,
}
ARQUITETURA = config.ARQUITETURA
LIMITE_UPLOAD_BYTES = 10 * 1024 * 1024


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    async def carregarLeis():
        try:
            await asyncio.to_thread(material.prepararLeisBase)
        except Exception:
            logging.getLogger(__name__).exception("Falha ao indexar as leis base")

    tarefa = asyncio.create_task(carregarLeis())
    try:
        yield
    finally:
        await tarefa
    await asyncio.to_thread(observabilidade.descarregar)


app = FastAPI(
    title="Assistente de Concurso",
    version="0.1.0",
    root_path=config.settings.ROOT_PATH,
    lifespan=ciclo_de_vida,
)
app.include_router(roteadorEdital)
app.include_router(roteadorCadernos)
app.include_router(roteadorEstudo)
app.include_router(roteadorTarefas)


def obterArquitetura():
    arquiteturaSelecionada = ARQUITETURAS.get(ARQUITETURA)
    if arquiteturaSelecionada is None:
        raise HTTPException(
            status_code=500,
            detail=f"Arquitetura inválida: {ARQUITETURA}",
        )
    return arquiteturaSelecionada


@app.get("/health", response_model=RespostaHealth)
async def health() -> RespostaHealth:
    return RespostaHealth(status="ok", arquitetura=ARQUITETURA)


@app.post("/material", response_model=RespostaTarefa | RespostaUploadMaterial)
async def enviarMaterial(
    usuarioId: UsuarioId,
    resposta: Response,
    arquivo: UploadFile = File(...),
    tipo: Literal["edital", "material"] = Form(...),
) -> RespostaTarefa | RespostaUploadMaterial:
    """Material é indexado na hora. Edital devolve 202 com a tarefa; os cargos saem em GET /tarefas/{id}."""
    conteudo = await arquivo.read()
    if len(conteudo) > LIMITE_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Arquivo excede o limite de 10 MB.",
        )
    if not conteudo.startswith(b"%PDF"):
        raise HTTPException(status_code=422, detail="O arquivo enviado precisa ser um PDF.")
    sufixo = Path(arquivo.filename or "documento.pdf").suffix or ".pdf"
    caminhoTemporario = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=sufixo) as temporario:
            temporario.write(conteudo)
            caminhoTemporario = Path(temporario.name)
        if tipo == "edital":
            resposta.status_code = 202
            return await processarEnvioEdital(usuarioId, caminhoTemporario)
        nomeOriginal = Path(arquivo.filename or "material.pdf").name
        trechosIndexados = material.indexarPdf(usuarioId, caminhoTemporario, nomeOriginal)
        return RespostaUploadMaterial(tipo="material", trechosIndexados=trechosIndexados)
    finally:
        if caminhoTemporario and caminhoTemporario.exists():
            caminhoTemporario.unlink()


@app.get("/material", response_model=list[ItemMaterial], response_model_exclude_none=True)
async def listarMaterial(usuarioId: UsuarioId) -> list[dict]:
    return await asyncio.to_thread(material.listarArquivos, usuarioId)


@app.post("/material/web", response_model=RespostaMaterialWeb)
async def adicionarMaterialDaWeb(pedido: PedidoMaterialWeb, usuarioId: UsuarioId) -> RespostaMaterialWeb:
    """Ação do aluno: busca o assunto na web, lê até 3 páginas e as indexa como material dele."""
    try:
        adicionados = await asyncio.to_thread(material_web.adicionarDaWeb, usuarioId, pedido.assunto)
    except material_web.ErroMaterialWeb as erro:
        raise HTTPException(status_code=erro.status, detail=str(erro)) from erro
    return RespostaMaterialWeb(materiais=[ItemMaterial(**item) for item in adicionados])


@app.delete("/material", response_model=RespostaRemocaoMaterial)
async def removerMaterial(
    usuarioId: UsuarioId, arquivo: str = Query(min_length=1, max_length=255)
) -> RespostaRemocaoMaterial:
    """Tira um PDF do índice do usuário; as respostas deixam de citar esse arquivo."""
    removidos = await asyncio.to_thread(material.apagarArquivo, usuarioId, arquivo)
    if not removidos:
        raise HTTPException(status_code=404, detail="Material não encontrado.")
    return RespostaRemocaoMaterial(arquivo=arquivo, trechosRemovidos=removidos)


@app.post("/chat", response_model=RespostaChat)
async def chat(
    pedido: PedidoChat,
    usuarioId: UsuarioId,
) -> dict:
    arquiteturaSelecionada = obterArquitetura()
    resposta = await arquiteturaSelecionada.responder(
        usuarioId,
        pedido.conversaId,
        pedido.mensagem,
        pedido.escopo(),
    )
    return asdict(resposta)


@app.post("/aprovar", response_model=RespostaChat)
async def aprovar(
    pedido: PedidoAprovacao,
    usuarioId: UsuarioId,
) -> dict:
    arquiteturaSelecionada = obterArquitetura()
    resposta = await arquiteturaSelecionada.aprovar(
        usuarioId,
        pedido.conversaId,
        pedido.aprovado,
        pedido.escopo(),
        argumentos=pedido.argumentos.model_dump(exclude_none=True) if pedido.argumentos else None,
    )
    return asdict(resposta)
