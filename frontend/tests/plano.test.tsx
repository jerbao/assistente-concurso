import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { CalendarioMes } from '../src/modules/plano/CalendarioMes';
import { DiaDetalhado } from '../src/modules/plano/DiaDetalhado';
import { PreferenciasPlano } from '../src/modules/plano/PreferenciasPlano';
import {
  formatarMinutos,
  hojeIso,
  linhaDoTempo,
  linkDaAcao,
  relogio,
  rotuloDia,
  semanasDoMes,
  situacaoDoDia,
  somarMeses,
} from '../src/modules/plano/plano';
import { apagarResumo, guardarResumo, lerResumos, MAXIMO_GUARDADOS, resumoEmTexto } from '../src/modules/resumos/resumos';
import type { AssuntoPlano, BlocoPlano, DiaPlano, Resumo } from '../src/shared/api/tipos';
import { baseDoPedido, lerPedidoDoPlano } from '../src/shared/lib/pedidoDoPlano';

const assunto: AssuntoPlano = {
  id: 'a1',
  nome: 'YOLO',
  meta: 'explicar a regressão única',
  dificil: false,
  foco: false,
  adiar: false,
  pesoEdital: 0,
  fixado: false,
  prioridade: 'alta',
  pontuacao: 80,
  motivos: ['acertou 1 de 5 nas questões'],
  fontes: [{ arquivo: 'aula07.pdf', paginaInicio: 18, paginaFim: 21 }],
};

function bloco(id: string, tipo: BlocoPlano['tipo'], minutos: number, extra: Partial<BlocoPlano> = {}): BlocoPlano {
  return {
    id,
    tipo,
    minutos,
    assuntoId: 'a1',
    assunto: 'YOLO',
    duracao: null,
    prioridade: null,
    objetivo: '',
    motivo: '',
    acao: null,
    feito: false,
    avaliacao: null,
    ...extra,
  };
}

function diaDe(data: string, extra: Partial<DiaPlano> = {}): DiaPlano {
  return { data, foco: '', totalMinutos: 0, folga: false, blocos: [], ...extra };
}

const dia: DiaPlano = {
  data: '2027-03-01',
  foco: 'YOLO',
  totalMinutos: 85,
  folga: false,
  blocos: [
    bloco('t', 'teoria', 50, {
      duracao: 'longo',
      prioridade: 'alta',
      objetivo: 'Leia aula07.pdf, p. 18 a 21. Meta: explicar a regressão única.',
      motivo: 'acertou 1 de 5 nas questões',
      acao: { tipo: 'duvida', assunto: 'YOLO', quantidade: 0, dificuldade: null },
    }),
    bloco('p', 'pausa', 10, { assuntoId: null, assunto: '' }),
    bloco('q', 'questoes', 25, {
      acao: { tipo: 'questoes', assunto: 'YOLO', quantidade: 8, dificuldade: 'medio' },
    }),
  ],
};

function resumo(id: string): Resumo {
  return {
    id,
    assunto: 'gradiente',
    estilo: 'topicos',
    titulo: `Resumo ${id}`,
    criadoEm: '2027-03-01T10:00:00+00:00',
    secoes: [{ titulo: 'BPTT', conteudo: '- multiplica Jacobianos', fontes: [{ arquivo: 'aula08.pdf', pagina: 23 }] }],
  };
}

