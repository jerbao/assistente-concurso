"""Ferramentas criarResumo e criarPlano do chat: geram, devolvem o cartão e respeitam a base da conversa."""

import asyncio
import json
from datetime import date

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from assistente.agentes import base
from assistente.estudo import perfil
from assistente.estudo.escopo import Escopo
from assistente.estudo.geracao import ErroGeracao
from assistente.estudo.plano import Plano
from assistente.estudo.resumos import Resumo
from assistente.ferramentas import cliente
from assistente.ferramentas.grupos import plano as grupoPlano
from assistente.ferramentas.grupos import resumo as grupoResumo

ID = "b" * 32


def resumoFalso(titulo: str = "Atenção", secoes: int = 3) -> Resumo:
    return Resumo.model_validate(
        {
            "id": ID,
            "assunto": titulo,
            "estilo": "topicos",
            "titulo": titulo,
            "criadoEm": "2026-12-14T10:00:00+00:00",
            "secoes": [
                {"titulo": f"S{n}", "conteudo": "x", "fontes": [{"arquivo": "a.pdf", "pagina": n}]}
                for n in range(1, secoes + 1)
            ],
        }
    )


@pytest.fixture
def resumoGerado(monkeypatch):
    chamadas = []

    async def gerarFalso(usuarioId, configuracao, arquivos, modelo=None):
        chamadas.append({"usuarioId": usuarioId, "configuracao": configuracao, "arquivos": arquivos})
        return resumoFalso(configuracao.assunto)

    monkeypatch.setattr(grupoResumo.resumos, "gerarResumo", gerarFalso)
    return chamadas


def test_resumo_devolve_o_resumo_inteiro_e_vira_cartao(resumoGerado):
    saida = asyncio.run(grupoResumo.criarResumo("ana", "  mecanismo de   atenção ", "detalhado", False, ["x/a.pdf"]))

    chamada = resumoGerado[0]
    assert chamada["arquivos"] == ["a.pdf"]
    assert chamada["configuracao"].assunto == "mecanismo de atenção"
    assert chamada["configuracao"].estilo == "detalhado"
    cartao = base.cartaoDoResultado(saida)
    assert cartao["tipo"] == "resumo" and cartao["id"] == ID and cartao["total"] == 3
    assert cartao["resumo"]["secoes"][0]["titulo"] == "S1"


def test_resumo_do_pdf_inteiro_usa_o_nome_do_pdf(resumoGerado):
    asyncio.run(grupoResumo.criarResumo("ana", "", "topicos", True, ["Aula 07 - YOLO.pdf"]))
    assert resumoGerado[0]["configuracao"].pdfInteiro is True
    assert resumoGerado[0]["configuracao"].assunto == "Aula 07 - YOLO"


def test_resumo_do_pdf_inteiro_sem_pdf_escolhido_nao_gera(resumoGerado):
    assert asyncio.run(grupoResumo.criarResumo("ana", "", "topicos", True, None)) == grupoResumo.SEM_PDF_ESCOLHIDO
    assert "assunto" in asyncio.run(grupoResumo.criarResumo("ana", "  ", "topicos", False, None))
    assert resumoGerado == []


def test_erro_do_resumo_volta_como_texto_e_nao_vira_cartao(monkeypatch):
    async def falhar(*_args, **_kwargs):
        raise ErroGeracao("Não achei nada sobre isso no material escolhido.")

    monkeypatch.setattr(grupoResumo.resumos, "gerarResumo", falhar)
    saida = asyncio.run(grupoResumo.criarResumo("ana", "crase"))
    assert saida.startswith("Não achei nada")
    assert base.cartaoDoResultado(saida) is None


@pytest.fixture
def planoGerado(tmp_path, monkeypatch):
    monkeypatch.setattr(perfil, "ARQUIVO_BANCO", tmp_path / "estudo.db")
    perfil.salvarPerfil("ana", perfil.Perfil(horasSemana=10, dificuldades="crase"))
    chamadas = []

    async def gerarFalso(usuarioId, perfilEstudo, arquivos, usarEdital, modelo=None, hoje=None):
        chamadas.append({"perfil": perfilEstudo, "arquivos": arquivos, "usarEdital": usarEdital})
        return Plano.model_validate(
            {
                "id": ID,
                "criadoEm": "2026-12-14T10:00:00+00:00",
                "calculadoEm": "2026-12-14",
                "origem": "materiais",
                "objetivo": "prova",
                "horasSemana": perfilEstudo.horasSemana,
                "duracoes": perfilEstudo.duracoes.model_dump(),
                "dataProva": perfilEstudo.dataProva,
                "assuntos": [
                    {"id": f"a{n}", "nome": f"Assunto {n}", "prioridade": "alta", "pontuacao": 10, "motivos": []}
                    for n in range(1, 5)
                ],
                "dias": [
                    {"data": "2026-12-15", "blocos": [{"id": "x", "tipo": "teoria", "minutos": 30}]},
                    {"data": "2026-12-16", "folga": True},
                ],
            }
        )

    monkeypatch.setattr(grupoPlano.plano, "gerarPlano", gerarFalso)
    return chamadas


