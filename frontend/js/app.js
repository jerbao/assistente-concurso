// Entrada: barra lateral, rotas por hash (#/duvidas) e estado do edital.

import { chamar } from './api.js';
import { alerta, h, icone } from './dom.js';
import { definirUsuario, usuarioAtual } from './estado.js';
import { telaMateriais } from './materiais.js';
import { MODOS } from './modos.js';

const TELA_INICIAL = 'materiais';
const conteudo = document.getElementById('conteudo');
const lateral = document.getElementById('lateral');
const veu = document.getElementById('veu');
const abrirMenu = document.getElementById('abrirMenu');
let edital = null;
let erroEdital = '';

function telaAtual() {
  const tela = location.hash.replace(/^#\/?/, '');
  return tela === TELA_INICIAL || tela in MODOS ? tela : TELA_INICIAL;
}

function diasAte(iso) {
  const [ano, mes, dia] = iso.split('-').map(Number);
  const hoje = new Date();
  const inicioHoje = Date.UTC(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
  return Math.round((Date.UTC(ano, mes - 1, dia) - inicioHoje) / 86_400_000);
}

function desenharStatus() {
  const caixa = document.getElementById('statusEdital');
  caixa.className = `status-edital${edital ? '' : ' vazio'}`;
  if (erroEdital) {
    caixa.replaceChildren(alerta('erro', erroEdital));
    return;
  }
  if (!edital) {
    caixa.replaceChildren('Nenhum edital ainda. Comece em ', h('a', { href: '#/materiais' }, 'Materiais'), '.');
    return;
  }
  const prazo = edital.dataProva
    ? h('div', { class: 'prazo' }, h('b', {}, String(diasAte(edital.dataProva))), h('span', {}, 'dias para a prova'))
    : h('div', { class: 'prazo' }, h('span', {}, 'sem data da prova'));
  caixa.replaceChildren(h('div', { class: 'cargo' }, edital.cargo), h('div', { class: 'banca' }, edital.banca), prazo);
}

function itemNav(tela, nomeIcone, nome) {
  const atual = telaAtual() === tela;
  return h('li', {}, h('a', { href: `#/${tela}`, 'aria-current': atual ? 'page' : null }, icone(nomeIcone), h('span', {}, nome)));
}

function desenharNav() {
  document.getElementById('nav').replaceChildren(
    itemNav(TELA_INICIAL, 'pasta', 'Materiais'),
    h('li', { class: 'grupo', 'aria-hidden': 'true' }, 'Estudar'),
    ...Object.entries(MODOS).map(([tela, modo]) => itemNav(tela, modo.icone, modo.nome)),
  );
}

function fecharMenu() {
  lateral.classList.remove('aberta');
  veu.hidden = true;
  abrirMenu.setAttribute('aria-expanded', 'false');
}

function desenharTela({ focar = false } = {}) {
  const tela = telaAtual();
  desenharNav();
  const contexto = { edital, redesenhar: () => desenharTela(), aoSalvarEdital: () => carregarEdital().then(() => desenharTela()) };
  const filhos = tela === TELA_INICIAL ? [telaMateriais(contexto)] : MODOS[tela].montar(contexto);
  conteudo.replaceChildren(...filhos.filter(Boolean));
  document.title = `${tela === TELA_INICIAL ? 'Materiais' : MODOS[tela].nome} · Meu Edital`;
  if (focar) document.getElementById('tituloTela')?.focus?.();
}

async function carregarEdital() {
  const resultado = await chamar('GET', '/edital');
  edital = resultado.ok ? resultado.dados : null;
  erroEdital = resultado.ok ? '' : resultado.erro;
  desenharStatus();
}

function iniciar() {
  abrirMenu.append(icone('menu'));
  abrirMenu.addEventListener('click', () => {
    const abrir = !lateral.classList.contains('aberta');
    lateral.classList.toggle('aberta', abrir);
    veu.hidden = !abrir;
    abrirMenu.setAttribute('aria-expanded', String(abrir));
    if (abrir) lateral.querySelector('a')?.focus();
  });
  veu.addEventListener('click', fecharMenu);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') fecharMenu(); });

  const campoUsuario = document.getElementById('usuarioId');
  campoUsuario.value = usuarioAtual();
  campoUsuario.addEventListener('change', async () => {
    definirUsuario(campoUsuario.value);
    campoUsuario.value = usuarioAtual();
    await carregarEdital();
    desenharTela();
  });

  window.addEventListener('hashchange', () => { fecharMenu(); desenharTela({ focar: true }); window.scrollTo(0, 0); });
  desenharTela();
  carregarEdital().then(() => desenharTela());
}

iniciar();
