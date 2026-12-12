// Área de soltar/escolher PDFs, com lista do que foi escolhido e erro junto ao campo.

import { h, icone } from './dom.js';

const LIMITE_BYTES = 10 * 1024 * 1024;

/**
 * @param {{id: string, rotulo: string, multiplo?: boolean}} opcoes
 * @returns {{elemento: HTMLElement, arquivos: () => File[], erro: (texto: string) => void, limpar: () => void}}
 */
export function seletorArquivos({ id, rotulo, multiplo = true }) {
  const entrada = h('input', { id, type: 'file', accept: 'application/pdf,.pdf', multiple: multiplo });
  const lista = h('ul', { class: 'escolhidos' });
  const mensagem = h('p', { class: 'erro-campo', id: `${id}-erro`, hidden: true });
  let escolhidos = [];

  function erro(texto) {
    mensagem.textContent = texto;
    mensagem.hidden = !texto;
    entrada.setAttribute('aria-invalid', texto ? 'true' : 'false');
  }

  function aceitar(arquivos) {
    const pdfs = [...arquivos].filter((a) => a.name.toLowerCase().endsWith('.pdf'));
    const grandes = pdfs.filter((a) => a.size > LIMITE_BYTES);
    escolhidos = pdfs.filter((a) => a.size <= LIMITE_BYTES).slice(0, multiplo ? undefined : 1);
    lista.replaceChildren(...escolhidos.map((a) => h('li', {}, icone('documento'), a.name)));
    if (grandes.length) erro(`Acima de 10 MB, ignorado: ${grandes.map((a) => a.name).join(', ')}`);
    else if (pdfs.length < arquivos.length) erro('Só arquivos PDF.');
    else erro('');
  }

  entrada.addEventListener('change', () => aceitar(entrada.files));
  const area = h('label', { class: 'soltar', for: id, 'aria-describedby': `${id}-erro` },
    icone('enviar'),
    h('strong', {}, multiplo ? 'Escolha ou solte os PDFs' : 'Escolha ou solte o PDF'),
    h('span', {}, 'Até 10 MB por arquivo'),
    entrada);
  area.addEventListener('dragover', (e) => { e.preventDefault(); area.classList.add('arrastando'); });
  area.addEventListener('dragleave', () => area.classList.remove('arrastando'));
  area.addEventListener('drop', (e) => { e.preventDefault(); area.classList.remove('arrastando'); aceitar(e.dataTransfer.files); });

  return {
    elemento: h('div', {}, h('span', { class: 'rotulo-campo' }, rotulo), area, mensagem, lista),
    arquivos: () => escolhidos,
    erro,
    limpar: () => { escolhidos = []; entrada.value = ''; lista.replaceChildren(); erro(''); },
  };
}
