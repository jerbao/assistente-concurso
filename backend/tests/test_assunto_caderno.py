"""Assunto do caderno precisa ser descritivo: uma palavra solta ("Transformer") não acha nada no índice."""

from langchain_core.messages import AIMessage, HumanMessage

from assistente.agentes import agente, multiagente, workflow
from assistente.ferramentas.grupos import cadernos


def test_prompts_pedem_assunto_descritivo_com_termos_do_material():
    for prompt in (agente.PROMPT_SISTEMA, multiagente.PROMPT_ELABORADOR, workflow.PROMPT_CADERNO):
        assert "palavra solta" in prompt


def test_descricao_da_ferramenta_pede_assunto_descritivo():
    assert "palavra solta" in cadernos.DESCRICAO


def test_workflow_extrai_assunto_com_a_conversa_recente():
    mensagens = [
        HumanMessage(content="Explique a geração de texto no Transformer"),
        AIMessage(content="Gerar texto é repetir o ciclo: greedy, beam search e sampling (p. 15)."),
        HumanMessage(content="Gere um caderno de 10 questões sobre esse assunto"),
    ]

    contexto = workflow.conversaParaCaderno(mensagens)

    assert "Assistente: Gerar texto é repetir o ciclo" in contexto
    assert contexto.rstrip().endswith("Estudante: Gere um caderno de 10 questões sobre esse assunto")


def test_conversa_para_caderno_corta_respostas_longas():
    mensagens = [AIMessage(content="x" * 5000), HumanMessage(content="caderno disso")]
    assert len(workflow.conversaParaCaderno(mensagens)) < 2000
