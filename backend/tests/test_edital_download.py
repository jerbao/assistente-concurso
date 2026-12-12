"""Download do edital por link: só https, nunca endereços internos, com limites. Nenhum teste usa a internet."""

import asyncio
import socket

import httpx
import pytest

from assistente.conhecimento.edital import download

PDF = b"%PDF-1.7\n" + b"x" * 100


def resolvedorFalso(tabela: dict[str, list[str]] | None = None):
    """Resolve pelos nomes da tabela; IP literal volta como ele mesmo, como o DNS real."""
    tabela = tabela or {}

    async def resolver(host: str, porta: int) -> list[str]:
        if host in tabela:
            return tabela[host]
        if host.replace(".", "").isdigit() or ":" in host:
            return [host]
        raise socket.gaierror("sem DNS")

    return resolver


PUBLICO = resolvedorFalso({"exemplo.gov.br": ["200.1.2.3"], "outro.gov.br": ["200.9.9.9"]})


def transporte(resposta):
    """MockTransport que guarda o que foi pedido em `.pedidos`."""

    pedidos: list[httpx.Request] = []

    async def tratar(pedido: httpx.Request) -> httpx.Response:
        pedidos.append(pedido)
        return await resposta(pedido) if asyncio.iscoroutinefunction(resposta) else resposta(pedido)

    mock = httpx.MockTransport(tratar)
    mock.pedidos = pedidos
    return mock


def devolvePdf(conteudo: bytes = PDF, **cabecalhos):
    return lambda pedido: httpx.Response(200, content=conteudo, headers=cabecalhos)


async def baixar(url: str, resposta=None, resolvedor=PUBLICO):
    mock = transporte(resposta or devolvePdf())
    return await download.baixarPdf(url, resolvedor=resolvedor, transporte=mock), mock


# -- caminho feliz e conexão no IP validado --


async def test_link_valido_baixa_o_pdf_conectando_no_ip_validado():
    conteudo, mock = await baixar("https://exemplo.gov.br/edital.pdf?v=1")

    assert conteudo == PDF
    pedido = mock.pedidos[0]
    assert pedido.url.host == "200.1.2.3"  # conecta no IP que foi checado, não resolve de novo
    assert pedido.url.path == "/edital.pdf" and pedido.url.query == b"v=1"
    assert pedido.headers["host"] == "exemplo.gov.br"
    assert pedido.extensions["sni_hostname"] == "exemplo.gov.br"
    assert pedido.headers["accept-encoding"] == "identity"


async def test_redirecionamento_relativo_e_seguido_e_revalidado():
    def resposta(pedido):
        if pedido.url.path == "/ir":
            return httpx.Response(302, headers={"location": "/edital.pdf"})
        return httpx.Response(200, content=PDF)

    conteudo, mock = await baixar("https://exemplo.gov.br/ir", resposta)

    assert conteudo == PDF
    assert [p.url.path for p in mock.pedidos] == ["/ir", "/edital.pdf"]


async def test_redirecionamento_para_outro_dominio_publico_funciona():
    def resposta(pedido):
        if pedido.headers["host"] == "exemplo.gov.br":
            return httpx.Response(301, headers={"location": "https://outro.gov.br/a.pdf"})
        return httpx.Response(200, content=PDF)

    conteudo, mock = await baixar("https://exemplo.gov.br/x", resposta)

    assert conteudo == PDF
    assert mock.pedidos[1].url.host == "200.9.9.9"


# -- esquema, credenciais, porta, tamanho da URL --


@pytest.mark.parametrize(
    "url",
    [
        "http://exemplo.gov.br/edital.pdf",
        "file:///etc/passwd",
        "ftp://exemplo.gov.br/edital.pdf",
        "https://user:senha@exemplo.gov.br/edital.pdf",
        "https://exemplo.gov.br:8443/edital.pdf",
        "https://exemplo.gov.br:80/edital.pdf",
        "isto nao e um link",
        "https://",
    ],
)
async def test_urls_fora_da_regra_sao_recusadas_sem_nenhum_pedido(url):
    mock = transporte(devolvePdf())
    with pytest.raises(download.ErroDownload) as erro:
        await download.baixarPdf(url, resolvedor=PUBLICO, transporte=mock)
    assert erro.value.status == 422
    assert mock.pedidos == []


