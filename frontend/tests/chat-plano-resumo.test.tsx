import { QueryClient } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CartaoCaderno } from '../src/modules/chat/CartaoCaderno';
import { receberCriados } from '../src/modules/chat/criados';
import { ResumoAprovacao, detalhesDoPlano } from '../src/modules/chat/ResumoAprovacao';
import { lerResumos } from '../src/modules/resumos/resumos';
import type { Cartao } from '../src/shared/api/tipos';

const ID = 'b'.repeat(32);
const RESUMO = {
  id: ID,
  assunto: 'Atenção',
  estilo: 'topicos' as const,
  titulo: 'Mecanismo de atenção',
  criadoEm: '2026-12-14T10:00:00+00:00',
  secoes: [{ titulo: 'S1', conteudo: 'x', fontes: [{ arquivo: 'a.pdf', pagina: 1 }] }],
};

function mostrar(cartao: Cartao) {
  render(
    <MemoryRouter>
      <CartaoCaderno cartao={cartao} />
    </MemoryRouter>,
  );
}

beforeEach(() => localStorage.clear());

describe('cartões do que o assistente criou', () => {
  it('resumo abre a tela do resumo', () => {
    mostrar({ tipo: 'resumo', id: ID, titulo: 'Mecanismo de atenção', total: 4 });
    expect(screen.getByText('Resumo pronto')).toBeTruthy();
    expect(screen.getByText('4 seções')).toBeTruthy();
    expect(screen.getByRole('link').getAttribute('href')).toBe(`/resumos/${ID}`);
  });

  it('plano abre a tela do plano com o foco', () => {
    mostrar({ tipo: 'plano', id: ID, titulo: 'Plano de estudos', total: 5, prioridades: ['RNN', 'LSTM'] });
    expect(screen.getByText('5 dias de estudo · foco em RNN, LSTM')).toBeTruthy();
    expect(screen.getByRole('link').getAttribute('href')).toBe('/plano');
  });
});

describe('receberCriados', () => {
  it('guarda o resumo, recarrega o plano e tira o texto do resumo da conversa', () => {
    const cliente = new QueryClient();
    const recarregar = vi.spyOn(cliente, 'invalidateQueries');
    const cartoes: Cartao[] = [
      { tipo: 'resumo', id: ID, titulo: RESUMO.titulo, total: 1, resumo: RESUMO },
      { tipo: 'plano', id: ID, titulo: 'Plano de estudos', total: 5 },
    ];

    const guardados = receberCriados('ana', cartoes, cliente);

    expect(lerResumos('ana').map((r) => r.id)).toEqual([ID]);
    expect(guardados[0].resumo).toBeNull();
    expect(cartoes[0].resumo).toEqual(RESUMO);
    expect(recarregar).toHaveBeenCalledWith({ queryKey: ['plano', 'ana'] });
    expect(recarregar).not.toHaveBeenCalledWith({ queryKey: ['cadernos'] });
  });
});

describe('aprovação do plano', () => {
  it('mostra o que foi dito e avisa que troca o plano atual', () => {
    expect(detalhesDoPlano({ horasSemana: 25, dataProva: '2026-12-19', dificuldades: '', observacoes: '' })).toEqual([
      '25 h por semana',
      'prova em 19/12/2026',
    ]);
    render(<ResumoAprovacao aprovacao={{ ferramenta: 'criarPlano', argumentos: {} }} />);
    expect(screen.getByText(/substitui o plano atual/)).toBeTruthy();
    expect(screen.getByText(/Usa o seu perfil salvo/)).toBeTruthy();
  });
});
