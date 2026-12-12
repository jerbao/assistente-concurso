// Tela Materiais: 1 edital (real), 2 conteúdo de estudo (real), 3 questões de exemplo (simulado).

import { chamar, enviarPdf } from './api.js';
import { seletorArquivos } from './arquivos.js';
import { botao, cabecalhoTela, h, icone, ocupar } from './dom.js';
import { cartaoEdital } from './edital.js';
import { avisar } from './estado.js';

function topoCartao(passo, titulo, texto, { feito = false, simulado = false } = {}) {
  const marca = h('span', { class: `passo${feito ? ' feito' : ''}`, role: 'img', 'aria-label': `Passo ${passo}${feito ? ', concluído' : ''}` },
    feito ? icone('certo') : String(passo));
  return h('div', { class: 'cartao-topo' }, marca,
    h('div', {}, h('h2', {}, titulo, simulado ? h('span', { class: 'selo' }, 'em breve') : null), h('p', {}, texto)));
}

function cartaoConteudo() {
  const topo = h('div');
  const listaArquivos = h('div');
  const seletor = seletorArquivos({ id: 'pdfConteudo', rotulo: 'PDFs de conteúdo' });
  const enviar = botao('Enviar conteúdo', { icone: 'enviar', variante: 'primario cheio' });

  async function atualizar() {
    const resultado = await chamar('GET', '/material');
    const arquivos = resultado.ok ? resultado.dados ?? [] : [];
    topo.replaceChildren(topoCartao(2, 'Conteúdo de estudo', 'Leis, apostilas e resumos em PDF. As respostas citam arquivo e página.', { feito: arquivos.length > 0 }));
    listaArquivos.replaceChildren(arquivos.length
      ? h('ul', { class: 'lista-arquivos', 'aria-label': 'Material enviado' }, arquivos.map((a) => h('li', {},
        h('span', {}, icone('documento'), a.arquivo), h('span', {}, `${a.trechos} trechos`))))
      : h('p', { class: 'nota' }, resultado.ok ? 'Nenhum material enviado ainda.' : resultado.erro));
  }

  enviar.addEventListener('click', async () => {
    const arquivos = seletor.arquivos();
    if (!arquivos.length) { seletor.erro('Escolha ao menos um PDF.'); return; }
    const restaurar = ocupar(enviar);
    const rotulo = enviar.querySelector('span');
    for (const [indice, arquivo] of arquivos.entries()) {
      rotulo.textContent = `Indexando ${indice + 1} de ${arquivos.length}...`;
      const resultado = await enviarPdf(arquivo, 'material');
      if (resultado.ok) avisar(`${arquivo.name}: ${resultado.dados.trechosIndexados} trechos indexados.`, 'certo');
      else avisar(`${arquivo.name}: ${resultado.erro}`, 'alerta');
    }
    restaurar();
    seletor.limpar();
    atualizar();
  });

  topo.append(topoCartao(2, 'Conteúdo de estudo', 'Leis, apostilas e resumos em PDF. As respostas citam arquivo e página.'));
  atualizar();
  return h('section', { class: 'cartao' }, topo, seletor.elemento, h('div', { class: 'espaco-topo' }, enviar), listaArquivos);
}

function cartaoQuestoes() {
  const seletor = seletorArquivos({ id: 'pdfQuestoes', rotulo: 'PDFs de provas' });
  const enviar = botao('Enviar questões', { icone: 'enviar', variante: 'cheio' });
  enviar.addEventListener('click', () => {
    if (!seletor.arquivos().length) { seletor.erro('Escolha ao menos um PDF.'); return; }
    avisar('Banco de questões: em breve. Os arquivos não foram guardados.', 'relogio');
    seletor.limpar();
  });
  return h('section', { class: 'cartao' },
    topoCartao(3, 'Questões de exemplo', 'Provas anteriores da banca para o banco de questões e para imitar o estilo.', { simulado: true }),
    seletor.elemento, h('div', { class: 'espaco-topo' }, enviar));
}

/** @param {{edital: object|null, aoSalvarEdital: () => void}} contexto */
export function telaMateriais({ edital, aoSalvarEdital }) {
  const edicao = h('section', { class: 'cartao' },
    topoCartao(1, 'Edital', 'O PDF do edital vira disciplinas, tópicos e data da prova. Você confere antes de salvar.', { feito: Boolean(edital) }),
    cartaoEdital({ edital, aoSalvar: aoSalvarEdital }));
  return h('div', {},
    cabecalhoTela('Começar', 'Materiais', 'Suba o que você vai estudar. Os modos de estudo usam só o que estiver aqui.'),
    h('div', { class: 'grade-materiais' }, edicao, h('div', {}, cartaoConteudo(), cartaoQuestoes())));
}
