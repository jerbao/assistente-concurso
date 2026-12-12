// Cartão do edital: PDF -> cargos -> disciplinas do cargo -> conferir e salvar. Ou cadastro à mão.

import { chamar, enviarPdf, TIMEOUT_EXTRACAO_MS } from './api.js';
import { alerta, botao, h, icone, ocupar } from './dom.js';
import { avisar } from './estado.js';
import { seletorArquivos } from './arquivos.js';

function formatarData(iso) {
  if (!iso) return 'sem data';
  const [ano, mes, dia] = iso.split('-');
  return `${dia}/${mes}/${ano}`;
}

function disciplinasEmTexto(disciplinas = []) {
  return disciplinas.map((d) => {
    const questoes = d.questoes != null ? ` (${d.questoes})` : '';
    const topicos = (d.topicos ?? []).join('; ');
    return topicos ? `${d.nome}${questoes}: ${topicos}` : `${d.nome}${questoes}`;
  }).join('\n');
}

function campo(rotulo, entrada, ajuda) {
  return h('div', { class: 'grupo-campo' }, h('label', { class: 'rotulo-campo', for: entrada.id }, rotulo), entrada, ajuda ? h('p', { class: 'dica' }, ajuda) : null);
}

/**
 * @param {{edital: object|null, aoSalvar: () => void}} contexto
 */
export function cartaoEdital({ edital, aoSalvar }) {
  let resumo = null;    // {banca, dataProva, cargos}
  let rascunho = null;  // {edital, avisos}
  const corpo = h('div');

  function salvo() {
    resumo = null;
    rascunho = null;
    avisar('Edital salvo.', 'certo');
    aoSalvar();
  }

  function blocoAtual() {
    if (!edital) return h('p', { class: 'nota' }, 'Nenhum edital cadastrado ainda.');
    return h('p', { class: 'nota' }, `Atual: ${edital.cargo} · ${edital.banca} · prova ${formatarData(edital.dataProva)}`);
  }

  function blocoLeitura() {
    const seletor = seletorArquivos({ id: 'pdfEdital', rotulo: 'PDF do edital', multiplo: false });
    const ler = botao('Ler edital', { icone: 'ler', variante: 'primario' });
    ler.addEventListener('click', async () => {
      const [arquivo] = seletor.arquivos();
      if (!arquivo) { seletor.erro('Escolha o PDF do edital primeiro.'); return; }
      const restaurar = ocupar(ler, 'Lendo o edital...');
      const resultado = await enviarPdf(arquivo, 'edital');
      restaurar();
      if (!resultado.ok) { avisar(resultado.erro, 'alerta'); return; }
      resumo = resultado.dados.resumo;
      rascunho = null;
      desenhar();
    });
    return h('div', {}, seletor.elemento, h('div', { class: 'fila espaco-topo' }, ler));
  }

  function blocoCargo() {
    if (!resumo) return null;
    const cargos = resumo.cargos ?? [];
    const selecao = h('select', { id: 'cargoEdital', class: 'campo' }, cargos.map((c) => h('option', { value: c }, c)));
    const extrair = botao('Extrair disciplinas', { icone: 'brilho', variante: 'primario' });
    extrair.addEventListener('click', async () => {
      const restaurar = ocupar(extrair, 'Extraindo...');
      const resultado = await chamar('POST', '/edital/extrair', { json: { cargo: selecao.value }, timeout: TIMEOUT_EXTRACAO_MS });
      restaurar();
      if (!resultado.ok) { avisar(resultado.erro, 'alerta'); return; }
      rascunho = resultado.dados;
      desenhar();
    });
    return h('div', { class: 'cartao suave espaco-topo' },
      h('p', { class: 'linha-info' }, `Banca: ${resumo.banca ?? '?'} · Prova: ${formatarData(resumo.dataProva)}`),
      cargos.length ? campo('Cargo', selecao) : alerta('aviso', 'Não encontrei cargos no PDF. Use o cadastro à mão abaixo.'),
      cargos.length ? h('div', { class: 'fila' }, extrair) : null);
  }

  function blocoRevisao() {
    if (!rascunho) return null;
    const dados = rascunho.edital;
    const confirmar = botao('Confirmar e salvar', { icone: 'certo', variante: 'primario' });
    confirmar.addEventListener('click', async () => {
      const restaurar = ocupar(confirmar, 'Salvando...');
      const resultado = await chamar('POST', '/edital/confirmar', { json: dados });
      restaurar();
      if (resultado.ok) salvo(); else avisar(resultado.erro, 'alerta');
    });
    return h('div', { class: 'espaco-topo' },
      h('h2', {}, `${dados.cargo} · ${dados.banca}`),
      h('p', { class: 'nota' }, `Prova: ${formatarData(dados.dataProva)}`),
      (rascunho.avisos ?? []).map((texto) => alerta('aviso', texto)),
      h('ul', { class: 'disciplinas' }, dados.disciplinas.map((d) => h('li', {},
        h('span', {}, d.nome),
        h('span', {}, `${d.questoes ? `${d.questoes} questões · ` : ''}${d.topicos.length} tópicos`)))),
      h('div', { class: 'fila' }, confirmar),
      h('p', { class: 'nota' }, 'Algo errado? Corrija em "Cadastrar ou corrigir à mão".'));
  }

  function blocoManual() {
    const base = rascunho?.edital ?? edital ?? {};
    const banca = h('input', { id: 'manualBanca', class: 'campo', required: true, maxlength: 200, value: base.banca ?? '' });
    const cargo = h('input', { id: 'manualCargo', class: 'campo', required: true, maxlength: 300, value: base.cargo ?? '' });
    const data = h('input', { id: 'manualData', class: 'campo', type: 'date', value: base.dataProva ?? '' });
    const disciplinas = h('textarea', { id: 'manualDisciplinas', class: 'campo', rows: 7, required: true, maxlength: 50000 });
    disciplinas.value = disciplinasEmTexto(base.disciplinas);
    const salvar = botao('Salvar edital', { icone: 'certo', variante: 'primario', tipo: 'submit' });
    const formulario = h('form', {
      onsubmit: async (evento) => {
        evento.preventDefault();
        const restaurar = ocupar(salvar, 'Salvando...');
        const resultado = await chamar('POST', '/edital/manual', {
          json: { banca: banca.value.trim(), cargo: cargo.value.trim(), dataProva: data.value || null, disciplinas: disciplinas.value },
        });
        restaurar();
        if (resultado.ok) salvo(); else avisar(resultado.erro, 'alerta');
      },
    },
    h('div', { class: 'duas-colunas' }, campo('Banca', banca), campo('Cargo', cargo)),
    campo('Data da prova', data),
    campo('Disciplinas', disciplinas, 'Uma por linha: Nome (questões): tópico 1; tópico 2'),
    salvar);
    return h('details', { class: 'recolhido' }, h('summary', {}, icone('editar'), 'Cadastrar ou corrigir à mão'), formulario);
  }

  function desenhar() {
    corpo.replaceChildren(blocoAtual(), blocoLeitura(), blocoCargo() ?? '', blocoRevisao() ?? '', blocoManual());
  }

  desenhar();
  return corpo;
}
