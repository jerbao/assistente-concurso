// Montagem de elementos sem innerHTML: todo texto vira nó de texto, então nada vindo da API vira HTML.

const ICONES = {
  pasta: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  mensagem: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  calendario: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  documento: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
  questoes: '<path d="m3 17 2 2 4-4M3 7l2 2 4-4M13 6h8M13 12h8M13 18h8"/>',
  mais: '<path d="M12 5v14M5 12h14"/>',
  enviar: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  baixar: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  brilho: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 3v4M17 5h4"/>',
  certo: '<path d="M20 6 9 17l-5-5"/>',
  fechar: '<path d="M18 6 6 18M6 6l12 12"/>',
  util: '<path d="M7 10v12M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>',
  naoUtil: '<path d="M17 14V2M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/>',
  copiar: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  refazer: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  subir: '<path d="M12 19V5M5 12l7-7 7 7"/>',
  grafico: '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>',
  relogio: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  repetir: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  cartoes: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  alerta: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  pessoa: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  livro: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5z"/><path d="M6.5 17A2.5 2.5 0 0 0 4 19.5 2.5 2.5 0 0 0 6.5 22H20v-5"/>',
  editar: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  ler: '<path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2M7 12h10"/>',
  cronometro: '<circle cx="12" cy="14" r="8"/><path d="M12 10v4l2 2M10 2h4"/>',
};

/** Ícone SVG decorativo (aria-hidden): o rótulo vem sempre do texto do botão ou de aria-label. */
export function icone(nome) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'ic');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML = ICONES[nome] ?? ICONES.info; // constante local, nunca dado externo
  return svg;
}

/** h('button', {class: 'botao', onclick: f}, 'Texto') */
export function h(tag, atributos = {}, ...filhos) {
  const elemento = document.createElement(tag);
  for (const [chave, valor] of Object.entries(atributos)) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (chave.startsWith('on') && typeof valor === 'function') {
      elemento.addEventListener(chave.slice(2), valor);
    } else if (chave === 'class') {
      elemento.className = valor;
    } else if (chave === 'value') {
      elemento.value = valor;
    } else {
      elemento.setAttribute(chave, valor === true ? '' : String(valor));
    }
  }
  for (const filho of filhos.flat(Infinity)) {
    if (filho === null || filho === undefined || filho === false) continue;
    elemento.append(filho instanceof Node ? filho : document.createTextNode(String(filho)));
  }
  return elemento;
}

/** Botão padrão com ícone opcional. variante: '', 'primario', 'discreto'. */
export function botao(texto, { icone: nomeIcone, variante = '', onclick, tipo = 'button', ...resto } = {}) {
  return h(
    'button',
    { class: `botao ${variante}`.trim(), type: tipo, onclick, ...resto },
    nomeIcone ? icone(nomeIcone) : null,
    h('span', {}, texto),
  );
}

/** Marca o botão como ocupado (texto de progresso) e devolve função que restaura. */
export function ocupar(elemento, textoOcupado) {
  const rotulo = elemento.querySelector('span');
  const original = rotulo?.textContent;
  elemento.disabled = true;
  elemento.setAttribute('aria-busy', 'true');
  if (rotulo && textoOcupado) rotulo.textContent = textoOcupado;
  return () => {
    elemento.disabled = false;
    elemento.removeAttribute('aria-busy');
    if (rotulo && original !== undefined) rotulo.textContent = original;
  };
}

export function alerta(tipo, texto) {
  const nomes = { aviso: 'alerta', erro: 'alerta', ok: 'certo' };
  return h('div', { class: `alerta ${tipo}`, role: tipo === 'erro' ? 'alert' : null }, icone(nomes[tipo] ?? 'info'), h('div', {}, texto));
}

export function cabecalhoTela(sobre, titulo, texto, ...acoes) {
  return h(
    'header',
    { class: 'cabecalho' },
    h('div', {}, h('div', { class: 'sobre' }, sobre), h('h1', { id: 'tituloTela', tabindex: '-1' }, titulo), h('p', {}, texto)),
    acoes.length ? h('div', { class: 'fila' }, acoes) : null,
  );
}
