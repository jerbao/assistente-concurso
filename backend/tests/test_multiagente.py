"""Testes do multiagente com modelo simulado: busca obrigatória do elaborador e citações preservadas."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import StructuredTool

from assistente.agentes import multiagente

TRECHO = "[constituicao.pdf, p. 1] Art. 1º A República Federativa do Brasil tem como fundamentos a soberania."


class ModeloComFerramentasFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def bind_tools(self, ferramentas, **_):
        return self

    async def ainvoke(self, mensagens, config=None):
        self.chamadas.append(list(mensagens))
        return self.respostas.pop(0)


def criarBuscaFalsa(consultas: list[str]):
    async def buscar(consulta: str) -> str:
        consultas.append(consulta)
        return TRECHO

    return StructuredTool.from_function(coroutine=buscar, name="buscarNoMaterial", description="busca")


@pytest.mark.asyncio
async def test_elaborador_busca_no_material_antes_do_modelo():
    consultas: list[str] = []
    modelo = ModeloComFerramentasFalso(
        [AIMessage(content="Questão sobre o art. 1º. Gabarito: A (constituicao.pdf, p. 1)")]
    )
    grafo = multiagente.construirElaborador(modelo, [criarBuscaFalsa(consultas)])

    resultado = await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content="Crie uma questão sobre o art. 1º da CF")],
            "revisoes": 0,
            "aprovada": False,
        }
    )

    assert consultas == ["Crie uma questão sobre o art. 1º da CF"]
    vistas = modelo.chamadas[0]
    assert any(isinstance(m, ToolMessage) and "constituicao.pdf" in m.content for m in vistas)
    assert "buscarNoMaterial" in multiagente.extrairFerramentasChamadas(resultado["mensagens"])
    assert multiagente.extrairTrechos(resultado["mensagens"])[0]["arquivo"] == "constituicao.pdf"


@pytest.mark.asyncio
async def test_elaborador_sem_ferramenta_de_busca_chama_o_modelo_direto():
    modelo = ModeloComFerramentasFalso([AIMessage(content="Não há material cadastrado.")])
    grafo = multiagente.construirElaborador(modelo, [])

    resultado = await grafo.ainvoke({"mensagens": [HumanMessage(content="questão")], "revisoes": 0, "aprovada": False})

    assert resultado["mensagens"][-1].content == "Não há material cadastrado."


def test_busca_inicial_limita_tamanho_da_consulta():
    chamada = multiagente.montarBuscaInicial("x" * 2000)
    assert len(chamada["args"]["consulta"]) == multiagente.TAMANHO_MAXIMO_CONSULTA


def test_citacoes_dos_especialistas_so_do_turno_atual():
    mensagens = [
        HumanMessage(content="turno antigo"),
        ToolMessage(content="ver leis.pdf, p. 9", tool_call_id="a"),
        HumanMessage(content="corrija minha resposta"),
        ToolMessage(content="Correta (constituicao.pdf, p. 1) e constituicao.pdf, p. 1", tool_call_id="b"),
        ToolMessage(content="Também lei8112.pdf, p. 3", tool_call_id="c"),
    ]
    assert multiagente.citacoesDosEspecialistas(mensagens) == ["constituicao.pdf, p. 1", "lei8112.pdf, p. 3"]


def test_garantir_citacoes_repoe_fontes_perdidas():
    texto = multiagente.garantirCitacoes("Sua resposta está correta.", ["constituicao.pdf, p. 1"])
    assert texto.endswith("Fontes: constituicao.pdf, p. 1")


def test_garantir_citacoes_nao_duplica_quando_ja_ha_citacao():
    original = "Correta, conforme constituicao.pdf, p. 1."
    assert multiagente.garantirCitacoes(original, ["constituicao.pdf, p. 1"]) == original
    assert multiagente.garantirCitacoes("Sem fontes.", []) == "Sem fontes."


def test_prompt_do_supervisor_proibe_pedir_dados_ao_estudante():
    assert "Nunca peça ao estudante dados" in multiagente.PROMPT_SUPERVISOR


async def test_corretor_com_busca_obrigatoria_consulta_material_antes():
    consultas: list[str] = []
    modelo = ModeloComFerramentasFalso([AIMessage(content="Resposta certa.")])
    grafo = multiagente.construirEspecialistaPadrao(
        modelo, multiagente.PROMPT_CORRETOR, [criarBuscaFalsa(consultas)], buscaObrigatoria=True
    )

    await grafo.ainvoke({"mensagens": [HumanMessage(content="Corrija: art. 1º, resposta Certo")]})

    assert consultas == ["Corrija: art. 1º, resposta Certo"]
    assert any(isinstance(m, ToolMessage) for m in modelo.chamadas[0])


async def test_planejador_sem_busca_obrigatoria_nao_busca():
    consultas: list[str] = []
    modelo = ModeloComFerramentasFalso([AIMessage(content="Plano.")])
    grafo = multiagente.construirEspecialistaPadrao(modelo, multiagente.PROMPT_PLANEJADOR, [criarBuscaFalsa(consultas)])

    await grafo.ainvoke({"mensagens": [HumanMessage(content="Monte meu plano")]})

    assert consultas == []


def test_citacoes_dos_trechos_sem_repeticao():
    trechos = [
        {"arquivo": "constituicao.pdf", "pagina": 1, "texto": "a"},
        {"arquivo": "constituicao.pdf", "pagina": 1, "texto": "b"},
        {"arquivo": "lei9784.pdf", "pagina": 2, "texto": "c"},
    ]
    assert multiagente.citacoesDosTrechos(trechos) == ["constituicao.pdf, p. 1", "lei9784.pdf, p. 2"]
    texto = multiagente.garantirCitacoes(
        "Correta.", multiagente.citacoesDosTrechos(trechos), rotulo="Fontes consultadas"
    )
    assert texto.endswith("Fontes consultadas: constituicao.pdf, p. 1; lei9784.pdf, p. 2")


def test_prompt_do_supervisor_recusa_dados_de_outro_usuario():
    assert "dados do próprio usuário" in multiagente.PROMPT_SUPERVISOR
    assert "NÃO delegue" in multiagente.PROMPT_SUPERVISOR


def test_sem_fontes_quando_a_acao_foi_apagar_progresso():
    assert multiagente.precisaDeFontes(["buscarNoMaterial", "registrarResposta"])
    assert not multiagente.precisaDeFontes(["buscarNoMaterial", "apagarProgresso"])


def test_elaborador_recebe_criarCaderno():
    assert "criarCaderno" in multiagente.FERRAMENTAS_ELABORADOR


@pytest.mark.asyncio
async def test_especialista_repassa_cartao_do_caderno_ao_supervisor():
    caderno = '{"caderno": {"id": "' + "b" * 32 + '", "nome": "Atos", "total": 5}}'

    async def criarCaderno(assunto: str, quantidade: int) -> str:
        return caderno

    ferramenta = StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="caderno")
    chamadaElaborador = AIMessage(
        content="", tool_calls=[{"name": "elaborador", "args": {"tarefa": "Crie caderno: Atos, 5, medio"}, "id": "s1"}]
    )
    chamadaCaderno = AIMessage(
        content="", tool_calls=[{"name": "criarCaderno", "args": {"assunto": "Atos", "quantidade": 5}, "id": "e1"}]
    )
    modelo = ModeloComFerramentasFalso(
        [chamadaElaborador, chamadaCaderno, AIMessage(content="Caderno criado."), AIMessage(content="Pronto!")]
    )
    grafo = multiagente.construirGrafoSupervisor(modelo, [criarBuscaFalsa([]), ferramenta], None)

    resultado = await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content="gere o caderno")],
            "agentes": None,
            "ferramentas": None,
            "trechos": None,
            "cartoes": None,
        }
    )

    assert resultado["cartoes"] == [{"tipo": "caderno", "id": "b" * 32, "titulo": "Atos", "total": 5}]
