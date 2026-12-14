"""Cronograma diário calculado em código, sem modelo.

Recebe os assuntos (já agrupados), o perfil, o desempenho e o histórico de blocos feitos e devolve,
dia a dia, blocos ordenados: revisões, simulado, teoria, questões, resumo e pausas. A soma de cada dia
nunca passa do orçamento; o que não coube fica na fila para os próximos dias.
"""

import math
import uuid
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field

from assistente.estudo.preferencias import QUESTOES_EXTRAS, REVISOES_POR_DIA, Preferencias

TipoBloco = Literal["teoria", "questoes", "revisao", "resumo", "simulado", "flashcards", "pausa"]
Duracao = Literal["curto", "medio", "longo"]
Objetivo = Literal["prova", "concurso", "faculdade", "aprender"]
Prioridade = Literal["alta", "media", "baixa"]
Avaliacao = Literal["facil", "ok", "dificil"]

DIAS_SEM_DATA = 28
DIAS_MAXIMOS = 60
DIAS_PADRAO = (0, 1, 2, 3, 4, 5)  # segunda a sábado; 0 = segunda, como em date.weekday()
MINUTOS_SEM_PAUSA = 45
INTERVALOS_REVISAO = (1, 3, 7)
SABADO = 5
DOMINGO = 6
QUESTOES_MAXIMAS = 10
LIMIAR_ALTA = 70
LIMIAR_MEDIA = 50
PONTUACAO_BASE = 45  # assunto sem sinal nenhum fica em prioridade média
TEORIAS_POR_DIA = 3  # teto quando a prova está perto e não dá para estudar um assunto por dia


class Duracoes(BaseModel):
    curto: int = Field(default=15, ge=5, le=30)
    medio: int = Field(default=25, ge=10, le=60)
    longo: int = Field(default=50, ge=20, le=120)
    pausa: int = Field(default=10, ge=0, le=30)


class FonteAssunto(BaseModel):
    arquivo: str
    paginaInicio: int
    paginaFim: int


class Assunto(BaseModel):
    id: str
    nome: str
    meta: str = ""
    dificil: bool = False
    foco: bool = False  # pedido nas observações: estudar antes
    adiar: bool = False  # pedido nas observações: deixar para depois
    pesoEdital: float = Field(default=0, ge=0, le=1)
    fontes: list[FonteAssunto] = Field(default_factory=list)


class AssuntoPriorizado(Assunto):
    prioridade: Prioridade
    pontuacao: int
    motivos: list[str]
    fixado: bool = False


class Acao(BaseModel):
    tipo: Literal["questoes", "resumo", "duvida", "simulado"]
    assunto: str
    quantidade: int = 0
    dificuldade: Literal["facil", "medio", "dificil"] | None = None


class Bloco(BaseModel):
    id: str
    tipo: TipoBloco
    assuntoId: str | None = None
    assunto: str = ""
    minutos: int
    duracao: Duracao | None = None
    prioridade: Prioridade | None = None
    objetivo: str = ""
    motivo: str = ""
    acao: Acao | None = None
    feito: bool = False
    avaliacao: Avaliacao | None = None


class DiaPlano(BaseModel):
    data: date
    foco: str = ""
    totalMinutos: int = 0
    folga: bool = False
    blocos: list[Bloco] = Field(default_factory=list)


@dataclass(frozen=True)
class Desempenho:
    acertos: int
    total: int


@dataclass
class Contexto:
    """Entrada do cálculo: tudo o que muda a ordem e o tamanho dos blocos."""

    assuntos: list[AssuntoPriorizado]
    horasSemana: int
    objetivo: Objetivo
    duracoes: Duracoes
    hoje: date
    dataProva: date | None = None
    revisoesVencidas: list[str] = field(default_factory=list)
    feitos: list[tuple[date, Bloco]] = field(default_factory=list)
    minutosHoje: int | None = None
    diasEstudo: tuple[int, ...] = DIAS_PADRAO
    folgas: frozenset[date] = frozenset()
    preferencias: Preferencias = field(default_factory=Preferencias)


