import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AvisoCobertura } from '../src/modules/questoes/AvisoCobertura';

function renderizar(cobertos: string[], semMaterial: string[]) {
  const acoes = { aoBuscarNaWeb: vi.fn(), aoGerarSoCobertos: vi.fn(), aoVoltar: vi.fn() };
  render(<AvisoCobertura cobertura={{ cobertos, semMaterial }} {...acoes} />);
  return acoes;
}

describe('aviso de tópicos sem material', () => {
  it('lista os tópicos sem material e oferece buscar ou gerar só com os cobertos', () => {
    const acoes = renderizar(['Regressão logística'], ['ETL', 'Atualidades']);

    expect(screen.getByRole('heading', { name: '2 tópicos não estão no material marcado' })).toHaveFocus();
    expect(screen.getByText('ETL')).toBeInTheDocument();
    expect(screen.getByText('Atualidades')).toBeInTheDocument();
    expect(screen.getByText(/usa 2 das 10 buscas/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Buscar na web e gerar' }));
    fireEvent.click(screen.getByRole('button', { name: 'Gerar só com 1 tópico coberto' }));
    fireEvent.click(screen.getByRole('button', { name: 'Voltar' }));
    expect(acoes.aoBuscarNaWeb).toHaveBeenCalledOnce();
    expect(acoes.aoGerarSoCobertos).toHaveBeenCalledOnce();
    expect(acoes.aoVoltar).toHaveBeenCalledOnce();
  });

  it('sem nenhum tópico coberto não oferece gerar só com os cobertos', () => {
    renderizar([], ['Atualidades']);

    expect(screen.getByRole('heading', { name: '1 tópico não está no material marcado' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Gerar só com/ })).toBeNull();
  });
});