async def test_url_longa_demais_e_recusada():
    with pytest.raises(download.ErroDownload, match="longo"):
        await download.baixarPdf("https://exemplo.gov.br/" + "a" * 3000, resolvedor=PUBLICO)


# -- SSRF: endereços locais, privados e reservados --


@pytest.mark.parametrize(
    "url",
    [
        "https://localhost/edital.pdf",
        "https://127.0.0.1/edital.pdf",
        "https://10.0.0.5/edital.pdf",
        "https://192.168.1.10/edital.pdf",
        "https://172.16.0.1/edital.pdf",
        "https://169.254.169.254/latest/meta-data/",  # metadados da AWS
        "https://100.64.0.1/edital.pdf",  # CGNAT
        "https://0.0.0.0/edital.pdf",
        "https://[::1]/edital.pdf",
        "https://[fe80::1]/edital.pdf",
        "https://[fc00::1]/edital.pdf",
        "https://[::ffff:127.0.0.1]/edital.pdf",
        "https://[::ffff:10.0.0.1]/edital.pdf",
    ],
)
async def test_enderecos_locais_e_privados_sao_recusados_sem_nenhum_pedido(url):
    resolvedor = resolvedorFalso({"localhost": ["127.0.0.1", "::1"]})
    mock = transporte(devolvePdf())
    with pytest.raises(download.ErroDownload, match="não é permitido"):
        await download.baixarPdf(url, resolvedor=resolvedor, transporte=mock)
    assert mock.pedidos == []


async def test_nome_que_resolve_para_ip_privado_e_recusado():
    resolvedor = resolvedorFalso({"interno.exemplo.gov.br": ["10.1.2.3"]})
    with pytest.raises(download.ErroDownload, match="não é permitido"):
        await baixar("https://interno.exemplo.gov.br/a.pdf", resolvedor=resolvedor)


async def test_basta_um_ip_interno_entre_os_resolvidos_para_recusar():
    resolvedor = resolvedorFalso({"misto.gov.br": ["200.1.2.3", "127.0.0.1"]})
    with pytest.raises(download.ErroDownload, match="não é permitido"):
        await baixar("https://misto.gov.br/a.pdf", resolvedor=resolvedor)


async def test_redirecionamento_para_ip_privado_e_recusado():
    def resposta(pedido):
        return httpx.Response(302, headers={"location": "https://192.168.0.1/segredo"})

    with pytest.raises(download.ErroDownload, match="não é permitido"):
        await baixar("https://exemplo.gov.br/x", resposta)


async def test_redirecionamento_para_http_e_recusado():
    def resposta(pedido):
        return httpx.Response(302, headers={"location": "http://exemplo.gov.br/a.pdf"})

    with pytest.raises(download.ErroDownload, match="https"):
        await baixar("https://exemplo.gov.br/x", resposta)


async def test_mais_de_tres_redirecionamentos_e_recusado():
    def resposta(pedido):
        return httpx.Response(302, headers={"location": "/de-novo"})

    mock = transporte(resposta)
    with pytest.raises(download.ErroDownload, match="vezes demais") as erro:
        await download.baixarPdf("https://exemplo.gov.br/x", resolvedor=PUBLICO, transporte=mock)
    assert erro.value.status == 502
    assert len(mock.pedidos) == 1 + download.LIMITE_REDIRECIONAMENTOS  # para de seguir, não só reclama no fim


async def test_tres_redirecionamentos_ainda_passam():
    def resposta(pedido):
        passos = {"/a": "/b", "/b": "/c", "/c": "/d"}
        if pedido.url.path in passos:
            return httpx.Response(302, headers={"location": passos[pedido.url.path]})
        return httpx.Response(200, content=PDF)

    conteudo, _ = await baixar("https://exemplo.gov.br/a", resposta)
    assert conteudo == PDF


async def test_redirecionamento_sem_destino_e_recusado():
    with pytest.raises(download.ErroDownload, match="sem informar"):
        await baixar("https://exemplo.gov.br/x", lambda pedido: httpx.Response(302))


async def test_nome_que_nao_resolve_da_erro_claro():
    with pytest.raises(download.ErroDownload, match="endereço do link"):
        await baixar("https://nao-existe.gov.br/a.pdf")


