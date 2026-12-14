"""Cronograma diário em código: orçamento, prioridade, fila de teoria, revisões e simulado."""

from datetime import date, timedelta

from assistente.estudo import cronograma as c

HOJE = date(2027, 3, 1)  # segunda-feira


def assunto(i: int, nome: str, **extra) -> c.Assunto:
    return c.Assunto(id=f"a{i}", nome=nome, meta=f"explicar {nome}", **extra)


ASSUNTOS = [
    assunto(1, "YOLO", fontes=[c.FonteAssunto(arquivo="aula07.pdf", paginaInicio=18, paginaFim=21)]),
    assunto(2, "IoU e NMS"),
    assunto(3, "Faster R-CNN"),
    assunto(4, "Segmentação"),
]


def priorizados(**extra) -> list[c.AssuntoPriorizado]:
    argumentos = {
        "desempenho": {},
        "revisoesVencidas": {},
        "fixados": set(),
        "avaliadosDificeis": set(),
        "estudados": set(),
    }
    argumentos.update(extra)
    return c.priorizar(ASSUNTOS, **argumentos)


def contexto(**extra) -> c.Contexto:
    base = {"assuntos": priorizados(), "horasSemana": 12, "objetivo": "prova", "duracoes": c.Duracoes(), "hoje": HOJE}
    base.update(extra)
    return c.Contexto(**base)


def test_prioridade_sobe_com_erro_dificuldade_e_revisao_e_explica_o_motivo():
    lista = priorizados(
        desempenho={"iou e nms": c.Desempenho(acertos=1, total=5)},
        revisoesVencidas={"Faster R-CNN": date(2027, 2, 20)},
    )
    porNome = {a.nome: a for a in lista}
    assert porNome["IoU e NMS"].pontuacao > porNome["YOLO"].pontuacao
    assert "acertou 1 de 5 nas questões" in porNome["IoU e NMS"].motivos
    assert porNome["Faster R-CNN"].motivos[0].startswith("revisão vencida desde 20/02")
    assert lista[0].nome == "IoU e NMS"


def test_fixar_assunto_poe_no_topo_com_prioridade_alta():
    lista = priorizados(fixados={"a4"})
    assert lista[0].nome == "Segmentação"
    assert lista[0].prioridade == "alta" and lista[0].fixado
    assert lista[0].motivos[0] == "fixado por você"


def test_nenhum_dia_passa_do_orcamento_e_domingo_e_folga():
    dias = c.montarDias(contexto())
    orcamento = c.orcamentoDoDia(12)
    assert all(d.totalMinutos <= orcamento for d in dias)
    assert all(d.folga for d in dias if d.data.weekday() == c.DOMINGO)
    assert len(dias) == c.DIAS_SEM_DATA


def test_dia_tem_teoria_seguida_de_questoes_do_mesmo_assunto_com_acao():
    hoje = c.montarDias(contexto())[0]
    tipos = [b.tipo for b in hoje.blocos if b.tipo != "pausa"]
    assert tipos[:2] == ["teoria", "questoes"]
    teoria, questoes = [b for b in hoje.blocos if b.tipo in ("teoria", "questoes")][:2]
    assert teoria.assuntoId == questoes.assuntoId
    assert "aula07.pdf, p. 18 a 21" in teoria.objetivo
    assert questoes.acao and questoes.acao.tipo == "questoes" and 3 <= questoes.acao.quantidade <= 10


def test_pausa_entre_blocos_longos():
    hoje = c.montarDias(contexto(horasSemana=20))[0]
    tipos = [b.tipo for b in hoje.blocos]
    assert "pausa" in tipos
    assert tipos[0] != "pausa"


def test_tempo_hoje_curto_cabe_e_o_resto_vai_para_frente():
    dias = c.montarDias(contexto(minutosHoje=30))
    assert dias[0].totalMinutos <= 30
    assert dias[0].blocos
    assert any(b.tipo == "teoria" for b in dias[1].blocos)


