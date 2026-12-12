import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { AppProvider } from '../src/app/AppContext';
import { PainelChat } from '../src/modules/chat/PainelChat';
import { TelaMateriais } from '../src/modules/materiais/TelaMateriais';
import { clienteApi } from '../src/shared/api/cliente';
import { gravarFio, novoFio } from '../src/shared/lib/conversas';
import { lerUsuario } from '../src/shared/lib/usuario';

afterEach(() => vi.restoreAllMocks());

it('pede confirmação e revisa a base salva antes de reutilizar o PDF removido', async () => {
  const usuario = lerUsuario();
  const arquivo = 'revisão & exercícios #1.pdf';
  const outro = { arquivo: 'resumo.pdf', trechos: 2 };
  const cache = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } });
  cache.setQueryData(['edital', usuario], null);
  cache.setQueryData(['materiais', usuario], [{ arquivo, trechos: 3 }, outro]);
  gravarFio(usuario, 'questoes', {
    ...novoFio(),
    base: { usarEdital: false, materiais: [arquivo, outro.arquivo] },
  });
  const confirmar = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
  const remover = vi.spyOn(clienteApi, 'DELETE').mockResolvedValue({
    data: undefined,
    response: new Response(null, { status: 204 }),
  });
  vi.spyOn(clienteApi, 'GET').mockResolvedValue({ data: [outro], response: new Response() });
  const enviar = vi.spyOn(clienteApi, 'POST').mockResolvedValue({
    data: { texto: 'Pronto.' },
    response: new Response(),
  });
  const tela = render(<TelaMateriais />, {
    wrapper: ({ children }) => (
      <QueryClientProvider client={cache}>
        <AppProvider>{children}</AppProvider>
      </QueryClientProvider>
    ),
  });

  const botao = screen.getByRole('button', { name: `Remover ${arquivo}` });
  fireEvent.click(botao);
  expect(confirmar).toHaveBeenCalledWith(expect.stringContaining(arquivo));
  expect(remover).not.toHaveBeenCalled();
  fireEvent.click(botao);
  await screen.findByText(`“${arquivo}” removido.`);
  expect(remover).toHaveBeenCalledWith('/material', expect.objectContaining({
    params: { query: { arquivo }, header: { 'X-Usuario': usuario } },
  }));
  expect(screen.queryByRole('button', { name: `Remover ${arquivo}` })).toBeNull();
  expect(screen.getByRole('button', { name: 'Remover resumo.pdf' })).toBeEnabled();

  tela.rerender(<PainelChat modo="questoes" placeholder="Seu pedido" />);
  const modal = tela.container.querySelector('dialog')!;
  modal.showModal = () => { modal.open = true; };
  modal.close = () => { modal.open = false; };
  expect(screen.getByText(new RegExp('PDFs removidos.*revisão'))).toBeVisible();
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Gere mais uma questão.' } });
  fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));
  expect(enviar).not.toHaveBeenCalled();
  const dialogo = screen.getByRole('dialog');
  expect(within(dialogo).getByRole('checkbox', { name: /resumo.pdf/ })).toBeChecked();
  fireEvent.click(within(dialogo).getByRole('button', { name: 'Começar conversa' }));
  await screen.findByText('Pronto.');
  expect(enviar).toHaveBeenCalledWith('/chat', expect.objectContaining({
    body: expect.objectContaining({ materiais: [outro.arquivo], mensagem: 'Gere mais uma questão.' }),
  }));
});
