"""O juiz recebe o que as ferramentas realmente devolveram em cada caso."""

from langchain_core.runnables import RunnableConfig, RunnableLambda
from langchain_core.tools import StructuredTool

from assistente.avaliacao import juiz, registro


def criarFerramenta(nome: str, saida: str) -> StructuredTool:
    async def executar(consulta: str = "") -> str:
        return saida

    return StructuredTool.from_function(coroutine=executar, name=nome, description=nome)


async def test_registra_ferramenta_chamada_dentro_do_contexto():
    ferramenta = criarFerramenta("consultarDesempenho", "Atos Administrativos: 1/4 (25%)")

    with registro.registrarFerramentas() as registroCaso:
        await ferramenta.ainvoke({"consulta": "x"})

    assert registroCaso.chamadas == [("consultarDesempenho", "Atos Administrativos: 1/4 (25%)")]


async def test_registra_ferramenta_aninhada_em_subgrafo():
    ferramenta = criarFerramenta("revisoesDoDia", "Princípios Fundamentais em 11/12")

    async def especialista(_entrada, config: RunnableConfig):
        return await ferramenta.ainvoke({"consulta": "hoje"}, config=config)

    with registro.registrarFerramentas() as registroCaso:
        await RunnableLambda(especialista).ainvoke("pedido")

    assert registroCaso.chamadas == [("revisoesDoDia", "Princípios Fundamentais em 11/12")]


async def test_fora_do_contexto_nada_e_registrado():
    ferramenta = criarFerramenta("listarTopicos", "edital")
    with registro.registrarFerramentas() as registroCaso:
        pass
    await ferramenta.ainvoke({"consulta": "x"})
    assert registroCaso.chamadas == []


def test_formatar_registro_corta_saidas_longas():
    texto = registro.formatarRegistro([("buscarNoMaterial", "a" * 5000)])
    assert texto.startswith("- buscarNoMaterial: ")
    assert len(texto) <= registro.TAMANHO_MAXIMO_SAIDA + len("- buscarNoMaterial: ")
    assert registro.formatarRegistro([]) == "nenhuma ferramenta foi chamada"


def test_prompt_do_juiz_inclui_registro_de_ferramentas():
    caso = {"mensagens": ["Mostre meu desempenho"], "esperado": "dados", "criterio": "sem inventar"}
    prompt = juiz.montarPrompt(caso, "Atos: 25%", "- consultarDesempenho: Atos: 1/4 (25%)")
    assert "- consultarDesempenho: Atos: 1/4 (25%)" in prompt
    assert "NÃO são inventados" in prompt


async def test_ferramenta_envolvida_registrada_uma_vez():
    interna = criarFerramenta("consultarDesempenho", "Atos: 1/4")

    async def comUsuario(consulta: str = "") -> str:
        return await interna.ainvoke({"consulta": consulta})

    externa = StructuredTool.from_function(coroutine=comUsuario, name="consultarDesempenho", description="d")

    with registro.registrarFerramentas() as registroCaso:
        await externa.ainvoke({"consulta": "x"})

    assert registroCaso.chamadas == [("consultarDesempenho", "Atos: 1/4")]


def test_registro_cabe_uma_busca_inteira_com_quatro_trechos():
    saidaBusca = "x" * 3500
    texto = registro.formatarRegistro([("buscarNoMaterial", saidaBusca)])
    assert saidaBusca in texto