def normalizar(texto: str) -> str:
    return " ".join(texto.casefold().split())


def casa(nome: str, topico: str) -> bool:
    """Tópico do desempenho (nome livre das questões) corresponde ao assunto do plano?"""
    a, b = normalizar(nome), normalizar(topico)
    return bool(a and b) and (a in b or b in a)


def priorizar(
    assuntos: list[Assunto],
    desempenho: dict[str, Desempenho],
    revisoesVencidas: dict[str, date],
    fixados: set[str],
    avaliadosDificeis: set[str],
    estudados: set[str],
) -> list[AssuntoPriorizado]:
    """Nota de 0 a 100 por assunto, com o motivo de cada ponto, em ordem de prioridade (estável)."""
    resultado: list[AssuntoPriorizado] = []
    for assunto in assuntos:
        pontos, motivos = PONTUACAO_BASE, []
        if assunto.dificil:
            pontos += 20
            motivos.append("você disse que tem dificuldade")
        for topico, d in desempenho.items():
            if d.total >= 2 and casa(assunto.nome, topico):
                taxa = d.acertos / d.total
                if taxa < 0.6:
                    pontos += min(30, round((0.6 - taxa) * 75))
                    motivos.append(f"acertou {d.acertos} de {d.total} nas questões")
                elif taxa >= 0.85:
                    pontos -= 10
                    motivos.append(f"já acerta {d.acertos} de {d.total}")
                break
        for topico, dia in revisoesVencidas.items():
            if casa(assunto.nome, topico):
                pontos += 15
                motivos.append(f"revisão vencida desde {dia.strftime('%d/%m')}")
                break
        if assunto.foco:
            pontos += 20
            motivos.append("você pediu foco nas observações")
        if assunto.adiar:
            pontos -= 20
            motivos.append("você pediu para deixar para depois")
        if assunto.pesoEdital >= 0.5:
            pontos += round(assunto.pesoEdital * 15)
            motivos.append("pesa muito no edital")
        if assunto.id in avaliadosDificeis:
            pontos += 15
            motivos.append("você achou difícil ao estudar")
        if assunto.id not in estudados:
            pontos += 5
        fixado = assunto.id in fixados
        if fixado:
            pontos = 100
            motivos.insert(0, "fixado por você")
        pontos = max(0, min(100, pontos))
        nivel: Prioridade = "alta" if pontos >= LIMIAR_ALTA else "media" if pontos >= LIMIAR_MEDIA else "baixa"
        resultado.append(
            AssuntoPriorizado(
                **assunto.model_dump(),
                prioridade=nivel,
                pontuacao=pontos,
                motivos=motivos or ["segue a ordem do conteúdo"],
                fixado=fixado,
            )
        )
    ordem = {a.id: i for i, a in enumerate(assuntos)}
    return sorted(resultado, key=lambda a: (-a.pontuacao, ordem[a.id]))


def sessoesDeTeoria(assunto: AssuntoPriorizado, preferencias: Preferencias) -> int:
    base = 2 if assunto.prioridade == "alta" else 1
    return {"menos": 1, "normal": base, "mais": base + 1}[preferencias.teoria]


def ultimoDia(hoje: date, dataProva: date | None) -> date:
    if dataProva is None:
        return hoje + timedelta(days=DIAS_SEM_DATA - 1)
    return min(dataProva - timedelta(days=1), hoje + timedelta(days=DIAS_MAXIMOS - 1))


def orcamentoDoDia(horasSemana: int, diasPorSemana: int = len(DIAS_PADRAO)) -> int:
    """Minutos de cada dia de estudo: as horas da semana divididas pelos dias escolhidos."""
    return max(5, round(horasSemana * 60 / max(1, diasPorSemana) / 5) * 5)


