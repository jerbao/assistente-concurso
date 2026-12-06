from dataclasses import asdict
import os
from pathlib import Path
import tempfile
from typing import Literal

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel

import config
import edital
import material
from arquiteturas import agente, multiagente, workflow

_ = config.PASTA_DADOS

ARQUITETURAS = {
    "workflow": workflow,
    "agente": agente,
    "multiagente": multiagente,
}
ARQUITETURA = os.getenv("ARQUITETURA") or "agente"
LIMITE_UPLOAD_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Assistente de Concurso")


class PedidoChat(BaseModel):
    conversaId: str
    mensagem: str


class PedidoAprovacao(BaseModel):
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
            editalExtraido = edital.extrairEdital(caminhoTemporario)
            edital.salvarEdital(usuarioId, editalExtraido)
            return {
                "tipo": "edital",
                "edital": editalExtraido.model_dump(mode="json"),
            }
        trechosIndexados = material.indexarPdf(usuarioId, caminhoTemporario)
        return {
            "tipo": "material",
            "trechosIndexados": trechosIndexados,
        }
    finally:
        if caminhoTemporario and caminhoTemporario.exists():
            caminhoTemporario.unlink()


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
    )
    return asdict(resposta)