describe('plano diário: cálculos', () => {
  it('formata minutos, relógio e dias sem depender do fuso', () => {
    expect(formatarMinutos(45)).toBe('45 min');
    expect(formatarMinutos(95)).toBe('1h35');
    expect(relogio(0)).toBe('0:00');
    expect(relogio(14 * 60 + 5)).toBe('14:05');
    expect(rotuloDia('2027-03-03')).toEqual({ semana: 'quarta', data: '03/03' });
    expect(hojeIso(new Date(2027, 0, 5))).toBe('2027-01-05');
  });

  it('linha do tempo soma os blocos a partir do começo do dia', () => {
    const linhas = linhaDoTempo(dia.blocos ?? [], 14 * 60);
    expect(linhas.map((l) => [relogio(l.inicio), relogio(l.fim)])).toEqual([
      ['14:00', '14:50'],
      ['14:50', '15:00'],
      ['15:00', '15:25'],
    ]);
  });

  it('monta o mês de domingo a sábado e anda entre meses', () => {
    const semanas = semanasDoMes('2027-03');
    expect(semanas[0].slice(0, 2)).toEqual([null, '2027-03-01']);
    expect(semanas.flat().filter(Boolean)).toHaveLength(31);
    expect(somarMeses('2027-12', 1)).toBe('2028-01');
    expect(somarMeses('2027-01', -1)).toBe('2026-12');
  });

  it('situação do dia ignora a pausa', () => {
    expect(situacaoDoDia(dia)).toBe('pendente');
    const metade = { ...dia, blocos: dia.blocos?.map((b) => (b.id === 't' ? { ...b, feito: true } : b)) };
    expect(situacaoDoDia(metade)).toBe('parcial');
    const tudo = { ...dia, blocos: dia.blocos?.map((b) => (b.tipo === 'pausa' ? b : { ...b, feito: true })) };
    expect(situacaoDoDia(tudo)).toBe('feito');
    expect(situacaoDoDia(diaDe('2027-03-07', { folga: true }))).toBe('folga');
  });

  it('ação do bloco vira link com assunto, PDFs e quantidade', () => {
    const link = linkDaAcao({ tipo: 'questoes', assunto: 'YOLO', quantidade: 8, dificuldade: 'medio' }, ['aula07.pdf']);
    expect(link?.para).toBe('/questoes/novo?assunto=YOLO&arquivo=aula07.pdf&quantidade=8&dificuldade=medio');
    expect(linkDaAcao({ tipo: 'duvida', assunto: 'YOLO', quantidade: 0, dificuldade: null }, [])?.para).toMatch(/^\/assistente\?pergunta=Me\+explique\+YOLO/);
  });

  it('pedido vindo do link é conferido antes de preencher a tela', () => {
    const pedido = lerPedidoDoPlano(
      new URLSearchParams('assunto=YOLO&arquivo=aula07.pdf&arquivo=../x.pdf&quantidade=-3&dificuldade=impossivel'),
    );
    expect(pedido).toEqual({ assunto: 'YOLO', arquivos: ['aula07.pdf'], quantidade: null, dificuldade: null });
    expect(baseDoPedido(pedido)).toEqual({ materiais: ['aula07.pdf'], usarEdital: false });
    expect(lerPedidoDoPlano(new URLSearchParams('assunto=%20%20'))).toBeNull();
  });
});

describe('dia detalhado', () => {
  function renderizar(marcados: unknown[][]) {
    render(
      <MemoryRouter>
        <DiaDetalhado
          dia={dia}
          ehHoje
          futuro={false}
          folgaMarcada={false}
          aoFolga={() => {}}
          assuntos={[assunto]}
          minutosHoje={null}
          inicio={null}
          ocupado={false}
          aoComecar={() => {}}
          aoTempoHoje={() => {}}
          aoMarcar={(b, feito, avaliacao) => marcados.push([b.id, feito, avaliacao])}
        />
      </MemoryRouter>,
    );
  }

  it('mostra pausa, objetivo, prioridade e ação com o assunto preenchido', () => {
    renderizar([]);
    expect(screen.getByText('Pausa de 10 min')).toBeTruthy();
    expect(screen.getByText(/Leia aula07.pdf, p. 18 a 21/)).toBeTruthy();
    expect(screen.getByText('Prioridade alta')).toBeTruthy();
    const gerar = screen.getByRole('link', { name: /Gerar questões/ });
    expect(gerar.getAttribute('href')).toContain('quantidade=8');
    expect(gerar.getAttribute('href')).toContain('arquivo=aula07.pdf');
    expect(screen.getByRole('button', { name: 'Começar o dia' })).toBeTruthy();
  });

  it('pede a avaliação antes de marcar como feito', () => {
    const marcados: unknown[][] = [];
    renderizar(marcados);
    fireEvent.click(screen.getAllByRole('checkbox')[0]);
    expect(marcados).toEqual([]);
    fireEvent.click(screen.getByRole('button', { name: 'Difícil' }));
    expect(marcados).toEqual([['t', true, 'dificil']]);
  });
});

