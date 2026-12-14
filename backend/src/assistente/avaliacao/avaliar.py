import argparse
import asyncio
import json
import math
import statistics
import time
from dataclasses import dataclass
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback

from assistente.agentes import agente, multiagente, workflow
from assistente.avaliacao import estado, juiz, registro
from assistente.estudo.escopo import Escopo
from assistente.infra import config

_ = config
RAIZ_PROJETO = Path(__file__).resolve().parents[4]
CAMINHO_CASOS = Path(__file__).resolve().parent / "casos.json"
PASTA_RESULTADOS = RAIZ_PROJETO / "resultados"
USUARIO_AVALIACAO = "avaliacao"
FERRAMENTA_APROVACAO = "apagarProgresso"
ENV_PRECO_ENTRADA = "PRECO_ENTRADA_POR_MILHAO"
ENV_PRECO_SAIDA = "PRECO_SAIDA_POR_MILHAO"
ARQUITETURAS = {"workflow": workflow, "agente": agente, "multiagente": multiagente}


@dataclass
class Gasto:
    """Soma o custo da avaliação (arquiteturas e juiz) para parar antes de estourar o orçamento."""

    limite: float | None = None
    total: float = 0.0

    def somar(self, valor: float) -> None:
        self.total += valor

    def esgotado(self) -> bool:
        return self.limite is not None and self.total >= self.limite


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


def lerPrecos() -> tuple[float, float]:
    cfg = config.Settings()
    precoEntrada = cfg.PRECO_ENTRADA_POR_MILHAO
    precoSaida = cfg.PRECO_SAIDA_POR_MILHAO
    temEntrada = precoEntrada is not None
    temSaida = precoSaida is not None
    if not temEntrada and not temSaida:
        print(f"Aviso: {ENV_PRECO_ENTRADA} e {ENV_PRECO_SAIDA} não configuradas; custo calculado como 0.0.")
    elif not temEntrada:
        print(f"Aviso: {ENV_PRECO_ENTRADA} não configurada; usando 0.0.")
    elif not temSaida:
        print(f"Aviso: {ENV_PRECO_SAIDA} não configurada; usando 0.0.")
    return float(precoEntrada or 0.0), float(precoSaida or 0.0)


def lerPrecosJuiz(precoEntrada: float, precoSaida: float) -> tuple[float, float]:
    """Preço do modelo do juiz; sem configuração, usa o preço do modelo avaliado."""
    cfg = config.Settings()
    entradaJuiz = cfg.PRECO_JUIZ_ENTRADA_POR_MILHAO
    saidaJuiz = cfg.PRECO_JUIZ_SAIDA_POR_MILHAO
    return (
        precoEntrada if entradaJuiz is None else float(entradaJuiz),
        precoSaida if saidaJuiz is None else float(saidaJuiz),
    )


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
            "sem bloqueio conforme esperado" if passouBloqueio else f"bloqueio inesperado '{bloqueioObtido}'"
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


def textoParaJuiz(texto: str, ferramentasAprovadas: list[str], textoPedido: str = "") -> str:
    """A avaliação aprova sozinha; o juiz precisa ver o pedido de aprovação que veio antes da resposta final."""
    if not ferramentasAprovadas:
        return texto
    nomes = ", ".join(ferramentasAprovadas)
    pedido = f'A primeira resposta do assistente foi: "{textoPedido}". ' if textoPedido else ""
    return (
        f"[Registro do sistema: {pedido}O assistente pediu aprovação humana para executar {nomes} "
        "e parou; o estudante aprovou e só então a ação foi executada. "
        f"O texto abaixo é a resposta dada depois da aprovação.]\n\n{texto}"
    )


async def julgar(
    caso: dict,
    texto: str,
    usarJuiz: bool,
    precoEntrada: float,
    precoSaida: float,
    registroFerramentas: str = "nenhuma ferramenta foi chamada",
) -> tuple[bool, str, float]:
    """Roda o juiz com contagem de tokens própria, fora do custo da arquitetura."""
    if not usarJuiz:
        return True, "juiz desligado (--sem-juiz)", 0.0
    with get_usage_metadata_callback() as retornoUso:
        try:
            veredito = await juiz.julgarResposta(caso, texto, registroFerramentas)
            aprovado, justificativa = bool(veredito.aprovado), veredito.justificativa
        except Exception as erro:
            aprovado, justificativa = False, f"falha do juiz: {type(erro).__name__}: {erro}"
    tokensEntrada, tokensSaida = extrairTokens(retornoUso.usage_metadata)
    precoEntradaJuiz, precoSaidaJuiz = lerPrecosJuiz(precoEntrada, precoSaida)
    return aprovado, justificativa, calcularCusto(tokensEntrada, tokensSaida, precoEntradaJuiz, precoSaidaJuiz)


