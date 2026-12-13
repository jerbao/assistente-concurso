"""Schemas Pydantic de entrada/saída e validação de cabeçalhos da API."""

import re
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from assistente.conhecimento.edital.modelos import Edital, ResumoEdital
from assistente.conhecimento.material import USUARIO_BASE
from assistente.estudo.escopo import Escopo

PADRAO_USUARIO = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def validarUsuario(usuarioId: str = Header(..., alias="X-Usuario")) -> str:
    valor = usuarioId.strip()
    if valor == USUARIO_BASE:
        raise HTTPException(status_code=422, detail="Identificador de usuário reservado.")
    if not PADRAO_USUARIO.fullmatch(valor):
        raise HTTPException(
            status_code=422,
            detail="Cabeçalho X-Usuario inválido: use 1 a 64 caracteres (letras, números, '.', '_' ou '-').",
        )
    return valor


UsuarioId = Annotated[str, Depends(validarUsuario)]


class PedidoEscopo(BaseModel):
    # Base escolhida pelo estudante. materiais ausente = todo o material; lista vazia = nenhum.
    materiais: list[str] | None = Field(default=None, max_length=200)
    usarLeis: bool = False
    usarEdital: bool = True

    def escopo(self) -> Escopo:
        arquivos = None if self.materiais is None else tuple(Path(nome).name for nome in self.materiais)
        return Escopo(arquivos=arquivos, usarEdital=self.usarEdital, usarLeis=self.usarLeis)


class PedidoChat(PedidoEscopo):
    conversaId: str = Field(min_length=1, max_length=128)
    mensagem: str = Field(min_length=1, max_length=10_000)


class PedidoAprovacao(PedidoEscopo):
    conversaId: str = Field(min_length=1, max_length=128)
    aprovado: bool
    # Configuração ajustada pelo estudante no formulário (ex.: caderno); só campos visíveis da ferramenta valem.
    argumentos: dict[str, Any] | None = Field(default=None, max_length=20)


class RespostaHealth(BaseModel):
    status: Literal["ok"]
    arquitetura: str


class ItemMaterial(BaseModel):
    arquivo: str
    trechos: int
    url: str | None = Field(default=None, description="Link de origem, só para material vindo da web")
    titulo: str | None = Field(default=None, description="Título da página, só para material vindo da web")
    assunto: str | None = Field(default=None, description="Assunto buscado que trouxe a página")


class PedidoMaterialWeb(BaseModel):
    assunto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class RespostaMaterialWeb(BaseModel):
    materiais: list[ItemMaterial]


class RespostaRemocaoMaterial(BaseModel):
    arquivo: str
    trechosRemovidos: int


class RespostaUploadMaterial(BaseModel):
    tipo: Literal["material"]
    trechosIndexados: int


class RespostaUploadEdital(BaseModel):
    tipo: Literal["edital"]
    resumo: ResumoEdital


class RespostaConfirmacaoEdital(BaseModel):
    status: Literal["salvo"]
    edital: Edital


class AprovacaoPendente(BaseModel):
    ferramenta: str
    argumentos: dict[str, Any] = Field(default_factory=dict)


class Cartao(BaseModel):
    tipo: Literal["caderno"]
    id: str
    titulo: str
    total: int


class RespostaChat(BaseModel):
    texto: str
    ferramentas: list[str] = Field(default_factory=list)
    agentes: list[str] = Field(default_factory=list)
    aprovacaoPendente: AprovacaoPendente | None = None
    bloqueio: str | None = None
    cartoes: list[Cartao] = Field(default_factory=list)
