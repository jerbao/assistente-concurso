// Os quatro modos de estudo. Cada botão monta um pedido em texto e manda pela conversa do modo.
// Botões de pedido nunca ficam desativados por validação: o erro aparece junto ao campo.

import { botao, cabecalhoTela, h } from './dom.js';
import { emBreve } from './estado.js';
import { criarConversa, reiniciarConversa, temMensagens } from './conversa.js';

const TOPICO_LIVRE = '__livre__';
const EXEMPLOS_DUVIDAS = [
  'Qual a diferença entre vencimento e remuneração na Lei 8.112?',
  'O que diz o art. 37 da Constituição?',
  'Quais disciplinas caem na minha prova?',
];

function botaoPedido(texto, opcoes) {
  return botao(texto, { ...opcoes, 'data-pedido': true });
}

function topo(modo, titulo, texto, redesenhar) {
  const nova = botao('Nova conversa', {
    icone: 'mais',
    onclick: () => { reiniciarConversa(modo); redesenhar(); },
    title: 'Começa uma conversa nova neste modo',
  });
  return cabecalhoTela('Estudar', titulo, texto, nova);
}

function rotulado(rotulo, entrada) {
  return h('div', { class: 'grupo-campo' }, h('label', { class: 'rotulo-campo', for: entrada.id }, rotulo), entrada);
}

/** Disciplina/tópico do edital, ou campo livre. valor() devolve {disciplina, topico} ou null (e mostra o erro). */
function seletorTopico(edital, chave) {
  const disciplinas = edital?.disciplinas ?? [];
  const livre = h('input', { id: `livre-${chave}`, class: 'campo', placeholder: 'Ex.: atos administrativos', maxlength: 200, 'aria-describedby': `erro-${chave}` });
  const erro = h('p', { class: 'erro-campo', id: `erro-${chave}`, hidden: true });
  const grupoLivre = rotulado(disciplinas.length ? 'Qual tópico?' : 'Tópico', livre);
  livre.addEventListener('input', () => { erro.hidden = true; livre.removeAttribute('aria-invalid'); });

  let selDisciplina = null;
  let selTopico = null;
  const linhas = [];
  if (disciplinas.length) {
    selDisciplina = h('select', { id: `disciplina-${chave}`, class: 'campo' }, disciplinas.map((d) => h('option', { value: d.nome }, d.nome)));
    selTopico = h('select', { id: `topico-${chave}`, class: 'campo' });
    const preencherTopicos = () => {
      const atual = disciplinas.find((d) => d.nome === selDisciplina.value);
      selTopico.replaceChildren(...(atual?.topicos ?? []).map((t) => h('option', { value: t }, t)), h('option', { value: TOPICO_LIVRE }, 'Outro (digitar)'));
      grupoLivre.hidden = selTopico.value !== TOPICO_LIVRE;
    };
    selDisciplina.addEventListener('change', preencherTopicos);
    selTopico.addEventListener('change', () => { grupoLivre.hidden = selTopico.value !== TOPICO_LIVRE; if (!grupoLivre.hidden) livre.focus(); });
    preencherTopicos();
    linhas.push(h('div', { class: 'duas-colunas' }, rotulado('Disciplina', selDisciplina), rotulado('Tópico', selTopico)));
  }
  linhas.push(grupoLivre, erro);

  function valor() {
    const usaLivre = !selTopico || selTopico.value === TOPICO_LIVRE;
    const topico = (usaLivre ? livre.value : selTopico.value).trim();
    if (!topico) {
      erro.textContent = 'Escolha ou digite um tópico primeiro.';
      erro.hidden = false;
      livre.setAttribute('aria-invalid', 'true');
      livre.focus();
      return null;
    }
    return { disciplina: selDisciplina?.value ?? '', topico };
  }
  return { elemento: h('div', {}, linhas), valor };
}

function assunto({ disciplina, topico }) {
  return disciplina ? `"${topico}" (${disciplina})` : `"${topico}"`;
}

function segmentado(nome, legenda, opcoes) {
  const grupo = h('fieldset', { class: 'segmentado' }, h('legend', {}, legenda),
    opcoes.map((opcao, indice) => h('label', {}, h('input', { type: 'radio', name: nome, value: opcao, checked: indice === 0 }), h('span', {}, opcao))));
  return { elemento: grupo, valor: () => grupo.querySelector('input:checked').value };
}

