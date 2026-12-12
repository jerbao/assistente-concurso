import asyncio
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field

from assistente.agentes import agente, multiagente, workflow
from assistente.api.rotas_edital import processarEnvioEdital
from assistente.api.rotas_edital import roteador as roteadorEdital
from assistente.conhecimento import material
from assistente.estudo.escopo import Escopo
from assistente.infra import config

_ = config.PASTA_DADOS

ARQUITETURAS = {
    "workflow": workflow,
    "agente": agente,
    "multiagente": multiagente,
}
ARQUITETURA = os.getenv("ARQUITETURA") or "agente"
LIMITE_UPLOAD_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Assistente de Concurso")
app.include_router(roteadorEdital)


class PedidoEscopo(BaseModel):
    # Base escolhida pelo estudante. materiais ausente = todo o material; lista vazia = nenhum.
    materiais: list[str] | None = Field(default=None, max_length=200)
    usarEdital: bool = True

    def escopo(self) -> Escopo:
        arquivos = None if self.materiais is None else tuple(Path(nome).name for nome in self.materiais)
        return Escopo(arquivos=arquivos, usarEdital=self.usarEdital)


class PedidoChat(PedidoEscopo):
    conversaId: str
    mensagem: str


class PedidoAprovacao(PedidoEscopo):
    conversaId: str
    aprovado: bool


def obterArquitetura():
    arquiteturaSelecionada = ARQUITETURAS.get(ARQUITETURA)
    if arquiteturaSelecionada is None:
        raise HTTPException(
            status_code=500,
            detail=f"Arquitetura inválida: {ARQUITETURA}",
        )
    return arquiteturaSelecionada


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "arquitetura": ARQUITETURA}


@app.post("/material")
async def enviarMaterial(
    arquivo: UploadFile = File(...),
    tipo: Literal["edital", "material"] = Form(...),
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
    conteudo = await arquivo.read()
    if len(conteudo) > LIMITE_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Arquivo excede o limite de 10 MB.",
        )
    sufixo = Path(arquivo.filename or "documento.pdf").suffix or ".pdf"
    caminhoTemporario = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=sufixo) as temporario:
            temporario.write(conteudo)
            caminhoTemporario = Path(temporario.name)
        if tipo == "edital":
            return await processarEnvioEdital(usuarioId, caminhoTemporario)
        nomeOriginal = Path(arquivo.filename or "material.pdf").name
        trechosIndexados = material.indexarPdf(usuarioId, caminhoTemporario, nomeOriginal)
        return {
            "tipo": "material",
            "trechosIndexados": trechosIndexados,
        }
    finally:
        if caminhoTemporario and caminhoTemporario.exists():
            caminhoTemporario.unlink()


@app.get("/material")
async def listarMaterial(usuarioId: str = Header(..., alias="X-Usuario")) -> list[dict]:
    return await asyncio.to_thread(material.listarArquivos, usuarioId)


@app.post("/chat")
async def chat(
    pedido: PedidoChat,
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
    arquiteturaSelecionada = obterArquitetura()
    resposta = await arquiteturaSelecionada.responder(
        usuarioId,
        pedido.conversaId,
        pedido.mensagem,
        pedido.escopo(),
    )
    return asdict(resposta)


@app.post("/aprovar")
async def aprovar(
    pedido: PedidoAprovacao,
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
    arquiteturaSelecionada = obterArquitetura()
    resposta = await arquiteturaSelecionada.aprovar(
        usuarioId,
        pedido.conversaId,
        pedido.aprovado,
        pedido.escopo(),
    )
    return asdict(resposta)