def test_mesmo_assunto_nao_tem_teoria_em_dias_seguidos():
    dias = [d for d in c.montarDias(contexto()) if not d.folga]
    teorias = [next((b.assuntoId for b in d.blocos if b.tipo == "teoria"), None) for d in dias]
    assert all(a != b or a is None for a, b in zip(teorias, teorias[1:], strict=False))


def test_simulado_no_sabado_quando_objetivo_e_prova():
    dias = c.montarDias(contexto())
    sabado = next(d for d in dias if d.data.weekday() == c.SABADO)
    assert any(b.tipo == "simulado" for b in sabado.blocos)
    faculdade = c.montarDias(contexto(objetivo="faculdade"))
    assert not any(b.tipo == "simulado" for d in faculdade for b in d.blocos)


def test_revisao_espacada_depois_da_teoria():
    dias = c.montarDias(contexto())
    primeiro = next(b for b in dias[0].blocos if b.tipo == "teoria")
    em3 = dias[3]
    assert any(b.tipo == "revisao" and b.assuntoId == primeiro.assuntoId for b in em3.blocos)


def test_plano_termina_na_vespera_da_prova():
    prova = HOJE + timedelta(days=10)
    dias = c.montarDias(contexto(dataProva=prova))
    assert dias[-1].data == prova - timedelta(days=1)


def test_teoria_feita_sai_da_fila_e_bloco_feito_de_hoje_e_mantido():
    lista = priorizados()
    feito = c.Bloco(id="x", tipo="teoria", assuntoId=lista[0].id, assunto=lista[0].nome, minutos=50, feito=True)
    dias = c.montarDias(contexto(assuntos=lista, feitos=[(HOJE, feito)], minutosHoje=90))
    assert dias[0].blocos[0].id == "x"
    teoriasNovas = [b for d in dias for b in d.blocos if b.tipo == "teoria" and b.id != "x"]
    sessoes = sum(1 for b in teoriasNovas if b.assuntoId == lista[0].id)
    assert sessoes == c.sessoesDeTeoria(lista[0], c.Preferencias()) - 1


def test_revisao_vencida_entra_hoje():
    dias = c.montarDias(contexto(revisoesVencidas=["IoU e NMS"]))
    assert dias[0].blocos[0].tipo == "revisao"
    assert dias[0].blocos[0].assunto == "IoU e NMS"


def test_revisao_que_cai_na_folga_passa_para_o_dia_seguinte():
    # Teoria na quinta (hoje = segunda + 3): a revisão de 3 dias cai no domingo, que é folga.
    quinta = HOJE + timedelta(days=3)
    lista = priorizados()
    feito = c.Bloco(id="x", tipo="teoria", assuntoId=lista[1].id, assunto=lista[1].nome, minutos=50, feito=True)
    dias = c.montarDias(contexto(assuntos=lista, hoje=quinta, feitos=[(quinta, feito)], minutosHoje=60))
    segunda = next(d for d in dias if d.data == quinta + timedelta(days=4))
    assert any(b.tipo == "revisao" and b.assuntoId == lista[1].id for b in segunda.blocos)


def test_revisao_feita_hoje_nao_volta_ao_refazer_o_dia():
    lista = priorizados()
    ontem = HOJE - timedelta(days=3)
    teoria = c.Bloco(id="t", tipo="teoria", assuntoId=lista[0].id, assunto=lista[0].nome, minutos=50, feito=True)
    revisao = c.Bloco(id="r", tipo="revisao", assuntoId=lista[0].id, assunto=lista[0].nome, minutos=15, feito=True)
    vencida = c.Bloco(id="v", tipo="revisao", assunto="IoU e NMS", minutos=15, feito=True)
    dias = c.montarDias(
        contexto(
            assuntos=lista,
            feitos=[(ontem, teoria), (HOJE, revisao), (HOJE, vencida)],
            revisoesVencidas=["IoU e NMS"],
        )
    )
    revisoesHoje = [b for b in dias[0].blocos if b.tipo == "revisao"]
    assert [b.id for b in revisoesHoje] == ["r", "v"]


