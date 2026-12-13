"""Baixa o PDF de um edital a partir de um link, com proteção contra SSRF.

O link vem do usuário, então nada aqui confia nele: só `https` na porta 443, sem
credenciais, e o servidor nunca conecta em endereço local, privado ou reservado
(inclusive o de metadados da nuvem, 169.254.169.254). A conexão é feita **no IP já
validado**, com o `Host` e o SNI originais, para que um DNS que responda outro IP na
segunda consulta (DNS rebinding) não consiga contornar a checagem. Cada redirecionamento
passa pelas mesmas regras.
"""

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable

import httpx

LIMITE_BYTES = 10 * 1024 * 1024
LIMITE_REDIRECIONAMENTOS = 3
TEMPO_TOTAL_SEGUNDOS = 15.0
TAMANHO_MAXIMO_URL = 2048
PORTA_PERMITIDA = 443
REDIRECIONAMENTOS = {301, 302, 303, 307, 308}

Resolvedor = Callable[[str, int], Awaitable[list[str]]]


class ErroDownload(Exception):
    """Falha ao baixar o edital; `status` é o código HTTP que a API deve devolver."""

    def __init__(self, mensagem: str, status: int = 422):
        super().__init__(mensagem)
        self.status = status


async def resolverDns(host: str, porta: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    return sorted({info[4][0].split("%")[0] for info in infos})


def enderecoPermitido(texto: str) -> bool:
    try:
        ip = ipaddress.ip_address(texto)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def validarUrl(url: httpx.URL) -> None:
    if url.scheme != "https":
        raise ErroDownload("Use um link https:// para o edital.")
    if url.userinfo:
        raise ErroDownload("O link não pode conter usuário ou senha.")
    if not url.host:
        raise ErroDownload("Link inválido.")
    if url.port not in (None, PORTA_PERMITIDA):
        raise ErroDownload("Só são aceitos links na porta padrão do https.")


async def enderecoDoDestino(url: httpx.URL, resolvedor: Resolvedor) -> str:
    try:
        enderecos = await resolvedor(url.host, PORTA_PERMITIDA)
    except OSError as erro:
        raise ErroDownload("Não foi possível encontrar o endereço do link.") from erro
    if not enderecos or not all(enderecoPermitido(e) for e in enderecos):
        raise ErroDownload("Esse endereço não é permitido.")
    return enderecos[0]


async def lerCorpo(resposta: httpx.Response) -> bytes:
    tamanhoDeclarado = resposta.headers.get("content-length", "")
    if tamanhoDeclarado.isdigit() and int(tamanhoDeclarado) > LIMITE_BYTES:
        raise ErroDownload("Arquivo excede o limite de 10 MB.", 413)
    pedacos: list[bytes] = []
    total = 0
    async for pedaco in resposta.aiter_bytes():
        total += len(pedaco)
        if total > LIMITE_BYTES:
            raise ErroDownload("Arquivo excede o limite de 10 MB.", 413)
        pedacos.append(pedaco)
    return b"".join(pedacos)


async def seguirLink(
    cliente: httpx.AsyncClient,
    urlInicial: httpx.URL,
    resolvedor: Resolvedor,
    aceitar: str = "application/pdf",
) -> bytes:
    url = urlInicial
    for _ in range(LIMITE_REDIRECIONAMENTOS + 1):
        validarUrl(url)
        ip = await enderecoDoDestino(url, resolvedor)
        async with cliente.stream(
            "GET",
            url.copy_with(host=ip),
            headers={"Host": url.host, "Accept": aceitar, "Accept-Encoding": "identity"},
            extensions={"sni_hostname": url.host},
        ) as resposta:
            if resposta.status_code in REDIRECIONAMENTOS:
                destino = resposta.headers.get("location")
                if not destino:
                    raise ErroDownload("O link redirecionou sem informar o destino.", 502)
                url = url.join(destino)
                continue
            if resposta.status_code != 200:
                raise ErroDownload(f"O link não devolveu o arquivo (resposta HTTP {resposta.status_code}).", 502)
            return await lerCorpo(resposta)
    raise ErroDownload("O link redireciona vezes demais.", 502)


async def baixar(
    url: str,
    *,
    aceitar: str,
    resolvedor: Resolvedor = resolverDns,
    transporte: httpx.AsyncBaseTransport | None = None,
) -> bytes:
    if len(url) > TAMANHO_MAXIMO_URL:
        raise ErroDownload("Link longo demais.")
    try:
        urlInicial = httpx.URL(url.strip())
    except httpx.InvalidURL as erro:
        raise ErroDownload("Link inválido.") from erro
    try:
        async with asyncio.timeout(TEMPO_TOTAL_SEGUNDOS):
            async with httpx.AsyncClient(
                transport=transporte,
                follow_redirects=False,
                trust_env=False,
                timeout=TEMPO_TOTAL_SEGUNDOS,
            ) as cliente:
                return await seguirLink(cliente, urlInicial, resolvedor, aceitar)
    except TimeoutError as erro:
        raise ErroDownload("O link demorou demais para responder.", 502) from erro
    except httpx.HTTPError as erro:
        raise ErroDownload("Não foi possível baixar o arquivo do link.", 502) from erro


async def baixarPdf(
    url: str,
    *,
    resolvedor: Resolvedor = resolverDns,
    transporte: httpx.AsyncBaseTransport | None = None,
) -> bytes:
    conteudo = await baixar(url, aceitar="application/pdf", resolvedor=resolvedor, transporte=transporte)
    if not conteudo.startswith(b"%PDF"):
        raise ErroDownload("O link não aponta para um PDF.")
    return conteudo


async def baixarPagina(
    url: str,
    *,
    resolvedor: Resolvedor = resolverDns,
    transporte: httpx.AsyncBaseTransport | None = None,
) -> bytes:
    """Página HTML ou PDF de um link escolhido pelo usuário, com as mesmas regras contra SSRF."""
    return await baixar(url, aceitar="text/html,application/pdf;q=0.9", resolvedor=resolvedor, transporte=transporte)
