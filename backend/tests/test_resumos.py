"""Resumos estruturados: uma chamada ao modelo, fontes conferidas; títulos de página dos PDFs."""

import asyncio
from datetime import date

import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.api import rotas_estudo
from assistente.conhecimento import material
from assistente.estudo import geracao, resumos
from assistente.estudo.geracao import ErroGeracao
from assistente.estudo.questoes import Fonte
from tests.conftest import ModeloFalso

TRECHOS = [
    {"arquivo": "aula08.pdf", "pagina": 23, "texto": "BPTT multiplica Jacobianos."},
    {"arquivo": "aula08.pdf", "pagina": 30, "texto": "LSTM usa portões."},
]
SEGUNDA = date(2027, 3, 1)  # uma segunda-feira


@pytest.fixture
def buscaFalsa(monkeypatch):
    chamadas = []

    def buscar(usuarioId, consulta, k, arquivos):
        chamadas.append({"usuarioId": usuarioId, "consulta": consulta, "k": k, "arquivos": arquivos})
        return list(TRECHOS)

    monkeypatch.setattr(geracao.material, "buscarTrechos", buscar)
    return chamadas


def secao(titulo, *fontes):
    return resumos.SecaoBruta(
        titulo=titulo, conteudo=f"Texto de {titulo}", fontes=[Fonte(arquivo=a, pagina=p) for a, p in fontes]
    )


# ---------- resumos ----------


def test_resumo_usa_uma_chamada_e_so_fontes_da_busca(buscaFalsa):
    bruto = resumos.ResumoBruto(
        titulo="Gradientes em RNN",
        secoes=[
            secao("BPTT", ("aula08.pdf", 23), ("inventado.pdf", 1)),
            secao("Sem fonte válida", ("aula08.pdf", 99)),
            secao("LSTM", ("aula08.pdf", 30)),
        ],
    )
    modelo = ModeloFalso([bruto])

    resumo = asyncio.run(
        resumos.gerarResumo(
            "ana", resumos.ConfiguracaoResumo(assunto="gradiente", estilo="esquematico"), ["aula08.pdf"], modelo
        )
    )

    assert len(modelo.chamadas) == 1
    assert [s.titulo for s in resumo.secoes] == ["BPTT", "LSTM"]
    assert resumo.secoes[0].fontes == [Fonte(arquivo="aula08.pdf", pagina=23)]
    assert buscaFalsa[0]["arquivos"] == ["aula08.pdf"]
    _, mensagens = modelo.chamadas[0]
    assert "esquemático" in mensagens[1].content
    assert "<<<MATERIAL" in mensagens[1].content


def test_resumo_sem_secao_com_fonte_vira_erro(buscaFalsa):
    modelo = ModeloFalso([resumos.ResumoBruto(titulo="x", secoes=[secao("A", ("outro.pdf", 1))])])

    with pytest.raises(ErroGeracao):
        asyncio.run(resumos.gerarResumo("ana", resumos.ConfiguracaoResumo(assunto="x"), None, modelo))


def test_resumo_sem_material_nao_chama_o_modelo(monkeypatch):
    monkeypatch.setattr(geracao.material, "buscarTrechos", lambda *a: [])
    modelo = ModeloFalso([])

    with pytest.raises(ErroGeracao, match="Não achei nada"):
        asyncio.run(resumos.gerarResumo("ana", resumos.ConfiguracaoResumo(assunto="x"), None, modelo))
    assert modelo.chamadas == []


def test_citacoes_no_texto_viram_fontes_e_saem_do_conteudo(buscaFalsa):
    bruto = resumos.ResumoBruto(
        titulo="Resumo: Gradientes",
        secoes=[
            resumos.SecaoBruta(
                titulo="BPTT",
                conteudo="- explode [aula08.pdf, p. 23] \\n- some [aula08.pdf, p. 23, 30] [falso.pdf, p. 1]",
                fontes=[],
            )
        ],
    )

    resumo = asyncio.run(
        resumos.gerarResumo("ana", resumos.ConfiguracaoResumo(assunto="x"), None, ModeloFalso([bruto]))
    )

    assert resumo.titulo == "Gradientes"
    assert resumo.secoes[0].conteudo == "- explode\n- some"
    assert resumo.secoes[0].fontes == [Fonte(arquivo="aula08.pdf", pagina=23), Fonte(arquivo="aula08.pdf", pagina=30)]


# ---------- títulos de página ----------


def test_titulo_do_trecho_ignora_numeros_links_e_linhas_longas():
    assert material.tituloDoTrecho("\n  Multi-head attention \n36\n● texto") == "Multi-head attention"
    assert material.tituloDoTrecho("36\nTexto") == "Texto"
    assert material.tituloDoTrecho("https://exemplo.com/slides.pdf") is None
    assert material.tituloDoTrecho("x" * 120) is None
    assert material.tituloDoTrecho("I N T RO D U Ç Ã O\nAula 7") == "Aula 7"


def test_cabecalho_repetido_nao_vira_titulo():
    repetidas = frozenset({material.normalizarLinha("12Aula 07 · Detecção")})
    assert material.tituloDoTrecho("12Aula 07 · Detecção\nTarget e loss", repetidas) == "Target e loss"


def test_titulos_dos_arquivos_em_ordem_sem_repetir(monkeypatch):
    class Colecao:
        def get(self, where, include):
            return {
                "metadatas": [
                    {"arquivo": "a.pdf", "pagina": 2, "parte": 1},
                    {"arquivo": "a.pdf", "pagina": 3, "parte": 0},
                    {"arquivo": "a.pdf", "pagina": 1, "parte": 0},
                    {"arquivo": "a.pdf", "pagina": 2, "parte": 0},
                ],
                "documents": [
                    "meio do texto, sem título",
                    "LSTM\n...",
                    "Redes recorrentes\n...",
                    "redes recorrentes\n...",
                ],
            }

    monkeypatch.setattr(material, "obterColecao", lambda: Colecao())

    assert [t["titulo"] for t in material.titulosDosArquivos("ana", ["a.pdf"])] == ["Redes recorrentes", "LSTM"]


# ---------- rotas ----------


def test_rota_resumo_traduz_erro_para_422_e_limpa_nomes(monkeypatch):
    recebido = {}

    async def falha(usuarioId, configuracao, arquivos, modelo=None):
        recebido["arquivos"] = arquivos
        raise ErroGeracao("Não achei nada.")

    monkeypatch.setattr(rotas_estudo.resumos, "gerarResumo", falha)
    resposta = TestClient(api.app).post(
        "/resumos", headers={"X-Usuario": "ana"}, json={"assunto": "x", "estilo": "topicos", "materiais": ["../a.pdf"]}
    )

    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Não achei nada."
    assert recebido["arquivos"] == ["a.pdf"]


def test_assunto_so_de_espacos_e_422():
    resposta = TestClient(api.app).post("/resumos", headers={"X-Usuario": "ana"}, json={"assunto": "   "})

    assert resposta.status_code == 422


def test_barra_invertida_n_de_matematica_fica_intacta():
    secaoBruta = resumos.SecaoBruta(titulo="Gradiente", conteudo="Linha 1\nUse \\nabla f", fontes=[])
    secaoNormal = resumos.normalizarSecao(
        secaoBruta.model_copy(update={"fontes": [Fonte(arquivo="a.pdf", pagina=1)]}), {("a.pdf", 1)}
    )

    assert secaoNormal.conteudo == "Linha 1\nUse \\nabla f"