def test_recalculo_segue_a_mesma_regra_de_revisao():
    # Assunto de prioridade média não ganha revisão de 1 dia, nem depois de recalcular.
    lista = priorizados()
    media = next(a for a in lista if a.prioridade != "alta")
    teoria = c.Bloco(id="t", tipo="teoria", assuntoId=media.id, assunto=media.nome, minutos=50, feito=True)
    ontem = HOJE - timedelta(days=1)
    dias = c.montarDias(contexto(assuntos=lista, feitos=[(ontem, teoria)]))
    assert not any(b.tipo == "revisao" and b.assuntoId == media.id for b in dias[0].blocos)
    assert any(b.tipo == "revisao" and b.assuntoId == media.id for b in dias[2].blocos)


def test_dias_de_estudo_escolhidos_viram_o_resto_folga_e_dividem_as_horas():
    dias = c.montarDias(contexto(horasSemana=6, diasEstudo=(0, 2, 4)))  # segunda, quarta, sexta
    estudo = [d for d in dias if not d.folga]
    assert {d.data.weekday() for d in estudo} == {0, 2, 4}
    assert all(d.folga for d in dias if d.data.weekday() not in (0, 2, 4))
    assert c.orcamentoDoDia(6, 3) == 120
    assert all(0 < d.totalMinutos <= 120 for d in estudo)


def test_sem_sabado_o_simulado_vai_para_o_ultimo_dia_de_estudo():
    dias = c.montarDias(contexto(diasEstudo=(0, 1, 2, 3, 4)))
    simulados = {d.data.weekday() for d in dias for b in d.blocos if b.tipo == "simulado"}
    assert simulados == {4}


def test_folga_numa_data_tira_os_blocos_e_leva_a_revisao_adiante():
    base = c.montarDias(contexto())
    teoria = next(b for b in base[0].blocos if b.tipo == "teoria")
    revisaoEm3 = HOJE + timedelta(days=3)
    dias = c.montarDias(contexto(folgas=frozenset({revisaoEm3})))
    porData = {d.data: d for d in dias}
    assert porData[revisaoEm3].folga and not porData[revisaoEm3].blocos
    seguinte = porData[revisaoEm3 + timedelta(days=1)]
    assert any(b.tipo == "revisao" and b.assuntoId == teoria.assuntoId for b in seguinte.blocos)


def contar(dias: list[c.DiaPlano], tipo: str) -> int:
    return sum(1 for d in dias for b in d.blocos if b.tipo == tipo)


def test_preferencias_mudam_os_blocos_sem_passar_do_orcamento():
    normal = c.montarDias(contexto())
    praticar = c.Preferencias(teoria="menos", questoes="mais", resumos="nunca", dificuldade="facil")
    dias = c.montarDias(contexto(preferencias=praticar))

    assert contar(dias, "questoes") > contar(normal, "questoes")
    assert contar(dias, "resumo") == 0
    dificuldades = {b.acao.dificuldade for d in dias for b in d.blocos if b.tipo == "questoes"}
    assert dificuldades == {"facil"}
    assert all(b.minutos <= c.Duracoes().medio for d in dias for b in d.blocos if b.tipo == "teoria")
    orcamento = c.orcamentoDoDia(12)
    assert all(d.totalMinutos <= orcamento for d in dias)


def test_resumo_sempre_e_mais_revisao():
    lista = priorizados()
    media = next(a for a in lista if a.prioridade != "alta")
    teoria = c.Bloco(id="t", tipo="teoria", assuntoId=media.id, assunto=media.nome, minutos=50, feito=True)
    ontem = HOJE - timedelta(days=1)
    dias = c.montarDias(
        contexto(
            assuntos=lista, feitos=[(ontem, teoria)], preferencias=c.Preferencias(revisoes="mais", resumos="sempre")
        )
    )
    assert any(b.tipo == "revisao" and b.assuntoId == media.id for b in dias[0].blocos)
    teorias = [b for d in dias for b in d.blocos if b.tipo == "teoria"]
    assert contar(dias, "resumo") >= len({b.assuntoId for b in teorias}) - 1