def test_plano_usa_o_perfil_salvo_com_o_que_foi_dito_por_cima(planoGerado):
    saida = asyncio.run(grupoPlano.criarPlano("ana", 25, "2026-12-19", "", "mais questões", ["b/aula.pdf"], False))

    chamada = planoGerado[0]
    assert chamada["perfil"].horasSemana == 25
    assert chamada["perfil"].dataProva == date(2026, 12, 19)
    assert chamada["perfil"].dificuldades == "crase"
    assert chamada["perfil"].observacoes == "mais questões"
    assert chamada["arquivos"] == ["aula.pdf"] and chamada["usarEdital"] is False
    assert perfil.carregarPerfil("ana").horasSemana == 25
    cartao = base.cartaoDoResultado(saida)
    assert cartao == {
        "tipo": "plano",
        "id": ID,
        "titulo": base.TITULO_PLANO,
        "total": 1,
        "prioridades": ["Assunto 1", "Assunto 2", "Assunto 3"],
    }


def test_plano_com_valor_invalido_nao_gera_nem_troca_o_perfil(planoGerado):
    assert asyncio.run(grupoPlano.criarPlano("ana", 99)) == grupoPlano.VALORES_INVALIDOS
    assert asyncio.run(grupoPlano.criarPlano("ana", 0, "amanhã")) == grupoPlano.VALORES_INVALIDOS
    assert planoGerado == []
    assert perfil.carregarPerfil("ana").horasSemana == 10


def test_falha_do_plano_nao_troca_o_perfil(planoGerado, monkeypatch):
    async def falhar(*_args, **_kwargs):
        raise ErroGeracao("Escolha ao menos um material ou cadastre o edital.")

    monkeypatch.setattr(grupoPlano.plano, "gerarPlano", falhar)
    assert asyncio.run(grupoPlano.criarPlano("ana", 30)).startswith("Escolha ao menos")
    assert perfil.carregarPerfil("ana").horasSemana == 10


def test_escopo_injeta_a_base_nas_ferramentas_novas():
    escopo = Escopo(arquivos=("a.pdf",), usarEdital=False)
    assert escopo.argumentosFixos("criarResumo") == {"arquivos": ["a.pdf"]}
    assert escopo.argumentosFixos("criarPlano") == {"arquivos": ["a.pdf"], "usarEdital": False}


def test_plano_pede_aprovacao_e_resumo_nao():
    assert "criarPlano" in cliente.FERRAMENTAS_COM_APROVACAO
    assert "criarResumo" not in cliente.FERRAMENTAS_COM_APROVACAO
    assert "plano" in base.textoAprovacao({"ferramenta": "criarPlano", "argumentos": {}}).lower()


def test_texto_final_sai_dos_cartoes():
    resumo = {"tipo": "resumo", "id": ID, "titulo": "Atenção", "total": 3}
    plano = {"tipo": "plano", "id": ID, "titulo": base.TITULO_PLANO, "total": 5, "prioridades": ["A", "B"]}
    resposta = base.concluirAprovacao(base.Resposta(texto="texto do modelo", cartoes=[resumo, plano]))
    assert "resumo **Atenção** com 3 seções" in resposta.texto
    assert "5 dias de estudo" in resposta.texto and "Prioridades: A, B." in resposta.texto


def test_cartoes_das_tres_ferramentas_e_uma_criacao_de_cada_por_turno():
    mensagens = [
        ToolMessage(
            content=json.dumps({"resumo": resumoFalso().model_dump(mode="json")}), name="criarResumo", tool_call_id="1"
        ),
        ToolMessage(content="Não achei nada.", name="criarPlano", tool_call_id="2"),
    ]
    assert [c["tipo"] for c in base.extrairCartoes(mensagens)] == ["resumo"]

    duas = AIMessage(
        content="",
        tool_calls=[
            {"name": "criarPlano", "args": {}, "id": "a"},
            {"name": "criarPlano", "args": {}, "id": "b"},
            {"name": "criarResumo", "args": {}, "id": "c"},
        ],
    )
    assert [c["id"] for c in base.limitarCriacoes(duas, []).tool_calls] == ["a", "c"]


def test_criacao_que_falhou_vira_o_texto_final_e_nao_o_que_o_modelo_disse():
    erro = "O modelo não conseguiu montar um resumo com fonte no seu material. Tente outro assunto."
    mensagens = [
        ToolMessage(content=erro, name="criarResumo", tool_call_id="1"),
        ToolMessage(content="ação recusada pelo usuário", name="criarPlano", tool_call_id="2"),
        ToolMessage(content="trecho do material", name="buscarNoMaterial", tool_call_id="3"),
    ]
    assert base.extrairFalhasCriacao(mensagens) == [erro]

    resposta = base.concluirAprovacao(
        base.Resposta(texto="Prontinho! O resumo foi criado na tela Resumos.", falhas=[erro])
    )
    assert resposta.texto == erro


def test_cartao_e_falha_no_mesmo_turno_aparecem_juntos():
    resumo = {"tipo": "resumo", "id": ID, "titulo": "Atenção", "total": 3}
    falha = "Não achei tópicos para o plano: envie seus PDFs em Materiais ou cadastre o edital."
    resposta = base.concluirAprovacao(base.Resposta(texto="tudo pronto", cartoes=[resumo], falhas=[falha]))
    assert resposta.texto == f"Pronto! Fiz o resumo **Atenção** com 3 seções. {falha}"


def test_recusa_do_estudante_deixa_o_texto_do_modelo():
    mensagens = [ToolMessage(content="ação recusada pelo usuário", name="criarPlano", tool_call_id="1")]
    assert base.extrairFalhasCriacao(mensagens) == []
    resposta = base.concluirAprovacao(base.Resposta(texto="Tudo bem, mantive o plano atual."))
    assert resposta.texto == "Tudo bem, mantive o plano atual."