def descreverFontes(assunto: Assunto) -> str:
    partes = [
        f"{f.arquivo}, p. {f.paginaInicio}"
        if f.paginaInicio == f.paginaFim
        else f"{f.arquivo}, p. {f.paginaInicio} a {f.paginaFim}"
        for f in assunto.fontes
    ]
    return "; ".join(partes)


class MontadorDia:
    """Enche um dia com blocos sem passar do orçamento, inserindo pausas entre blocos longos."""

    def __init__(self, data: date, orcamento: int, duracoes: Duracoes, jaFeitos: list[Bloco]):
        self.data = data
        self.orcamento = orcamento
        self.duracoes = duracoes
        self.blocos: list[Bloco] = list(jaFeitos)
        self.semPausa = 0

    @property
    def usados(self) -> int:
        return sum(b.minutos for b in self.blocos)

    @property
    def restante(self) -> int:
        return self.orcamento - self.usados

    def caber(self, preferida: Duracao) -> tuple[Duracao, int] | None:
        """A maior duração até a preferida que ainda cabe no dia (com a pausa, se precisar)."""
        ordem: list[Duracao] = ["longo", "medio", "curto"]
        for duracao in ordem[ordem.index(preferida) :]:
            minutos = getattr(self.duracoes, duracao)
            pausa = self.duracoes.pausa if self.precisaPausa(minutos) else 0
            if minutos + pausa <= self.restante:
                return duracao, minutos
        return None

    def precisaPausa(self, minutos: int) -> bool:
        return bool(self.blocos) and self.duracoes.pausa > 0 and self.semPausa + minutos > MINUTOS_SEM_PAUSA

    def adicionar(self, bloco: Bloco) -> None:
        if self.precisaPausa(bloco.minutos):
            self.blocos.append(
                Bloco(id=novoId(), tipo="pausa", minutos=self.duracoes.pausa, objetivo="Levante, beba água.")
            )
            self.semPausa = 0
        self.blocos.append(bloco)
        self.semPausa += bloco.minutos


def novoId() -> str:
    return uuid.uuid4().hex[:10]


def blocoTeoria(assunto: AssuntoPriorizado, duracao: Duracao, minutos: int, sessao: int) -> Bloco:
    fontes = descreverFontes(assunto)
    leitura = f"Ler {fontes}. " if fontes else ""
    meta = assunto.meta or f"entender {assunto.nome} a ponto de explicar com suas palavras"
    if sessao > 1:
        leitura = f"2ª sessão: volte ao que ficou confuso{f' ({fontes})' if fontes else ''}. "
    return Bloco(
        id=novoId(),
        tipo="teoria",
        assuntoId=assunto.id,
        assunto=assunto.nome,
        minutos=minutos,
        duracao=duracao,
        prioridade=assunto.prioridade,
        objetivo=f"{leitura}Meta: {meta.rstrip('.')}.",
        motivo=assunto.motivos[0],
        acao=Acao(tipo="duvida", assunto=assunto.nome),
    )