def test_foco_e_adiar_pedidos_mudam_a_prioridade_com_motivo():
    foco = ASSUNTOS[-1].model_copy(update={"foco": True})
    adiado = ASSUNTOS[0].model_copy(update={"adiar": True})
    lista = c.priorizar([adiado, *ASSUNTOS[1:-1], foco], {}, {}, set(), set(), set())
    assert lista[0].id == foco.id and "você pediu foco nas observações" in lista[0].motivos
    assert lista[-1].id == adiado.id


def assuntosDeTresPdfs() -> list[c.AssuntoPriorizado]:
    """Um PDF marcado como difícil (5 assuntos) e outros dois sem dificuldade (3 cada)."""

    def doArquivo(arquivo: str, i: int, dificil: bool) -> c.Assunto:
        fonte = c.FonteAssunto(arquivo=f"{arquivo}.pdf", paginaInicio=i, paginaFim=i)
        return c.Assunto(id=f"{arquivo}{i}", nome=f"{arquivo} {i}", dificil=dificil, fontes=[fonte])

    brutos = [doArquivo("dificil", i, True) for i in range(1, 6)]
    brutos += [doArquivo(nome, i, False) for nome in ("redes", "otimizacao") for i in range(1, 4)]
    return c.priorizar(brutos, {}, {}, set(), set(), set())


def arquivosEstudados(dias: list[c.DiaPlano]) -> list[str]:
    return [b.assunto.split()[0] for d in dias for b in d.blocos if b.tipo == "teoria"]


def test_prova_perto_com_um_pdf_dificil_tambem_estuda_os_outros_pdfs():
    # Prova na sexta: segunda a quinta para estudar.
    for horas in (6, 10, 20):
        ctx = contexto(assuntos=assuntosDeTresPdfs(), horasSemana=horas, dataProva=HOJE + timedelta(days=4))
        estudados = arquivosEstudados(c.montarDias(ctx))
        assert {"dificil", "redes", "otimizacao"} <= set(estudados), (horas, estudados)
        # O PDF difícil continua com prioridade: começa por ele e tem mais teoria que os outros.
        assert estudados[0] == "dificil"
        assert estudados.count("dificil") >= max(estudados.count("redes"), estudados.count("otimizacao"))


def test_prova_perto_poe_mais_de_uma_teoria_no_dia_sem_passar_do_tempo():
    ctx = contexto(assuntos=assuntosDeTresPdfs(), horasSemana=20, dataProva=HOJE + timedelta(days=4))
    primeiro = c.montarDias(ctx)[0]
    teorias = [b.assunto for b in primeiro.blocos if b.tipo == "teoria"]
    assert len(teorias) >= 2 and len(set(teorias)) == len(teorias)
    assert sum(b.minutos for b in primeiro.blocos) <= c.orcamentoDoDia(20)


def test_sem_pressa_continua_com_uma_teoria_por_dia():
    dias = c.montarDias(contexto(assuntos=assuntosDeTresPdfs(), horasSemana=20))
    assert all(sum(b.tipo == "teoria" for b in d.blocos) <= 1 for d in dias)


def test_intercala_pdfs_mantendo_a_ordem_dentro_de_cada_um():
    ordem = [a.id for a in c.intercalarPorArquivo(assuntosDeTresPdfs())]
    assert ordem[:6] == ["dificil1", "redes1", "otimizacao1", "dificil2", "redes2", "otimizacao2"]
    semFonte = priorizados()[1:]
    assert c.intercalarPorArquivo(semFonte) == semFonte


def test_prova_perto_usa_quase_todo_o_tempo_do_dia():
    # 25 h por semana em 6 dias = 250 min por dia; antes o primeiro dia ficava com 100 min.
    ctx = contexto(assuntos=assuntosDeTresPdfs(), horasSemana=25, dataProva=HOJE + timedelta(days=4))
    orcamento = c.orcamentoDoDia(25)
    for dia in c.montarDias(ctx):
        assert orcamento - 30 <= dia.totalMinutos <= orcamento, (dia.data, dia.totalMinutos)
