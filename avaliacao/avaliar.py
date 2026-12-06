import asyncio
import json
from pathlib import Path
import sys
import time

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from langchain_core.callbacks import get_usage_metadata_callback

from arquiteturas import agente, multiagente, workflow
from avaliacao.juiz import julgarResposta


def somarTokens(metadadosUso: dict) -> int:
    total = 0
    for dadosModelo in metadadosUso.values():
        total += dadosModelo.get("total_tokens", 0)
    return total


async def avaliarArquitetura(arquitetura, casos: list[dict]) -> dict:
    aprovados = 0
    totalTokens = 0
    latenciaTotalMs = 0.0
    custoTotal = 0.0

    for caso in casos:
        conversaId = f"eval-{arquitetura.NOME}-{caso['id']}"
        inicio = time.perf_counter()
        with get_usage_metadata_callback() as retornoUso:
            resposta = None
            for mensagem in caso["mensagens"]:
                resposta = await arquitetura.responder("avaliacao", conversaId, mensagem)
        latenciaTotalMs += (time.perf_counter() - inicio) * 1000
        totalTokens += somarTokens(retornoUso.usage_metadata)
        veredito = await julgarResposta(caso, resposta.texto if resposta else "")
        if veredito.aprovado:
            aprovados += 1

    quantidade = len(casos) or 1
    return {
        "arquitetura": arquitetura.NOME,
        "acerto": f"{aprovados}/{len(casos)} ({(aprovados / quantidade) * 100:.0f}%)",
        "tokens": totalTokens,
        "latenciaMs": round(latenciaTotalMs / quantidade, 2),
        "custo": round(custoTotal, 4),
    }


async def executarAvaliacao() -> None:
    caminhoCasos = Path(__file__).resolve().parent / "casos.json"
    casos = json.loads(caminhoCasos.read_text(encoding="utf-8"))
    arquiteturas = [workflow, agente, multiagente]
    resultados = []
    for arquitetura in arquiteturas:
        resultados.append(await avaliarArquitetura(arquitetura, casos))

    print("| Arquitetura | Acerto | Tokens | Latência Média (ms) | Custo (USD) |")
    print("| --- | --- | --- | --- | --- |")
    for item in resultados:
        print(
            f"| {item['arquitetura']} | {item['acerto']} | {item['tokens']} | "
            f"{item['latenciaMs']} | {item['custo']:.4f} |"
        )


if __name__ == "__main__":
    asyncio.run(executarAvaliacao())