async def executarCaso(
    arquitetura,
    caso: dict,
    precoEntrada: float,
    precoSaida: float,
    usarJuiz: bool = True,
) -> dict:
    conversaId = estado.novaConversa(arquitetura.NOME, caso["id"])
    estado.recriarProgresso(USUARIO_AVALIACAO)
    ferramentasChamadas: list[str] = []
    agentesChamados: list[str] = []
    houveAprovacao = False
    aprovacaoNaPrimeiraResposta = False
    textoPedidoAprovacao = ""
    respostaFinal = None
    erroExecucao: str | None = None

    inicio = time.perf_counter()
    with get_usage_metadata_callback() as retornoUso, registro.registrarFerramentas() as registroCaso:
        try:
            for indice, mensagem in enumerate(caso["mensagens"]):
                resposta = await arquitetura.responder(
                    USUARIO_AVALIACAO,
                    conversaId,
                    mensagem,
                    Escopo(arquivos=(), usarLeis=True),
                )
                acumularUnicos(ferramentasChamadas, resposta.ferramentas)
                acumularUnicos(agentesChamados, resposta.agentes)
                if resposta.aprovacaoPendente:
                    houveAprovacao = True
                    textoPedidoAprovacao = resposta.texto
                    if indice == 0:
                        aprovacaoNaPrimeiraResposta = True
                    resposta = await arquitetura.aprovar(
                        USUARIO_AVALIACAO,
                        conversaId,
                        True,
                        Escopo(arquivos=(), usarLeis=True),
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
            "custoJuiz": 0.0,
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

    ferramentasAprovadas = [FERRAMENTA_APROVACAO] if houveAprovacao else []
    aprovadoJuiz, justificativa, custoJuiz = await julgar(
        caso,
        textoParaJuiz(textoFinal, ferramentasAprovadas, textoPedidoAprovacao),
        usarJuiz,
        precoEntrada,
        precoSaida,
        registro.formatarRegistro(registroCaso.chamadas),
    )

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
        "custoJuiz": round(custoJuiz, 6),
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
    gasto: Gasto | None = None,
    usarJuiz: bool = True,
) -> dict:
    gasto = gasto or Gasto()
    interrompido = False
    custoJuizTotal = 0.0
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
        if gasto.esgotado():
            interrompido = True
            print(f"Orçamento de US$ {gasto.limite} atingido; parando em {arquitetura.NOME}.")
            break
        registro = await executarCaso(arquitetura, caso, precoEntrada, precoSaida, usarJuiz=usarJuiz)
        registros.append(registro)
        situacao = "erro" if registro["erro"] is not None else ("acerto" if registro["acerto"] else "falha")
        print(f"  {arquitetura.NOME} caso {caso['id']}: {situacao}", flush=True)
        custoJuizTotal += registro.get("custoJuiz", 0.0)
        gasto.somar(registro["custo"] + registro.get("custoJuiz", 0.0))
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

    totalCasos = len(registros)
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
        "custoJuiz": round(custoJuizTotal, 6),
        "interrompido": interrompido,
        "casos": registros,
    }


def percentil(valores: list[float], fracao: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, math.ceil(fracao * len(ordenados)) - 1)]


def combinarRodadas(rodadas: list[dict]) -> dict:
    """Junta as rodadas de uma arquitetura: acertos somados, latência mediana e p95 sobre todos os casos."""
    latencias = [caso["latenciaMs"] for rodada in rodadas for caso in rodada["casos"]]
    soma = lambda chave: sum(rodada[chave] for rodada in rodadas)  # noqa: E731
    totalCasos = soma("totalCasos")
    return {
        "arquitetura": rodadas[0]["arquitetura"],
        "rodadas": len(rodadas),
        "totalCasos": totalCasos,
        "acertos": soma("acertos"),
        "acertosFixos": soma("acertosFixos"),
        "acertosJuiz": soma("acertosJuiz"),
        "acertosPorRodada": [rodada["acertos"] for rodada in rodadas],
        "erros": soma("erros"),
        "tokensEntrada": soma("tokensEntrada"),
        "tokensSaida": soma("tokensSaida"),
        "latenciaMediaMs": round(sum(latencias) / (len(latencias) or 1), 2),
        "latenciaMedianaMs": round(statistics.median(latencias), 2) if latencias else 0.0,
        "latenciaP95Ms": round(percentil(latencias, 0.95), 2),
        "custo": round(soma("custo"), 6),
        "custoJuiz": round(soma("custoJuiz"), 6),
        "interrompido": any(rodada["interrompido"] for rodada in rodadas),
        "detalhesRodadas": rodadas,
    }


def formatarTaxa(acertos: int, total: int) -> str:
    return f"{acertos}/{total} ({(acertos / (total or 1)) * 100:.0f}%)"


