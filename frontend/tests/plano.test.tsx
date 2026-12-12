import { describe, expect, it } from 'vitest';
import type { Plano, Resumo } from '../src/shared/api/tipos';
import {
  alternarFeito,
  formatarMinutos,
  gravarPlano,
  hojeIso,
  lerPlano,
  rotuloDia,
  totalItens,
} from '../src/modules/plano/plano';
import { apagarResumo, guardarResumo, lerResumos, MAXIMO_GUARDADOS, resumoEmTexto } from '../src/modules/resumos/resumos';

const plano: Plano = {
  id: 'p1',
  criadoEm: '2027-03-01T10:00:00+00:00',
  origem: 'materiais',
  dataProva: null,
  horasSemana: 6,
  revisoes: [],
  dicas: [],
  semanas: [
    {
      numero: 1,
      inicio: '2027-03-01',
      fim: '2027-03-07',
      foco: 'Base',
      totalMinutos: 90,
      dias: [
        { data: '2027-03-01', itens: [{ topico: 'LSTM', atividade: 'estudo', minutos: 60 }] },
        { data: '2027-03-03', itens: [{ topico: 'BPTT', atividade: 'questoes', minutos: 30 }] },
      ],
    },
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

describe('plano de estudos', () => {
  it('formata minutos e dias sem depender do fuso', () => {
    expect(formatarMinutos(45)).toBe('45 min');
    expect(formatarMinutos(60)).toBe('1h');
    expect(formatarMinutos(95)).toBe('1h35');
    expect(rotuloDia('2027-03-03')).toEqual({ semana: 'quarta', data: '03/03' });
    expect(hojeIso(new Date(2027, 0, 5))).toBe('2027-01-05');
  });

  it('marca e desmarca itens sem mudar o original', () => {
    const guardado = { plano, feitos: [] as string[] };
    const marcado = alternarFeito(guardado, '2027-03-01|0');
    expect(marcado.feitos).toEqual(['2027-03-01|0']);
    expect(guardado.feitos).toEqual([]);
    expect(alternarFeito(marcado, '2027-03-01|0').feitos).toEqual([]);
    expect(totalItens(plano)).toBe(2);
  });

  it('guarda o plano por usuário e ignora lixo no armazenamento', () => {
    gravarPlano('ana', { plano, feitos: ['x'] });
    expect(lerPlano('ana')?.feitos).toEqual(['x']);
    expect(lerPlano('bia')).toBeNull();
    localStorage.setItem('meuEdital:plano:bia', '{quebrado');
    expect(lerPlano('bia')).toBeNull();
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
});

describe('vista do plano', () => {
  it('mostra os dias e avisa ao marcar um item', async () => {
    const { render, screen } = await import('@testing-library/react');
    const { MemoryRouter } = await import('react-router-dom');
    const { VistaPlano } = await import('../src/modules/plano/VistaPlano');
    const marcados: string[] = [];
    render(
      <MemoryRouter>
        <VistaPlano guardado={{ plano, feitos: [] }} aoAlternar={(c) => marcados.push(c)} aoRefazer={() => {}} />
      </MemoryRouter>,
    );
    expect(screen.getByText('Semana 1')).toBeTruthy();
    expect(screen.getByText('0 de 2 feitos')).toBeTruthy();
    screen.getByRole('checkbox', { name: /LSTM/ }).click();
    expect(marcados).toEqual(['2027-03-01|0']);
  });
});

describe('dados guardados corrompidos', () => {
  it('descarta resumos e plano sem o formato esperado', () => {
    localStorage.setItem('meuEdital:resumos:caio', JSON.stringify([{ id: 'x' }, resumo('ok')]));
    expect(lerResumos('caio').map((r) => r.id)).toEqual(['ok']);
    localStorage.setItem('meuEdital:plano:caio', JSON.stringify({ plano: { semanas: [{}] }, feitos: [] }));
    expect(lerPlano('caio')).toBeNull();
  });
});