def test_regra_de_enderecos_permitidos():
    assert download.enderecoPermitido("8.8.8.8")
    assert download.enderecoPermitido("200.1.2.3")
    assert download.enderecoPermitido("2606:4700:4700::1111")
    for proibido in (
        "127.0.0.1",
        "10.0.0.1",
        "169.254.169.254",
        "224.0.0.1",
        "0.0.0.0",
        "::1",
        "::",
        "ff02::1",
        "nao-ip",
    ):
        assert not download.enderecoPermitido(proibido), proibido


# -- tamanho, tipo, status e tempo --


async def test_arquivo_grande_com_content_length_e_recusado_com_413():
    resposta = devolvePdf(**{"content-length": str(download.LIMITE_BYTES + 1)})
    with pytest.raises(download.ErroDownload) as erro:
        await baixar("https://exemplo.gov.br/a.pdf", resposta)
    assert erro.value.status == 413


def emPedacos(total: int, tamanho: int = 100):
    """Corpo em pedaços, sem Content-Length (como um servidor que usa chunked)."""
    lidos = {"bytes": 0}

    async def corpo():
        enviados = 0
        while enviados < total:
            pedaco = (b"%PDF" if enviados == 0 else b"") + b"x" * tamanho
            enviados += len(pedaco)
            lidos["bytes"] = enviados
            yield pedaco

    return corpo, lidos


async def test_arquivo_grande_sem_content_length_para_de_ler_no_limite(monkeypatch):
    monkeypatch.setattr(download, "LIMITE_BYTES", 1000)
    corpo, lidos = emPedacos(total=1_000_000)
    resposta = lambda p: httpx.Response(200, content=corpo())  # noqa: E731
    with pytest.raises(download.ErroDownload) as erro:
        await baixar("https://exemplo.gov.br/a.pdf", resposta)
    assert erro.value.status == 413
    assert lidos["bytes"] < 5000  # não baixou o arquivo todo antes de desistir


async def test_content_length_que_mente_para_menos_nao_passa_do_limite(monkeypatch):
    monkeypatch.setattr(download, "LIMITE_BYTES", 1000)
    corpo, _ = emPedacos(total=50_000)
    resposta = lambda p: httpx.Response(200, headers={"content-length": "10"}, content=corpo())  # noqa: E731
    with pytest.raises(download.ErroDownload) as erro:
        await baixar("https://exemplo.gov.br/a.pdf", resposta)
    assert erro.value.status == 413


async def test_arquivo_no_limite_exato_passa(monkeypatch):
    monkeypatch.setattr(download, "LIMITE_BYTES", 1000)
    exato = b"%PDF" + b"x" * 996
    conteudo, _ = await baixar("https://exemplo.gov.br/a.pdf", devolvePdf(exato))
    assert len(conteudo) == 1000


@pytest.mark.parametrize("conteudo", [b"<html>pagina</html>", b"", b"PK\x03\x04 zip", b" %PDF-1.7"])
async def test_arquivo_que_nao_e_pdf_e_recusado(conteudo):
    with pytest.raises(download.ErroDownload, match="não aponta para um PDF"):
        await baixar("https://exemplo.gov.br/a.pdf", devolvePdf(conteudo))


async def test_resposta_de_erro_do_servidor_vira_502():
    with pytest.raises(download.ErroDownload, match="404") as erro:
        await baixar("https://exemplo.gov.br/a.pdf", lambda p: httpx.Response(404))
    assert erro.value.status == 502


async def test_falha_de_conexao_vira_502():
    def resposta(pedido):
        raise httpx.ConnectError("recusou")

    with pytest.raises(download.ErroDownload, match="Não foi possível baixar") as erro:
        await baixar("https://exemplo.gov.br/a.pdf", resposta)
    assert erro.value.status == 502


async def test_tempo_total_esgotado_vira_502(monkeypatch):
    monkeypatch.setattr(download, "TEMPO_TOTAL_SEGUNDOS", 0.05)

    async def lenta(pedido):
        await asyncio.sleep(1)
        return httpx.Response(200, content=PDF)

    with pytest.raises(download.ErroDownload, match="demorou demais") as erro:
        await baixar("https://exemplo.gov.br/a.pdf", lenta)
    assert erro.value.status == 502


async def test_mensagens_de_erro_nao_revelam_o_ip_resolvido():
    resolvedor = resolvedorFalso({"interno.gov.br": ["10.1.2.3"]})
    with pytest.raises(download.ErroDownload) as erro:
        await baixar("https://interno.gov.br/a.pdf", resolvedor=resolvedor)
    assert "10.1.2.3" not in str(erro.value)