function faixa(id, rotulo, minimo, maximo, inicial, passo = 1) {
  const saida = h('output', { class: 'valor', for: id }, String(inicial));
  const entrada = h('input', { id, type: 'range', min: minimo, max: maximo, step: passo, value: inicial });
  entrada.addEventListener('input', () => { saida.textContent = entrada.value; });
  return { elemento: h('div', { class: 'grupo-campo' }, h('label', { class: 'rotulo-campo', for: id }, `${rotulo}: `, saida), entrada), valor: () => Number(entrada.value) };
}

function modoDuvidas({ redesenhar }) {
  const conversa = criarConversa('duvidas', 'Digite sua dúvida...');
  const exemplos = temMensagens('duvidas') ? null : h('div', {},
    h('p', { class: 'nota' }, 'Experimente uma destas:'),
    h('div', { class: 'exemplos espaco-topo' }, EXEMPLOS_DUVIDAS.map((texto) => botaoPedido(texto, { icone: 'mensagem', onclick: (e) => { e.currentTarget.closest('.exemplos')?.parentElement?.remove(); conversa.pedir(texto); } }))));
  return [topo('duvidas', 'Dúvidas', 'Pergunte sobre o conteúdo ou o edital. A resposta cita o material.', redesenhar), exemplos, conversa.elemento];
}

function modoPlano({ edital, redesenhar }) {
  const conversa = criarConversa('plano', 'Ajuste o plano...');
  const horas = faixa('horas', 'Horas por dia', 1, 10, 3);
  const dias = faixa('dias', 'Dias por semana', 1, 7, 5);
  const nomes = (edital?.disciplinas ?? []).map((d) => d.nome);
  const foco = nomes.length ? h('fieldset', { class: 'segmentado chip-check' }, h('legend', {}, 'Dar mais peso a (opcional)'),
    h('div', { class: 'chips' }, nomes.map((nome) => h('label', {}, h('input', { type: 'checkbox', value: nome }), nome)))) : null;
  const gerar = () => {
    const escolhidos = foco ? [...foco.querySelectorAll('input:checked')].map((c) => c.value) : [];
    const pedidoFoco = escolhidos.length ? ` Dê mais peso a: ${escolhidos.join(', ')}.` : '';
    conversa.pedir(`Monte um plano de estudos semanal até a data da minha prova, com ${horas.valor()} horas por dia e ${dias.valor()} dias por semana, distribuindo as disciplinas do meu edital.${pedidoFoco}`);
  };
  const painel = h('section', { class: 'cartao' },
    h('div', { class: 'duas-colunas' }, horas.elemento, dias.elemento), foco,
    h('div', { class: 'fila espaco-topo' },
      botaoPedido('Gerar plano', { icone: 'brilho', variante: 'primario', onclick: gerar }),
      botaoPedido('Revisões de hoje', { icone: 'repetir', onclick: () => conversa.pedir('Quais revisões eu tenho para hoje?') }),
      botao('Exportar agenda', { icone: 'calendario', onclick: () => emBreve('Exportar para agenda') })));
  return [topo('plano', 'Plano de estudos', 'Um cronograma até a prova, pesando as disciplinas do edital.', redesenhar), painel, conversa.elemento];
}

function modoResumos({ edital, redesenhar }) {
  const conversa = criarConversa('resumos', 'Aprofundar ou simplificar...');
  const seletor = seletorTopico(edital, 'resumos');
  const formato = segmentado('formatoResumo', 'Formato', ['Resumo corrido', 'Tópicos-chave', 'Mapa mental']);
  const gerar = () => {
    const escolha = seletor.valor();
    if (!escolha) return;
    if (formato.valor() === 'Mapa mental') { emBreve('Mapa mental'); return; }
    const estilo = formato.valor() === 'Tópicos-chave' ? 'em tópicos curtos' : 'em texto corrido';
    conversa.pedir(`Faça um resumo ${estilo} sobre ${assunto(escolha)} usando só o meu material, citando arquivo e página. Se o material não tiver o conteúdo, diga isso.`);
  };
  const painel = h('section', { class: 'cartao' }, seletor.elemento, formato.elemento,
    h('div', { class: 'fila' },
      botaoPedido('Gerar resumo', { icone: 'brilho', variante: 'primario', onclick: gerar }),
      botao('Virar flashcards', { icone: 'cartoes', onclick: () => emBreve('Flashcards') }),
      botao('Baixar PDF', { icone: 'baixar', onclick: () => emBreve('Baixar resumo em PDF') })));
  return [topo('resumos', 'Resumos', 'Resumo de um tópico do edital a partir do seu material.', redesenhar), painel, conversa.elemento];
}

