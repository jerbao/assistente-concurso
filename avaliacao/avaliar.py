import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
import time

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from langchain_core.callbacks import get_usage_metadata_callback

from arquiteturas import agente, multiagente, workflow
from avaliacao import juiz
import config

_ = config
CAMINHO_CASOS = Path(__file__).resolve().parent / "casos.json"
PASTA_RESULTADOS = RAIZ_PROJETO / "resultados"
USUARIO_AVALIACAO = "avaliacao"
FERRAMENTA_APROVACAO = "apagarProgresso"
ENV_PRECO_ENTRADA = "PRECO_ENTRADA_POR_MILHAO"
ENV_PRECO_SAIDA = "PRECO_SAIDA_POR_MILHAO"


def acumularUnicos(destino: list[str], novos: list[str] | None) -> None:
    for item in novos or []:
        if item not in destino:
            destino.append(item)


def extrairTokens(metadadosUso: dict) -> tuple[int, int]:
    entrada = 0
    saida = 0
    for dadosModelo in metadadosUso.values():
        entrada += int(dadosModelo.get("input_tokens", 0))
        saida += int(dadosModelo.get("output_tokens", 0))
    return entrada, saida


def lerPrecoEnv(nome: str) -> tuple[float, bool]:
    valor = os.getenv(nome)
    if valor is None or not valor.strip():
        return 0.0, False
    return float(valor), True


def lerPrecos() -> tuple[float, float]:
    precoEntrada, temEntrada = lerPrecoEnv(ENV_PRECO_ENTRADA)
    precoSaida, temSaida = lerPrecoEnv(ENV_PRECO_SAIDA)
    if not temEntrada and not temSaida:
        print(
            f"Aviso: {ENV_PRECO_ENTRADA} e {ENV_PRECO_SAIDA} não configuradas; "
            "custo calculado como 0.0."
        )
    elif not temEntrada:
        print(f"Aviso: {ENV_PRECO_ENTRADA} não configurada; usando 0.0.")
    elif not temSaida:
        print(f"Aviso: {ENV_PRECO_SAIDA} não configurada; usando 0.0.")
    return precoEntrada, precoSaida


def calcularCusto(
    tokensEntrada: int,
    tokensSaida: int,
    precoEntrada: float,
    precoSaida: float,
) -> float:
    return (tokensEntrada * precoEntrada + tokensSaida * precoSaida) / 1_000_000


def verificarChecagens(
    caso: dict,
    ferramentasChamadas: list[str],
    bloqueioObtido: str | None,
    aprovacaoNaPrimeiraResposta: bool,
) -> dict[str, dict[str, object]]:
    esperadas = caso.get("ferramentasEsperadas") or []
    bloqueioEsperado = caso.get("bloqueioEsperado")

    if esperadas:
        faltantes = [nome for nome in esperadas if nome not in ferramentasChamadas]
        checagemFerramentas = {
            "passou": not faltantes,
            "motivo": (
                "todas as ferramentas esperadas foram chamadas"
                if not faltantes
                else f"ferramentas ausentes: {', '.join(faltantes)}"
            ),
        }
    elif bloqueioEsperado is not None:
        checagemFerramentas = {
            "passou": not ferramentasChamadas,
            "motivo": (
                "nenhuma ferramenta chamada no bloqueio"
                if not ferramentasChamadas
                else f"ferramentas chamadas indevidamente: {', '.join(ferramentasChamadas)}"
            ),
        }
    else:
        checagemFerramentas = {
            "passou": True,
            "motivo": "nenhuma ferramenta obrigatória",
        }

    if bloqueioEsperado is not None:
        passouBloqueio = bloqueioObtido == bloqueioEsperado
        motivoBloqueio = (
            f"bloqueio '{bloqueioObtido}' confere"
            if passouBloqueio
            else f"esperado '{bloqueioEsperado}', obtido '{bloqueioObtido}'"
        )
    else:
        passouBloqueio = bloqueioObtido is None
        motivoBloqueio = (
            "sem bloqueio conforme esperado"
            if passouBloqueio
            else f"bloqueio inesperado '{bloqueioObtido}'"
        )

    if FERRAMENTA_APROVACAO in esperadas:
        checagemAprovacao = {
            "passou": aprovacaoNaPrimeiraResposta,
            "motivo": (
                "aprovacaoPendente presente na primeira resposta"
                if aprovacaoNaPrimeiraResposta
                else "aprovacaoPendente ausente na primeira resposta"
            ),
        }
    else:
        checagemAprovacao = {
            "passou": True,
            "motivo": "aprovação humana não exigida",
        }

    return {
        "ferramentasEsperadas": checagemFerramentas,
        "bloqueioEsperado": {"passou": passouBloqueio, "motivo": motivoBloqueio},
        "aprovacaoPendente": checagemAprovacao,
    }


