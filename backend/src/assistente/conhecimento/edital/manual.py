import re

from assistente.conhecimento.edital.modelos import MAX_DISCIPLINAS, MAX_TAMANHO_TOPICO, Disciplina

PADRAO_QUESTOES = re.compile(r"\((\d{1,3})\)\s*$")
MAX_QUESTOES = 500


def lerLinha(linha: str) -> Disciplina:
    nome, _, topicosTexto = linha.partition(":")
    questoes = None
    correspondencia = PADRAO_QUESTOES.search(nome)
    if correspondencia:
        questoes = int(correspondencia.group(1))
        nome = nome[: correspondencia.start()]
        if not 0 < questoes <= MAX_QUESTOES:
            raise ValueError(f"Número de questões inválido em '{nome.strip()}': use de 1 a {MAX_QUESTOES}.")
    topicos = [topico.strip()[:MAX_TAMANHO_TOPICO] for topico in topicosTexto.split(";")]
    return Disciplina(
        nome=nome.strip()[:200],
        questoes=questoes,
        topicos=[topico for topico in topicos if topico],
    )


def lerDisciplinas(texto: str) -> list[Disciplina]:
    """Uma disciplina por linha: 'Nome (questões): tópico 1; tópico 2'. Questões e tópicos são opcionais."""
    linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]
    if not linhas:
        raise ValueError("Informe pelo menos uma disciplina.")
    if len(linhas) > MAX_DISCIPLINAS:
        raise ValueError(f"Informe no máximo {MAX_DISCIPLINAS} disciplinas.")
    porNome: dict[str, Disciplina] = {}
    for linha in linhas:
        if not linha.partition(":")[0].strip():
            raise ValueError("Toda linha precisa começar com o nome da disciplina.")
        disciplina = lerLinha(linha)
        chave = disciplina.nome.casefold()
        anterior = porNome.get(chave)
        if anterior is not None:
            topicos = anterior.topicos + [t for t in disciplina.topicos if t not in anterior.topicos]
            disciplina = anterior.model_copy(
                update={"topicos": topicos, "questoes": anterior.questoes or disciplina.questoes}
            )
        porNome[chave] = disciplina
    return list(porNome.values())
