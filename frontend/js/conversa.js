// Uma conversa por modo, guardada no navegador (localStorage) por usuário: recarregar não apaga.

import { chamar, TIMEOUT_CHAT_MS } from './api.js';
import { escolherBase, resumoBase } from './base.js';
import { botao, h, icone } from './dom.js';
import { avisar, emBreve, usuarioAtual } from './estado.js';
import { markdownParaHtml } from './markdown.js';

const LIMITE_MENSAGENS = 200;

function chave() {
  return `meuEdital:conversas:${usuarioAtual()}`;
}

function novoFio() {
  // base: null até o estudante escolher os materiais desta conversa.
  return { id: crypto.randomUUID(), mensagens: [], aprovacao: null, base: null };
}

function lerTodos() {
  try {
    const dados = JSON.parse(localStorage.getItem(chave()) ?? '{}');
    return dados && typeof dados === 'object' ? dados : {};
  } catch {
    return {};
  }
}

function lerFio(modo) {
  const fio = lerTodos()[modo];
  return fio && Array.isArray(fio.mensagens) ? fio : novoFio();
}

function gravarFio(modo, fio) {
  const mensagens = fio.mensagens.slice(-LIMITE_MENSAGENS);
  try {
    localStorage.setItem(chave(), JSON.stringify({ ...lerTodos(), [modo]: { ...fio, mensagens } }));
  } catch {
    avisar('Não consegui guardar a conversa neste navegador.', 'alerta');
  }
}

export function temMensagens(modo) {
  return lerFio(modo).mensagens.length > 0;
}

export function reiniciarConversa(modo) {
  gravarFio(modo, novoFio());
}

function etiquetas(mensagem) {
  const itens = [
    ...(mensagem.ferramentas ?? []).map((nome) => h('span', { class: 'etiqueta' }, `Ferramenta · ${nome}`)),
    ...(mensagem.agentes ?? []).map((nome) => h('span', { class: 'etiqueta' }, `Agente · ${nome}`)),
  ];
  if (mensagem.bloqueio) itens.push(h('span', { class: 'etiqueta bloqueio' }, `Bloqueado · ${mensagem.bloqueio}`));
  return itens.length ? h('div', { class: 'etiquetas' }, itens) : null;
}

async function copiar(texto) {
  try {
    await navigator.clipboard.writeText(texto);
    avisar('Resposta copiada.', 'certo');
  } catch {
    avisar('Não consegui copiar. Selecione o texto e copie à mão.', 'alerta');
  }
}

function retorno(mensagem) {
  return h(
    'div',
    { class: 'retorno' },
    botao('Útil', { icone: 'util', variante: 'discreto', onclick: () => emBreve('Avaliar resposta') }),
    botao('Não útil', { icone: 'naoUtil', variante: 'discreto', onclick: () => emBreve('Avaliar resposta') }),
    botao('Copiar', { icone: 'copiar', variante: 'discreto', onclick: () => copiar(mensagem.texto) }),
    botao('Regenerar', { icone: 'refazer', variante: 'discreto', onclick: () => emBreve('Regenerar') }),
  );
}

function elementoMensagem(mensagem) {
  const ehEstudante = mensagem.papel === 'user';
  const corpo = h('div', { class: 'msg-corpo' });
  if (ehEstudante) {
    corpo.append(h('p', {}, mensagem.texto));
  } else {
    const texto = h('div');
    texto.innerHTML = markdownParaHtml(mensagem.texto); // markdownParaHtml escapa todo HTML de entrada
    corpo.append(texto, etiquetas(mensagem) ?? '', retorno(mensagem));
  }
  return h(
    'article',
    { class: `msg ${ehEstudante ? 'estudante' : 'assistente'}`, 'aria-label': ehEstudante ? 'Você' : 'Assistente' },
    h('div', { class: 'avatar' }, icone(ehEstudante ? 'pessoa' : 'livro')),
    corpo,
  );
}

/**
 * Monta lista de mensagens + caixa de envio para um modo.
 * @returns {{elemento: HTMLElement, pedir: (texto: string) => Promise<void>, ocupado: () => boolean}}
 */