describe('calendário do mês', () => {
  it('marca simulado e folga e abre o dia clicado', () => {
    const escolhidos: string[] = [];
    const sabado = diaDe('2027-03-06', { blocos: [bloco('s', 'simulado', 50)] });
    render(
      <CalendarioMes
        dias={[dia, sabado, diaDe('2027-03-07', { folga: true })]}
        hoje="2027-03-01"
        selecionado="2027-03-01"
        dataProva={null}
        aoEscolher={(d) => escolhidos.push(d)}
      />,
    );
    expect(screen.getByRole('heading', { name: 'março de 2027' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: '6: a fazer, simulado' }));
    expect(screen.getByRole('button', { name: '7: folga' })).toBeTruthy();
    expect((screen.getByRole('button', { name: '8: sem plano' }) as HTMLButtonElement).disabled).toBe(true);
    expect(escolhidos).toEqual(['2027-03-06']);
  });
});

describe('preferências do plano', () => {
  it('mostra as observações e destaca o que saiu do normal', () => {
    render(
      <PreferenciasPlano
        observacoes="mais questões, sem resumo"
        preferencias={{ questoes: 'mais', resumos: 'nunca' }}
        ocupado={false}
        aoMudar={() => {}}
      />,
    );
    expect(screen.getByText('mais questões, sem resumo')).toBeTruthy();
    expect(screen.getByText(/Entendi assim/)).toBeTruthy();
    expect((screen.getByLabelText('Questões') as HTMLSelectElement).value).toBe('mais');
    expect(screen.getByLabelText('Resumos').closest('label')?.className).toBe('mudada');
    expect(screen.getByLabelText('Teoria').closest('label')?.className).toBe('');
  });

  it('ajuste manda todas as preferências, não só a mudada', () => {
    const enviados: unknown[] = [];
    render(
      <PreferenciasPlano observacoes="" preferencias={undefined} ocupado={false} aoMudar={(p) => enviados.push(p)} />,
    );
    fireEvent.change(screen.getByLabelText('Nível das questões'), { target: { value: 'dificil' } });
    expect(enviados).toEqual([
      { teoria: 'normal', questoes: 'normal', resumos: 'normal', revisoes: 'normal', dificuldade: 'dificil' },
    ]);
  });
});

describe('resumos guardados', () => {
  it('põe o novo no topo, sem repetir, e respeita o limite', () => {
    for (let i = 0; i < MAXIMO_GUARDADOS + 2; i++) guardarResumo('ana', resumo(String(i)));
    guardarResumo('ana', resumo('5'));
    const lista = lerResumos('ana');
    expect(lista).toHaveLength(MAXIMO_GUARDADOS);
    expect(lista[0].id).toBe('5');
    expect(lista.filter((r) => r.id === '5')).toHaveLength(1);
    apagarResumo('ana', '5');
    expect(lerResumos('ana').some((r) => r.id === '5')).toBe(false);
  });

  it('vira texto com título, seções e fontes', () => {
    const texto = resumoEmTexto(resumo('a'));
    expect(texto).toContain('# Resumo a');
    expect(texto).toContain('## BPTT');
    expect(texto).toContain('Fonte: aula08.pdf, p. 23');
  });

  it('descarta resumos sem o formato esperado', () => {
    localStorage.setItem('meuEdital:resumos:caio', JSON.stringify([{ id: 'x' }, resumo('ok')]));
    expect(lerResumos('caio').map((r) => r.id)).toEqual(['ok']);
  });
});