function abaQuestao(edital, conversa) {
  const seletor = seletorTopico(edital, 'questoes');
  const tipo = segmentado('tipoQuestao', 'Tipo', ['Múltipla escolha', 'Certo ou errado']);
  const gerar = () => {
    const escolha = seletor.valor();
    if (!escolha) return;
    const formato = tipo.valor() === 'Múltipla escolha' ? 'de múltipla escolha' : 'de certo ou errado';
    conversa.pedir(`Gere uma questão ${formato} no estilo da banca sobre ${assunto(escolha)}, baseada no meu material e citando arquivo e página. Não mostre o gabarito antes da minha resposta.`);
  };
  return h('div', {}, seletor.elemento, tipo.elemento,
    h('div', { class: 'fila' },
      botaoPedido('Gerar questão', { icone: 'questoes', variante: 'primario', onclick: gerar }),
      botaoPedido('Meu desempenho', { icone: 'grafico', onclick: () => conversa.pedir('Mostre meu desempenho por tópico.') })),
    h('p', { class: 'nota' }, "Responda na caixa abaixo (ex.: 'Minha resposta é B') para corrigir e registrar."));
}

function abaSimulado(edital) {
  const quantidade = faixa('quantidade', 'Número de questões', 10, 120, 30, 10);
  const tempo = faixa('tempo', 'Tempo (minutos)', 30, 300, 90, 30);
  return h('div', {}, h('p', {}, h('span', { class: 'selo', 'data-sem-margem': true }, 'em breve')),
    h('div', { class: 'duas-colunas' }, quantidade.elemento, tempo.elemento),
    h('p', { class: 'nota' }, `Disciplinas: ${(edital?.disciplinas ?? []).map((d) => d.nome).join(', ') || 'todas'}`),
    h('div', { class: 'fila espaco-topo' }, botao('Começar simulado', { icone: 'cronometro', variante: 'primario', onclick: () => emBreve('Simulado cronometrado') })));
}

function modoQuestoes({ edital, redesenhar }) {
  const conversa = criarConversa('questoes', 'Sua resposta ou pedido...');
  const paineis = { questao: abaQuestao(edital, conversa), simulado: abaSimulado(edital) };
  const abas = h('div', { class: 'abas', role: 'tablist', 'aria-label': 'Tipo de treino' });
  const area = h('div', { role: 'tabpanel' });
  const selecionar = (nome) => {
    abas.querySelectorAll('button').forEach((b) => { const ativo = b.dataset.aba === nome; b.setAttribute('aria-selected', String(ativo)); b.tabIndex = ativo ? 0 : -1; });
    area.replaceChildren(paineis[nome]);
  };
  [['questao', 'Questão avulsa'], ['simulado', 'Simulado']].forEach(([nome, rotulo]) => {
    abas.append(h('button', { type: 'button', role: 'tab', 'data-aba': nome, onclick: () => selecionar(nome),
      onkeydown: (e) => { if (['ArrowLeft', 'ArrowRight'].includes(e.key)) { const outro = nome === 'questao' ? 'simulado' : 'questao'; selecionar(outro); abas.querySelector(`[data-aba="${outro}"]`).focus(); } } }, rotulo));
  });
  selecionar('questao');
  return [topo('questoes', 'Questões e simulado', 'Questões no estilo da banca, corrigidas e registradas no seu desempenho.', redesenhar),
    h('section', { class: 'cartao' }, abas, area), conversa.elemento];
}

export const MODOS = {
  duvidas: { icone: 'mensagem', nome: 'Dúvidas', montar: modoDuvidas },
  plano: { icone: 'calendario', nome: 'Plano de estudos', montar: modoPlano },
  resumos: { icone: 'documento', nome: 'Resumos', montar: modoResumos },
  questoes: { icone: 'questoes', nome: 'Questões e simulado', montar: modoQuestoes },
};