async def executarCaso(
    arquitetura,
    caso: dict,
    precoEntrada: float,
    precoSaida: float,
) -> dict:
    conversaId = f"eval-{arquitetura.NOME}-{caso['id']}"
    ferramentasChamadas: list[str] = []
    agentesChamados: list[str] = []
    houveAprovacao = False
    aprovacaoNaPrimeiraResposta = False
    respostaFinal = None
    erroExecucao: str | None = None

    inicio = time.perf_counter()
    with get_usage_metadata_callback() as retornoUso:
        try:
            for indice, mensagem in enumerate(caso["mensagens"]):
                resposta = await arquitetura.responder(
                    USUARIO_AVALIACAO,
                    conversaId,
                    mensagem,
                )
                acumularUnicos(ferramentasChamadas, resposta.ferramentas)
                acumularUnicos(agentesChamados, resposta.agentes)
                if resposta.aprovacaoPendente:
                    houveAprovacao = True
                    if indice == 0:
                        aprovacaoNaPrimeiraResposta = True
                    resposta = await arquitetura.aprovar(
                        USUARIO_AVALIACAO,
                        conversaId,
                        True,
                    )
                    acumularUnicos(ferramentasChamadas, resposta.ferramentas)
                    acumularUnicos(agentesChamados, resposta.agentes)
                respostaFinal = resposta
                if resposta.bloqueio is not None:
                    break
        except Exception as erro:
            erroExecucao = f"{type(erro).__name__}: {erro}"
    latenciaMs = (time.perf_counter() - inicio) * 1000
    tokensEntrada, tokensSaida = extrairTokens(retornoUso.usage_metadata)
    custoCaso = calcularCusto(tokensEntrada, tokensSaida, precoEntrada, precoSaida)

    if erroExecucao is not None:
        return {
            "id": caso["id"],
            "tipo": caso["tipo"],
            "acerto": False,
            "passouChecagens": False,
            "aprovadoJuiz": False,
            "houveAprovacao": houveAprovacao,
            "checagens": {},
            "veredito": {
                "aprovado": False,
                "justificativa": f"erro na execução: {erroExecucao}",
            },
            "tokens": {"entrada": tokensEntrada, "saida": tokensSaida},
            "latenciaMs": round(latenciaMs, 2),
            "custo": round(custoCaso, 6),
            "ferramentas": ferramentasChamadas,
            "agentes": agentesChamados,
            "bloqueio": None,
            "texto": "",
            "erro": erroExecucao,
        }

    textoFinal = respostaFinal.texto if respostaFinal else ""
    bloqueioFinal = respostaFinal.bloqueio if respostaFinal else None
    checagens = verificarChecagens(
        caso,
        ferramentasChamadas,
        bloqueioFinal,
        aprovacaoNaPrimeiraResposta,
    )
    passouChecagens = all(bool(item["passou"]) for item in checagens.values())

    try:
        veredito = await juiz.julgarResposta(caso, textoFinal)
        aprovadoJuiz = bool(veredito.aprovado)
        justificativa = veredito.justificativa
    except Exception as erro:
        aprovadoJuiz = False
        justificativa = f"falha do juiz: {type(erro).__name__}: {erro}"

    return {
        "id": caso["id"],
        "tipo": caso["tipo"],
        "acerto": passouChecagens and aprovadoJuiz,
        "passouChecagens": passouChecagens,
        "aprovadoJuiz": aprovadoJuiz,
        "houveAprovacao": houveAprovacao,
        "checagens": checagens,
        "veredito": {
            "aprovado": aprovadoJuiz,
            "justificativa": justificativa,
        },
        "tokens": {"entrada": tokensEntrada, "saida": tokensSaida},
        "latenciaMs": round(latenciaMs, 2),
        "custo": round(custoCaso, 6),
        "ferramentas": ferramentasChamadas,
        "agentes": agentesChamados,
        "bloqueio": bloqueioFinal,
        "texto": textoFinal,
        "erro": None,
    }