def blocoQuestoes(assunto: AssuntoPriorizado, duracao: Duracao, minutos: int, dificuldade: str) -> Bloco:
    quantidade = max(3, min(QUESTOES_MAXIMAS, minutos // 3))
    rotulo = {"facil": "fáceis", "medio": "médias", "dificil": "difíceis"}[dificuldade]
    return Bloco(
        id=novoId(),
        tipo="questoes",
        assuntoId=assunto.id,
        assunto=assunto.nome,
        minutos=minutos,
        duracao=duracao,
        prioridade=assunto.prioridade,
        objetivo=f"{quantidade} questões {rotulo} de {assunto.nome}. Meta: acertar {math.ceil(quantidade * 0.7)}.",
        motivo=assunto.motivos[0],
        acao=Acao(tipo="questoes", assunto=assunto.nome, quantidade=quantidade, dificuldade=dificuldade),
    )


def blocoRevisao(nome: str, assunto: AssuntoPriorizado | None, duracao: Duracao, minutos: int, motivo: str) -> Bloco:
    fontes = descreverFontes(assunto) if assunto else ""
    return Bloco(
        id=novoId(),
        tipo="revisao",
        assuntoId=assunto.id if assunto else None,
        assunto=nome,
        minutos=minutos,
        duracao=duracao,
        prioridade=assunto.prioridade if assunto else "alta",
        objetivo=f"Revise {nome}{f': releia {fontes}' if fontes else ''} e refaça o que errou.",
        motivo=motivo,
        acao=Acao(tipo="questoes", assunto=nome, quantidade=5, dificuldade="medio"),
    )


def blocoResumo(assunto: AssuntoPriorizado, minutos: int) -> Bloco:
    return Bloco(
        id=novoId(),
        tipo="resumo",
        assuntoId=assunto.id,
        assunto=assunto.nome,
        minutos=minutos,
        duracao="curto",
        prioridade=assunto.prioridade,
        objetivo=f"Resumo esquemático de {assunto.nome}, para revisar depois.",
        motivo="fixa o que acabou de estudar",
        acao=Acao(tipo="resumo", assunto=assunto.nome),
    )


def blocoSimulado(assuntos: list[AssuntoPriorizado], minutos: int) -> Bloco:
    nomes = [a.nome for a in assuntos[:4]]
    quantidade = min(QUESTOES_MAXIMAS, max(5, minutos // 3))
    return Bloco(
        id=novoId(),
        tipo="simulado",
        assunto=", ".join(nomes),
        minutos=minutos,
        duracao="longo",
        prioridade="alta",
        objetivo=f"{quantidade} questões misturadas de {', '.join(nomes)}, cronometrado em {minutos} min.",
        motivo="treina o ritmo de prova com o que já estudou",
        acao=Acao(tipo="simulado", assunto=", ".join(nomes), quantidade=quantidade, dificuldade="medio"),
    )


@dataclass
class Estado:
    """O que muda enquanto os dias são montados: fila de teoria, revisões e assuntos já vistos."""

    fila: list[AssuntoPriorizado]
    sessoesFaltando: dict[str, int]
    sessoesFeitas: dict[str, int]
    estudados: set[str]
    revisoesAgendadas: dict[date, list[str]]
    vencidas: list[str]
    preferencias: Preferencias = field(default_factory=Preferencias)
    ultimaTeoria: str | None = None
    ultimaPratica: dict[str, date] = field(default_factory=dict)


def agendarRevisoes(
    agendadas: dict[date, list[str]],
    assunto: AssuntoPriorizado,
    dia: date,
    desde: date,
    preferencias: Preferencias,
) -> None:
    """Revisões de 1, 3 e 7 dias depois da primeira teoria; a de 1 dia só para prioridade alta.

    "Mais revisão" dá a de 1 dia a todos; "menos" tira a de 1 dia de todos.
    """
    umDia = {"menos": False, "normal": assunto.prioridade == "alta", "mais": True}[preferencias.revisoes]
    for intervalo in INTERVALOS_REVISAO:
        quando = dia + timedelta(days=intervalo)
        if (intervalo > 1 or umDia) and quando >= desde:
            agendadas.setdefault(quando, []).append(assunto.id)


def estadoInicial(ctx: Contexto) -> Estado:
    """Estado a partir do que já foi feito, com as mesmas regras usadas ao montar os dias."""
    porId = {a.id: a for a in ctx.assuntos}
    sessoesFeitas: dict[str, int] = {}
    agendadas: dict[date, list[str]] = {}
    revistasHoje: set[str] = set()
    for dia, bloco in sorted(ctx.feitos, key=lambda par: par[0]):
        if not bloco.feito:
            continue
        if bloco.tipo == "revisao" and dia == ctx.hoje:
            revistasHoje.update(x for x in (bloco.assuntoId, bloco.assunto) if x)
        if bloco.tipo != "teoria" or bloco.assuntoId not in porId:
            continue
        sessoesFeitas[bloco.assuntoId] = sessoesFeitas.get(bloco.assuntoId, 0) + 1
        if sessoesFeitas[bloco.assuntoId] == 1:
            agendarRevisoes(agendadas, porId[bloco.assuntoId], dia, ctx.hoje, ctx.preferencias)
    # Revisão já feita hoje não volta no mesmo dia.
    if ctx.hoje in agendadas:
        agendadas[ctx.hoje] = [i for i in agendadas[ctx.hoje] if i not in revistasHoje]
    vencidas = [n for n in ctx.revisoesVencidas if not any(casa(n, r) or casa(r, n) for r in revistasHoje)]
    faltando = {a.id: max(0, sessoesDeTeoria(a, ctx.preferencias) - sessoesFeitas.get(a.id, 0)) for a in ctx.assuntos}
    return Estado(
        fila=intercalarPorArquivo([a for a in ctx.assuntos if faltando[a.id] > 0]),
        sessoesFaltando=faltando,
        sessoesFeitas=sessoesFeitas,
        estudados={i for i, n in sessoesFeitas.items() if n > 0},
        revisoesAgendadas=agendadas,
        vencidas=vencidas,
        preferencias=ctx.preferencias,
    )


def intercalarPorArquivo(assuntos: list[AssuntoPriorizado]) -> list[AssuntoPriorizado]:
    """Alterna os PDFs na fila, mantendo a prioridade dentro de cada um.

    Sem isso, um PDF marcado como difícil ocupava todos os dias de uma prova próxima e os outros PDFs
    nunca entravam. O PDF do assunto mais prioritário continua abrindo cada rodada. Assuntos sem PDF
    (plano pelo edital) ficam num grupo só, então a ordem deles não muda.
    """
    grupos: dict[str, list[AssuntoPriorizado]] = {}
    for assunto in assuntos:
        chave = assunto.fontes[0].arquivo if assunto.fontes else ""
        grupos.setdefault(chave, []).append(assunto)
    if len(grupos) < 2:
        return list(assuntos)
    filas = list(grupos.values())
    intercalada: list[AssuntoPriorizado] = []
    for rodada in range(max(len(f) for f in filas)):
        intercalada.extend(f[rodada] for f in filas if rodada < len(f))
    return intercalada


def proximoDaFila(estado: Estado, jaHoje: set[str]) -> AssuntoPriorizado | None:
    # Evita repetir no mesmo dia e o mesmo assunto em dois dias seguidos quando há outro na fila.
    livres = [a for a in estado.fila if a.id not in jaHoje]
    for assunto in livres:
        if assunto.id != estado.ultimaTeoria:
            return assunto
    return livres[0] if livres else None


def registrarTeoria(estado: Estado, assunto: AssuntoPriorizado, data: date) -> int:
    estado.sessoesFeitas[assunto.id] = estado.sessoesFeitas.get(assunto.id, 0) + 1
    estado.sessoesFaltando[assunto.id] -= 1
    estado.fila.remove(assunto)
    if estado.sessoesFaltando[assunto.id] > 0:
        # A segunda passada volta depois de outros dois assuntos, para dar tempo de assentar.
        estado.fila.insert(min(2, len(estado.fila)), assunto)
    sessao = estado.sessoesFeitas[assunto.id]
    if sessao == 1:
        agendarRevisoes(estado.revisoesAgendadas, assunto, data, data, estado.preferencias)
    estado.estudados.add(assunto.id)
    estado.ultimaTeoria = assunto.id
    return sessao


def encaixarRevisoes(m: MontadorDia, estado: Estado, porId: dict[str, AssuntoPriorizado]) -> None:
    feitas, limite = 0, REVISOES_POR_DIA[estado.preferencias.revisoes]
    while estado.vencidas and feitas < limite and (encaixe := m.caber("curto")):
        nome = estado.vencidas.pop(0)
        alvo = next((a for a in porId.values() if casa(a.nome, nome)), None)
        m.adicionar(blocoRevisao(nome, alvo, *encaixe, motivo="revisão vencida das suas questões"))
        feitas += 1
    pendentes = list(dict.fromkeys(estado.revisoesAgendadas.pop(m.data, [])))
    while pendentes and feitas < limite and (encaixe := m.caber("curto")):
        assunto = porId[pendentes.pop(0)]
        m.adicionar(blocoRevisao(assunto.nome, assunto, *encaixe, motivo="revisão espaçada do que você estudou"))
        feitas += 1
    adiarRevisoes(estado, m.data, pendentes)


def adiarRevisoes(estado: Estado, data: date, assuntoIds: list[str]) -> None:
    """Revisão que não coube (dia cheio ou folga) passa para o dia seguinte, em vez de sumir."""
    if assuntoIds:
        estado.revisoesAgendadas.setdefault(data + timedelta(days=1), []).extend(assuntoIds)


def encaixarTeoria(m: MontadorDia, estado: Estado, ctx: Contexto, jaHoje: set[str]) -> str:
    assunto = proximoDaFila(estado, jaHoje)
    prefs = ctx.preferencias
    if not assunto or not (encaixe := m.caber("medio" if prefs.teoria == "menos" else "longo")):
        return ""
    sessao = registrarTeoria(estado, assunto, m.data)
    jaHoje.add(assunto.id)
    m.adicionar(blocoTeoria(assunto, *encaixe, sessao))
    normal = ctx.objetivo in ("faculdade", "aprender") or assunto.prioridade == "alta"
    querResumo = sessao == 1 and {"nunca": False, "normal": normal, "sempre": True}[prefs.resumos]
    # Pedido explícito de resumo vem antes das questões, para não ficar sem espaço no dia.
    if querResumo and prefs.resumos == "sempre":
        encaixarResumo(m, assunto)
    if encaixe := m.caber(duracaoDasQuestoes(ctx)):
        m.adicionar(blocoQuestoes(assunto, *encaixe, dificuldade(prefs, "medio" if sessao == 1 else "dificil")))
        estado.ultimaPratica[assunto.id] = m.data
    if querResumo and prefs.resumos != "sempre":
        encaixarResumo(m, assunto)
    return assunto.nome


def encaixarResumo(m: MontadorDia, assunto: AssuntoPriorizado) -> None:
    if encaixe := m.caber("curto"):
        m.adicionar(blocoResumo(assunto, encaixe[1]))


def duracaoDasQuestoes(ctx: Contexto) -> Duracao:
    """Questões logo depois da teoria: médio em prova e concurso, curto no resto; a preferência sobe ou desce."""
    ordem: list[Duracao] = ["curto", "medio", "longo"]
    base = 1 if ctx.objetivo in ("prova", "concurso") else 0
    passo = {"menos": -1, "normal": 0, "mais": 1}[ctx.preferencias.questoes]
    return ordem[max(0, min(2, base + passo))]


def dificuldade(preferencias: Preferencias, calculada: str) -> str:
    return calculada if preferencias.dificuldade == "auto" else preferencias.dificuldade


def completarComQuestoes(m: MontadorDia, estado: Estado, porId: dict[str, AssuntoPriorizado]) -> None:
    praticados = {b.assuntoId for b in m.blocos if b.tipo in ("questoes", "teoria")}
    candidatos = [porId[i] for i in porId if i in estado.estudados and i not in praticados]
    # Quem foi praticado há mais tempo vem antes; no empate, vale a ordem de prioridade.
    candidatos.sort(key=lambda a: estado.ultimaPratica.get(a.id, date.min))
    prefs = estado.preferencias
    for assunto in candidatos[: QUESTOES_EXTRAS[prefs.questoes]]:
        if not (encaixe := m.caber("medio")):
            break
        calculada = "dificil" if assunto.prioridade == "alta" else "medio"
        m.adicionar(blocoQuestoes(assunto, *encaixe, dificuldade(prefs, calculada)))
        estado.ultimaPratica[assunto.id] = m.data


def querSimulado(ctx: Contexto, estado: Estado, data: date) -> bool:
    if ctx.objetivo not in ("prova", "concurso") or len(estado.estudados) < 2:
        return False
    reta = ctx.dataProva is not None and (ctx.dataProva - data).days <= 7 and not estado.fila
    diaSimulado = SABADO if SABADO in ctx.diasEstudo else max(ctx.diasEstudo)
    return data.weekday() == diaSimulado or (reta and data.weekday() == 2)


def diaDeEstudo(ctx: Contexto, data: date) -> bool:
    return data not in ctx.folgas and data.weekday() in ctx.diasEstudo


def teoriasDoDia(ctx: Contexto, estado: Estado, data: date, fim: date) -> int:
    """Uma teoria por dia; mais só quando as sessões que faltam não cabem nos dias até a prova."""
    pendentes = sum(estado.sessoesFaltando.values())
    dias = sum(1 for i in range((fim - data).days + 1) if diaDeEstudo(ctx, data + timedelta(days=i)))
    return max(1, min(TEORIAS_POR_DIA, -(-pendentes // max(1, dias))))


def montarDias(ctx: Contexto) -> list[DiaPlano]:
    """Dias de hoje até a véspera da prova (ou 4 semanas), com os blocos de cada um."""
    porId = {a.id: a for a in ctx.assuntos}
    estado = estadoInicial(ctx)
    feitosHoje = [b for d, b in ctx.feitos if d == ctx.hoje]
    padrao = orcamentoDoDia(ctx.horasSemana, len(ctx.diasEstudo))
    dias: list[DiaPlano] = []
    data, fim = ctx.hoje, ultimoDia(ctx.hoje, ctx.dataProva)
    while data <= fim:
        ehHoje = data == ctx.hoje
        folga = data in ctx.folgas or data.weekday() not in ctx.diasEstudo
        # Hoje vale o que o estudante decidiu agora: tempo informado ou bloco já feito vencem a folga.
        if folga and not (ehHoje and (feitosHoje or ctx.minutosHoje)):
            dias.append(DiaPlano(data=data, foco="Folga", folga=True))
            adiarRevisoes(estado, data, estado.revisoesAgendadas.pop(data, []))
            data += timedelta(days=1)
            continue
        orcamento = ctx.minutosHoje if ehHoje and ctx.minutosHoje is not None else padrao
        m = MontadorDia(data, orcamento, ctx.duracoes, feitosHoje if ehHoje else [])
        encaixarRevisoes(m, estado, porId)
        foco = ""
        if querSimulado(ctx, estado, data) and (encaixe := m.caber("longo")):
            estudados = [a for a in ctx.assuntos if a.id in estado.estudados]
            m.adicionar(blocoSimulado(estudados, encaixe[1]))
            foco = "Simulado"
        teorias: list[str] = []
        jaHoje: set[str] = set()
        limite = teoriasDoDia(ctx, estado, data, fim)
        while len(teorias) < limite and (nome := encaixarTeoria(m, estado, ctx, jaHoje)):
            teorias.append(nome)
        teoria = " e ".join(teorias)
        foco = teoria if not foco else f"{foco} e {teoria}" if teoria else foco
        completarComQuestoes(m, estado, porId)
        if not foco:
            foco = "Revisão e questões" if m.blocos else "Livre"
        dias.append(DiaPlano(data=data, foco=foco, totalMinutos=m.usados, blocos=m.blocos))
        data += timedelta(days=1)
    return dias
