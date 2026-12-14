import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { NovoResumo, nomeDosPdfs } from '../src/modules/resumos/NovoResumo';

const gerar = vi.hoisted(() => vi.fn());

vi.mock('../src/app/AppContext', () => ({ useApp: () => ({ usuario: 'ana', avisar: vi.fn() }) }));
vi.mock('../src/modules/resumos/api', () => ({ gerarResumo: gerar }));
vi.mock('../src/shared/api/hooks', async (original) => ({
  ...(await original<typeof import('../src/shared/api/hooks')>()),
  useMateriais: () => ({
    data: [{ arquivo: 'Aula 07 - YOLO.pdf', trechos: 30 }],
    isLoading: false,
    error: null,
  }),
}));

/** Sem base inicial, todos os PDFs já vêm marcados: é só continuar. */
function abrirConfiguracao() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <NovoResumo />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  fireEvent.click(screen.getByRole('button', { name: /Continuar/ }));
}

beforeEach(() => {
  gerar.mockReset();
  gerar.mockReturnValue(new Promise(() => {}));
});

describe('resumo do PDF inteiro', () => {
  it('rótulo é o nome dos PDFs sem extensão', () => {
    expect(nomeDosPdfs(['Aula 07 - YOLO.pdf', 'aula08.PDF'])).toBe('Aula 07 - YOLO e aula08');
  });

  it('marcado, some o assunto e gera com pdfInteiro e o nome do PDF', async () => {
    abrirConfiguracao();
    const gerarResumo = screen.getByRole('button', { name: /Gerar resumo/ });
    expect(gerarResumo).toBeDisabled();

    fireEvent.click(screen.getByLabelText(/Resumir o PDF inteiro/));
    expect(screen.queryByLabelText('Assunto')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /Gerar resumo/ }));

    await waitFor(() => expect(gerar).toHaveBeenCalled());
    expect(gerar.mock.calls[0][1]).toEqual({ assunto: 'Aula 07 - YOLO', estilo: 'topicos', pdfInteiro: true });
    expect(screen.getAllByText('Lendo o PDF inteiro').length).toBeGreaterThan(0);
  });

  it('sem marcar, continua pedindo o assunto', async () => {
    abrirConfiguracao();
    fireEvent.change(screen.getByLabelText('Assunto'), { target: { value: ' YOLO ' } });
    fireEvent.click(screen.getByRole('button', { name: /Gerar resumo/ }));

    await waitFor(() => expect(gerar).toHaveBeenCalled());
    expect(gerar.mock.calls[0][1]).toEqual({ assunto: 'YOLO', estilo: 'topicos', pdfInteiro: false });
  });
});
