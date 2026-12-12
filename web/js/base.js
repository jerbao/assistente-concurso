// Base de cada conversa: quais materiais e se o edital entram. Escolhida antes do primeiro pedido.

import { chamar } from './api.js';
import { botao, h, icone } from './dom.js';
import { avisar } from './estado.js';

/**
 * @typedef {{materiais: string[], usarEdital: boolean}} Base
 * @typedef {{edital: any | null, materiais: {arquivo: string, trechos: number}[]}} Opcoes
 */

/** @returns {Promise<Opcoes>} */
export async function carregarOpcoes() {
  const [edital, materiais] = await Promise.all([chamar('GET', '/edital'), chamar('GET', '/material')]);
  if (!edital.ok || !materiais.ok) avisar('Não consegui carregar todos os materiais.', 'alerta');
  return { edital: edital.ok ? edital.dados : null, materiais: materiais.ok ? materiais.dados ?? [] : [] };
}

/** Texto curto da base, para a barra acima da conversa. */
export function resumoBase(base) {
  const partes = [];
  if (base.usarEdital) partes.push('edital');
  const total = base.materiais.length;
  if (total === 1) partes.push(base.materiais[0]);
  else if (total > 1) partes.push(`${total} materiais`);
  return partes.length ? partes.join(' + ') : 'sem material (respostas gerais)';
}

function opcao(nome, valor, marcado, titulo, detalhe) {
  return h(
    'label',
    { class: 'opcao-base' },
    h('input', { type: 'checkbox', name: nome, value: valor, checked: marcado }),
    h('span', { class: 'opcao-texto' }, h('strong', {}, titulo), detalhe ? h('small', {}, detalhe) : null),
  );
}

function descreverEdital(edital) {
  const prova = edital.dataProva ? ` · prova ${edital.dataProva.split('-').reverse().join('/')}` : '';
  return `${edital.banca}${prova} · ${edital.disciplinas?.length ?? 0} disciplinas`;
}

/**
 * Abre o seletor. Sem base anterior, tudo vem marcado.
 * @param {Base | null} atual
 * @param {string} acao  rótulo do botão de confirmar
 * @returns {Promise<Base | null>} null = cancelou
 */
export async function escolherBase(atual, acao = 'Usar esta base') {
  const opcoes = await carregarOpcoes();
  const marcadoMaterial = (arquivo) => (atual ? atual.materiais.includes(arquivo) : true);
  const grupoEdital = opcoes.edital
    ? opcao('edital', 'sim', atual ? atual.usarEdital : true, `Edital · ${opcoes.edital.cargo}`, descreverEdital(opcoes.edital))
    : h('p', { class: 'vazio-base' }, 'Nenhum edital cadastrado.');
  const grupoMateriais = opcoes.materiais.length
    ? opcoes.materiais.map((item) => opcao('material', item.arquivo, marcadoMaterial(item.arquivo), item.arquivo, `${item.trechos} trechos`))
    : [h('p', { class: 'vazio-base' }, 'Nenhum material enviado.')];
  const listaMateriais = h('div', { class: 'grupo-base' }, grupoMateriais);
  const todos = (marcar) => listaMateriais.querySelectorAll('input').forEach((caixa) => { caixa.checked = marcar; });
  const semNada = !opcoes.edital && !opcoes.materiais.length;

  const dialogo = h(
    'dialog',
    { class: 'dialogo-base', 'aria-labelledby': 'tituloBase' },
    h('form', { method: 'dialog' },
      h('header', {},
        h('h2', { id: 'tituloBase' }, icone('pasta'), 'Base desta conversa'),
        h('p', {}, 'O assistente só consulta o que estiver marcado.')),
      semNada ? h('div', { class: 'alerta aviso' }, icone('alerta'),
        h('div', {}, 'Você ainda não subiu nada. Envie em Materiais, ou continue sem base para respostas gerais, sem citação.')) : null,
      h('h3', {}, 'Edital'),
      h('div', { class: 'grupo-base' }, grupoEdital),
      h('div', { class: 'titulo-grupo' }, h('h3', {}, 'Materiais de estudo'),
        opcoes.materiais.length > 1 ? h('div', { class: 'fila' },
          botao('Todos', { variante: 'discreto', onclick: () => todos(true) }),
          botao('Nenhum', { variante: 'discreto', onclick: () => todos(false) })) : null),
      listaMateriais,
      h('footer', { class: 'fila' },
        botao('Cancelar', { tipo: 'submit', value: 'cancelar', formnovalidate: true }),
        botao(acao, { tipo: 'submit', value: 'ok', variante: 'primario', icone: 'certo' }))),
  );

  document.body.append(dialogo);
  dialogo.showModal();
  return new Promise((resolver) => {
    dialogo.addEventListener('close', () => {
      const confirmou = dialogo.returnValue === 'ok';
      const base = {
        usarEdital: Boolean(dialogo.querySelector('input[name="edital"]')?.checked),
        materiais: [...dialogo.querySelectorAll('input[name="material"]:checked')].map((caixa) => caixa.value),
      };
      dialogo.remove();
      resolver(confirmou ? base : null);
    });
  });
}
