"""Avalia a leitura de editais pelo mesmo fluxo de resumo e escolha de cargo da API."""

import argparse
import asyncio
import json
import re
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

from assistente.conhecimento.edital import extracao, leitura
from assistente.conhecimento.edital.modelos import ErroExtracao
from assistente.infra import config

AMOSTRA = config.ROOT_DIR / "exemplos" / "editais"
CAMPOS = ("banca", "cargo", "dataProva", "disciplinas", "totalQuestoes")


def normalizar(nome: str) -> str:
    texto = unicodedata.normalize("NFKD", nome.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", texto))


def corresponde(nome: str, alternativas: list[str]) -> bool:
    return normalizar(nome) in {normalizar(item) for item in alternativas}


async def extrair(caminho: Path, cargos: list[str]) -> dict:
    paginas = leitura.lerPaginas(caminho)
    resumo = await extracao.extrairResumo(paginas)
    cargo = next((nome for nome in resumo.cargos if corresponde(nome, cargos)), None)
    if cargo is None:
        return {"cargosOferecidos": resumo.cargos, "erro": "Cargo de referência ausente no resumo."}
    resultado = await extracao.extrairCargo(paginas, cargo)
    campos = resultado.edital.model_dump(mode="json", include=set(CAMPOS) - {"disciplinas"})
    campos["disciplinas"] = [{"nome": d.nome} for d in resultado.edital.disciplinas]
    return campos


def comparar(referencia: dict, obtido: dict) -> dict[str, bool]:
    bancas = referencia["banca"]
    nomesBanca = [*bancas, f"{bancas[0]} {bancas[1]}", f"{bancas[1]} {bancas[0]}"]
    variantes = {normalizar(k): normalizar(v) for k, v in referencia.get("variantesDisciplinas", {}).items()}
    extraidos = (normalizar(item["nome"]) for item in obtido.get("disciplinas", []))
    nomes = {variantes.get(nome, nome) for nome in extraidos}
    return {
        "banca": corresponde(obtido.get("banca", ""), nomesBanca),
        "cargo": corresponde(obtido.get("cargo", ""), referencia["cargo"]),
        "dataProva": obtido.get("dataProva") in referencia["dataProva"],
        "disciplinas": nomes == {normalizar(nome) for nome in referencia["disciplinas"]},
        "totalQuestoes": obtido.get("totalQuestoes") == referencia["totalQuestoes"],
    }


def imprimir(gabaritos: dict, resultados: dict) -> None:
    totais = dict.fromkeys(CAMPOS, 0)
    for nome, referencia in gabaritos.items():
        obtido = resultados[nome]
        acertos = comparar(referencia, obtido)
        for campo, acertou in acertos.items():
            totais[campo] += acertou
        erros = ", ".join(campo for campo in CAMPOS if not acertos[campo])
        pontos = sum(acertos.values())
        print(f"{nome}: {pontos}/{len(CAMPOS)} ({pontos / len(CAMPOS):.0%})", erros and f"— divergências: {erros}")
        if "erro" in obtido:
            print(f"  {obtido['erro']}")
    print("\nAcertos por campo")
    for campo, pontos in totais.items():
        print(f"{campo}: {pontos}/{len(gabaritos)} ({pontos / len(gabaritos):.0%})")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resultado", type=Path, help="Recalcular as taxas de um JSON salvo, sem chamar o modelo.")
    parser.add_argument(
        "--intervalo",
        type=int,
        default=0,
        help="Segundos de pausa a cada dois editais (padrão: 0).",
    )
    args = parser.parse_args()
    if args.intervalo < 0:
        parser.error("--intervalo deve ser maior ou igual a zero")
    gabaritos = json.loads((AMOSTRA / "gabaritos.json").read_text(encoding="utf-8"))
    if args.resultado:
        registro = json.loads(args.resultado.read_text(encoding="utf-8"))
        if set(registro["editais"]) != set(gabaritos):
            parser.exit(1, "Resultado incompleto ou de outra amostra.\n")
    else:
        if config.MODELO.startswith("openrouter:") and not config.settings.OPENROUTER_API_KEY:
            parser.exit(1, "Configure OPENROUTER_API_KEY no ambiente ou no .env para medir com o modelo selecionado.\n")
        pasta = config.PASTA_DADOS / "avaliacao"
        pasta.mkdir(exist_ok=True, parents=True)
        arquivo = pasta / f"extracao-{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}.json"
        registro = {"modelo": config.MODELO, "editais": {}}
        print(f"Gravando em {arquivo}", flush=True)
        for nome, referencia in gabaritos.items():
            if args.intervalo and registro["editais"] and len(registro["editais"]) % 2 == 0:
                await asyncio.sleep(args.intervalo)
            try:
                obtido = await extrair(AMOSTRA / f"{nome}.pdf", referencia["cargo"])
            except ErroExtracao as erro:
                if erro.__cause__ is not None:
                    parser.exit(1, f"{nome}: {erro} ({type(erro.__cause__).__name__})\n")
                obtido = {"erro": str(erro)}
            registro["editais"][nome] = obtido
            arquivo.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    imprimir(gabaritos, registro["editais"])


if __name__ == "__main__":
    asyncio.run(main())