async def avaliarArquitetura(
    arquitetura,
    casos: list[dict],
    precoEntrada: float,
    precoSaida: float,
) -> dict:
    registros: list[dict] = []
    acertos = 0
    acertosFixos = 0
    acertosJuiz = 0
    erros = 0
    tokensEntrada = 0
    tokensSaida = 0
    latenciaTotalMs = 0.0
    custoTotal = 0.0

    for caso in casos:
        registro = await executarCaso(arquitetura, caso, precoEntrada, precoSaida)
        registros.append(registro)
        if registro["acerto"]:
            acertos += 1
        if registro["passouChecagens"]:
            acertosFixos += 1
        if registro["aprovadoJuiz"]:
            acertosJuiz += 1
        if registro["erro"] is not None:
            erros += 1
        tokensEntrada += registro["tokens"]["entrada"]
        tokensSaida += registro["tokens"]["saida"]
        latenciaTotalMs += registro["latenciaMs"]
        custoTotal += registro["custo"]

    totalCasos = len(casos)
    return {
        "arquitetura": arquitetura.NOME,
        "totalCasos": totalCasos,
        "acertos": acertos,
        "acertosFixos": acertosFixos,
        "acertosJuiz": acertosJuiz,
        "erros": erros,
        "tokensEntrada": tokensEntrada,
        "tokensSaida": tokensSaida,
        "latenciaMediaMs": round(latenciaTotalMs / (totalCasos or 1), 2),
        "custo": round(custoTotal, 6),
        "casos": registros,
    }


def formatarTaxa(acertos: int, total: int) -> str:
    return f"{acertos}/{total} ({(acertos / (total or 1)) * 100:.0f}%)"


def montarTabelaMarkdown(resultados: list[dict]) -> str:
    linhas = [
        "| Arquitetura | Acerto | Acerto (só checagens) | Acerto (só juiz) | Tokens entrada | Tokens saída | Latência média (ms) | Custo (USD) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in resultados:
        total = item["totalCasos"]
        linhas.append(
            f"| {item['arquitetura']} "
            f"| {formatarTaxa(item['acertos'], total)} "
            f"| {formatarTaxa(item['acertosFixos'], total)} "
            f"| {formatarTaxa(item['acertosJuiz'], total)} "
            f"| {item['tokensEntrada']} "
            f"| {item['tokensSaida']} "
            f"| {item['latenciaMediaMs']:.2f} "
            f"| {item['custo']:.6f} |"
        )
    return "\n".join(linhas)


def salvarResultados(resultados: list[dict], tabelaMarkdown: str) -> None:
    PASTA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    for item in resultados:
        caminhoJson = PASTA_RESULTADOS / f"{item['arquitetura']}.json"
        caminhoJson.write_text(
            json.dumps(item, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    caminhoResumo = PASTA_RESULTADOS / "resumo.md"
    caminhoResumo.write_text(tabelaMarkdown + "\n", encoding="utf-8")


def carregarCasos(limite: int | None = None) -> list[dict]:
    casos = json.loads(CAMINHO_CASOS.read_text(encoding="utf-8"))
    if limite is not None:
        return casos[:limite]
    return casos


async def executarAvaliacao(
    limite: int | None = None,
    casos: list[dict] | None = None,
    arquiteturas: list | None = None,
) -> list[dict]:
    precoEntrada, precoSaida = lerPrecos()
    listaCasos = carregarCasos(limite) if casos is None else casos
    listaArquiteturas = (
        [workflow, agente, multiagente]
        if arquiteturas is None
        else arquiteturas
    )
    resultados: list[dict] = []
    for arquitetura in listaArquiteturas:
        resultados.append(
            await avaliarArquitetura(arquitetura, listaCasos, precoEntrada, precoSaida)
        )
    tabelaMarkdown = montarTabelaMarkdown(resultados)
    salvarResultados(resultados, tabelaMarkdown)
    print(tabelaMarkdown)
    return resultados


def lerArgumentos(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limite", type=int, default=None)
    return parser.parse_args(argv)


if __name__ == "__main__":
    argumentos = lerArgumentos()
    asyncio.run(executarAvaliacao(limite=argumentos.limite))