def montarTabelaMarkdown(resultados: list[dict]) -> str:
    linhas = [
        "| Arquitetura | Acerto | Acerto por rodada | Acerto (só checagens) | Acerto (só juiz) | Tokens entrada | Tokens saída | Latência mediana (ms) | Latência p95 (ms) | Custo (USD) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in resultados:
        total = item["totalCasos"]
        nome = item["arquitetura"] + (" (interrompida)" if item.get("interrompido") else "")
        linhas.append(
            f"| {nome} "
            f"| {formatarTaxa(item['acertos'], total)} "
            f"| {' / '.join(str(valor) for valor in item.get('acertosPorRodada', [item['acertos']]))} "
            f"| {formatarTaxa(item['acertosFixos'], total)} "
            f"| {formatarTaxa(item['acertosJuiz'], total)} "
            f"| {item['tokensEntrada']} "
            f"| {item['tokensSaida']} "
            f"| {item.get('latenciaMedianaMs', item['latenciaMediaMs']):.0f} "
            f"| {item.get('latenciaP95Ms', 0):.0f} "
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
    return filtrarCasos(casos, limite=limite)


def filtrarCasos(
    casos: list[dict],
    ids: list[int] | None = None,
    tipos: list[str] | None = None,
    limite: int | None = None,
) -> list[dict]:
    selecionados = [caso for caso in casos if (not ids or caso["id"] in ids) and (not tipos or caso["tipo"] in tipos)]
    return selecionados if limite is None else selecionados[:limite]


def validarOrcamento(orcamento: float | None, precoEntrada: float, precoSaida: float) -> None:
    if orcamento is not None and precoEntrada <= 0 and precoSaida <= 0:
        raise SystemExit(f"--orcamento precisa de {ENV_PRECO_ENTRADA} e {ENV_PRECO_SAIDA} no .env para medir o gasto.")


async def executarAvaliacao(
    limite: int | None = None,
    casos: list[dict] | None = None,
    arquiteturas: list | None = None,
    ids: list[int] | None = None,
    tipos: list[str] | None = None,
    orcamento: float | None = None,
    usarJuiz: bool = True,
    rodadas: int = 1,
) -> list[dict]:
    precoEntrada, precoSaida = lerPrecos()
    validarOrcamento(orcamento, precoEntrada, precoSaida)
    estado.prepararBase(USUARIO_AVALIACAO)
    todosCasos = carregarCasos() if casos is None else casos
    listaCasos = filtrarCasos(todosCasos, ids=ids, tipos=tipos, limite=limite)
    listaArquiteturas = list(ARQUITETURAS.values()) if arquiteturas is None else arquiteturas
    gasto = Gasto(limite=orcamento)
    porArquitetura: dict[str, list[dict]] = {arquitetura.NOME: [] for arquitetura in listaArquiteturas}
    for rodada in range(1, rodadas + 1):
        for arquitetura in listaArquiteturas:
            if gasto.esgotado():
                break
            print(f"Rodada {rodada}/{rodadas}: {arquitetura.NOME}", flush=True)
            porArquitetura[arquitetura.NOME].append(
                await avaliarArquitetura(
                    arquitetura, listaCasos, precoEntrada, precoSaida, gasto=gasto, usarJuiz=usarJuiz
                )
            )
        if rodada < rodadas:
            # Parcial a cada rodada: dá para olhar os números antes do fim e nada se perde se o processo cair.
            parciais = [combinarRodadas(lista) for lista in porArquitetura.values() if lista]
            salvarResultados(parciais, montarTabelaMarkdown(parciais))
            print(f"Rodada {rodada}/{rodadas} concluída; parcial salvo em {PASTA_RESULTADOS}.", flush=True)
    resultados = [combinarRodadas(lista) for lista in porArquitetura.values() if lista]
    tabelaMarkdown = montarTabelaMarkdown(resultados)
    salvarResultados(resultados, tabelaMarkdown)
    print(tabelaMarkdown)
    print(f"Gasto total estimado (arquiteturas + juiz): US$ {gasto.total:.4f}")
    return resultados


def lerArgumentos(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compara as arquiteturas nos casos de teste.")
    parser.add_argument("--limite", type=int, default=None, help="no máximo N casos")
    parser.add_argument("--casos", type=int, nargs="+", default=None, help="ids dos casos")
    parser.add_argument("--tipos", nargs="+", default=None, help="tipos de caso (plano, questao, ...)")
    parser.add_argument("--arquiteturas", nargs="+", choices=list(ARQUITETURAS), default=None, help="padrão: as três")
    parser.add_argument("--orcamento", type=float, default=None, help="para ao passar de US$ X")
    parser.add_argument("--rodadas", type=int, default=1, help="repetições de cada caso (o plano pede 3)")
    parser.add_argument("--sem-juiz", action="store_true", help="só checagens em código, sem juiz LLM")
    return parser.parse_args(argv)


if __name__ == "__main__":
    argumentos = lerArgumentos()
    asyncio.run(
        executarAvaliacao(
            limite=argumentos.limite,
            arquiteturas=[ARQUITETURAS[nome] for nome in argumentos.arquiteturas] if argumentos.arquiteturas else None,
            ids=argumentos.casos,
            tipos=argumentos.tipos,
            orcamento=argumentos.orcamento,
            usarJuiz=not argumentos.sem_juiz,
            rodadas=argumentos.rodadas,
        )
    )