export function criarConversa(modo, dica) {
  let fio = lerFio(modo);
  let enviando = false;
  const lista = h('div', { class: 'conversa', 'aria-live': 'polite' });
  const barraBase = h('div', { class: 'barra-base' });
  const areaAprovacao = h('div');
  const pensando = h('div', { class: 'pensando', hidden: true }, h('span', { class: 'pontos', 'aria-hidden': 'true' }, h('i'), h('i'), h('i')), 'Pensando...');
  const campo = h('textarea', { rows: 1, placeholder: dica, 'aria-label': dica, maxlength: 4000 });
  const enviar = h('button', { class: 'botao primario icone-so', type: 'submit', 'aria-label': 'Enviar' }, icone('subir'));

  function desenharBase() {
    const escolhida = fio.base;
    barraBase.replaceChildren(
      icone('pasta'),
      h('span', {}, escolhida ? 'Base: ' : 'Base: ainda não escolhida', escolhida ? h('strong', {}, resumoBase(escolhida)) : null),
      botao(escolhida ? 'Trocar' : 'Escolher', { variante: 'discreto', onclick: trocarBase }),
    );
  }

  async function trocarBase() {
    if (enviando) return;
    const nova = await escolherBase(fio.base);
    if (!nova) return;
    fio = { ...fio, base: nova };
    gravarFio(modo, fio);
    desenharBase();
  }

  function corpoBase() {
    return fio.base ? { materiais: fio.base.materiais, usarEdital: fio.base.usarEdital } : {};
  }

  function desenhar() {
    desenharBase();
    lista.replaceChildren(...fio.mensagens.map(elementoMensagem));
    desenharAprovacao();
  }

  function desenharAprovacao() {
    const pendente = fio.aprovacao;
    if (!pendente) { areaAprovacao.replaceChildren(); return; }
    const nome = typeof pendente === 'object' && pendente?.ferramenta ? pendente.ferramenta : 'ação';
    areaAprovacao.replaceChildren(
      h('div', { class: 'aprovacao', role: 'alert' },
        h('p', {}, 'O assistente quer executar ', h('strong', {}, nome), '. Isso não pode ser desfeito. Você aprova?'),
        h('div', { class: 'fila' },
          botao('Aprovar', { icone: 'certo', variante: 'primario', onclick: () => responderAprovacao(true) }),
          botao('Recusar', { icone: 'fechar', onclick: () => responderAprovacao(false) }))),
    );
  }

  function definirEnviando(valor) {
    enviando = valor;
    pensando.hidden = !valor;
    campo.disabled = valor;
    enviar.disabled = valor;
    document.querySelectorAll('[data-pedido]').forEach((b) => { b.disabled = valor; });
  }

  function registrar(dados) {
    fio = {
      ...fio,
      aprovacao: dados.aprovacaoPendente ?? null,
      mensagens: [...fio.mensagens, {
        papel: 'assistant', texto: dados.texto ?? '', ferramentas: dados.ferramentas ?? [],
        agentes: dados.agentes ?? [], bloqueio: dados.bloqueio ?? null,
      }],
    };
    gravarFio(modo, fio);
  }

  async function aguardar(caminho, corpo) {
    definirEnviando(true);
    pensando.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    const resultado = await chamar('POST', caminho, { json: corpo, timeout: TIMEOUT_CHAT_MS });
    definirEnviando(false);
    if (resultado.ok) registrar(resultado.dados);
    else avisar(resultado.erro, 'alerta');
    desenhar();
    lista.lastElementChild?.scrollIntoView({ block: 'start', behavior: 'smooth' });
    campo.focus();
  }

  async function pedir(texto) {
    const limpo = texto.trim();
    if (!limpo || enviando) return;
    if (!fio.base) {
      // Primeiro pedido da conversa: o estudante escolhe a base antes de qualquer resposta.
      const base = await escolherBase(null, 'Usar e enviar');
      if (!base) return false;
      fio = { ...fio, base };
    }
    fio = { ...fio, aprovacao: null, mensagens: [...fio.mensagens, { papel: 'user', texto: limpo }] };
    gravarFio(modo, fio);
    desenhar(); // a mensagem do estudante aparece na hora, antes da resposta
    await aguardar('/chat', { conversaId: fio.id, mensagem: limpo, ...corpoBase() });
  }

  function responderAprovacao(aprovado) {
    fio = { ...fio, aprovacao: null };
    gravarFio(modo, fio);
    desenharAprovacao();
    return aguardar('/aprovar', { conversaId: fio.id, aprovado, ...corpoBase() });
  }

  campo.addEventListener('input', () => {
    campo.style.height = 'auto';
    campo.style.height = `${campo.scrollHeight}px`;
  });
  campo.addEventListener('keydown', (evento) => {
    if (evento.key === 'Enter' && !evento.shiftKey && !evento.isComposing) {
      evento.preventDefault();
      formulario.requestSubmit();
    }
  });
  const formulario = h('form', {
    onsubmit: (evento) => {
      evento.preventDefault();
      const texto = campo.value;
      campo.value = '';
      campo.style.height = 'auto';
      pedir(texto).then((enviado) => {
        if (enviado === false) campo.value = texto; // cancelou a escolha da base: devolve o texto
      });
    },
  }, campo, enviar);

  desenhar();
  const elemento = h('section', { class: 'area-conversa', 'aria-label': 'Conversa' }, barraBase, lista, areaAprovacao, pensando,
    h('div', { class: 'compositor' }, formulario, h('p', { class: 'dica' }, 'Enter envia · Shift+Enter quebra linha')));
  return { elemento, pedir, ocupado: () => enviando };
}
