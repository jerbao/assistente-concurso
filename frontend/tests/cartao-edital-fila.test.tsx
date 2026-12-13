import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CartaoEdital } from '../src/modules/materiais/CartaoEdital';
import * as cliente from '../src/shared/api/cliente';

const enviar = vi.hoisted(() => vi.fn());
const avisar = vi.hoisted(() => vi.fn());

vi.mock('../src/app/AppContext', () => ({ useApp: () => ({ usuario: 'ana', avisar }) }));
vi.mock('../src/shared/api/cliente', async (original) => {
  const real = await original<typeof import('../src/shared/api/cliente')>();
  return {
    ...real,
    enviarPdf: enviar,
    // o intervalo real é 2 s; encurta só ele
    aguardarTarefa: (t: string, limite: number | undefined, _i: number | undefined, aoMudar?: never) =>
      real.aguardarTarefa(t, limite, 5, aoMudar),
  };
});

afterEach(() => {
  vi.restoreAllMocks();
  avisar.mockReset();
});

const ok = (data: unknown) => ({ data, response: { status: 200 } });

function comporta() {
  let abrir!: () => void;
  const porta = new Promise<void>((r) => (abrir = r));
  return { porta, abrir };
}

describe('CartaoEdital: estado da fila', () => {
  it('Ler edital mostra "Na fila" com fila, "Lendo" com rodando e o resumo ao ficar pronta', async () => {
    enviar.mockResolvedValue({ ok: true, dados: { tarefa: 't1' } });
    const rodando = comporta();
    const pronta = comporta();
    const GET = vi
      .fn()
      .mockResolvedValueOnce(ok({ status: 'fila' }))
      .mockImplementationOnce(async () => (await rodando.porta, ok({ status: 'rodando' })))
      .mockImplementationOnce(
        async () => (
          await pronta.porta,
          ok({ status: 'pronta', resultado: { resumo: { banca: 'FGV', dataProva: null, cargos: ['Analista'] } } })
        ),
      );
    vi.spyOn(cliente.clienteApi, 'GET').mockImplementation(GET as never);

    const { container } = render(<CartaoEdital edital={null} aoSalvar={vi.fn()} />);
    const entrada = container.querySelector('#pdfEdital') as HTMLInputElement;
    fireEvent.change(entrada, { target: { files: [new File(['x'], 'edital.pdf', { type: 'application/pdf' })] } });
    fireEvent.click(screen.getByRole('button', { name: 'Ler edital' }));

    await screen.findByRole('button', { name: 'Na fila, já começo...' });
    rodando.abrir();
    await screen.findByRole('button', { name: 'Lendo o edital...' });
    expect(screen.queryByText('Na fila, já começo...')).not.toBeInTheDocument();
    pronta.abrir();

    await waitFor(() => expect(screen.getByText(/Banca: FGV/)).toBeInTheDocument());
    expect(screen.getByRole('button', { name: 'Ler edital' })).toBeEnabled();
  });

  it('Ler edital com PDF ilegível (tarefa em erro) avisa a mensagem e devolve o botão Ler edital habilitado', async () => {
    const mensagem = 'Não consegui abrir o PDF. Confira se o arquivo não está corrompido.';
    enviar.mockResolvedValue({ ok: true, dados: { tarefa: 't1' } });
    const GET = vi
      .fn()
      .mockResolvedValueOnce(ok({ status: 'fila' }))
      .mockResolvedValueOnce(ok({ status: 'erro', erro: mensagem, codigo: 422 }));
    vi.spyOn(cliente.clienteApi, 'GET').mockImplementation(GET as never);

    const { container } = render(<CartaoEdital edital={null} aoSalvar={vi.fn()} />);
    fireEvent.change(container.querySelector('#pdfEdital') as HTMLInputElement, {
      target: { files: [new File(['x'], 'edital.pdf', { type: 'application/pdf' })] },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Ler edital' }));

    await waitFor(() => expect(avisar).toHaveBeenCalledWith(mensagem, 'alerta'));
    expect(await screen.findByRole('button', { name: 'Ler edital' })).toBeEnabled();
    expect(screen.queryByText(/Banca:/)).not.toBeInTheDocument();
    expect(avisar).toHaveBeenCalledTimes(1);
  });

  async function comResumoCarregado(
    sequencia: Array<() => Promise<unknown>>,
    post: () => Promise<unknown> = async () => ok({ tarefa: 't2' }),
  ) {
    enviar.mockResolvedValue({ ok: true, dados: { tarefa: 't1' } });
    const resumo = ok({
      status: 'pronta',
      resultado: { resumo: { banca: 'FGV', dataProva: null, cargos: ['Analista'] } },
    });
    const fila = [...sequencia];
    const GET = vi.spyOn(cliente.clienteApi, 'GET').mockImplementation((async (_: string, o: { params: { path: { tarefaId: string } } }) =>
      o.params.path.tarefaId === 't1' ? resumo : fila.shift()!()) as never);
    const POST = vi.spyOn(cliente.clienteApi, 'POST').mockImplementation(post as never);

    const { container } = render(<CartaoEdital edital={null} aoSalvar={vi.fn()} />);
    fireEvent.change(container.querySelector('#pdfEdital') as HTMLInputElement, {
      target: { files: [new File(['x'], 'edital.pdf', { type: 'application/pdf' })] },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Ler edital' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Extrair disciplinas' }));
    return { POST, GET };
  }

  it('Extrair disciplinas mostra "Na fila", depois "Extraindo..." e por fim o rascunho', async () => {
    const rodando = comporta();
    const pronta = comporta();
    const { POST } = await comResumoCarregado([
      async () => ok({ status: 'fila' }),
      async () => (await rodando.porta, ok({ status: 'rodando' })),
      async () => (
        await pronta.porta,
        ok({
          status: 'pronta',
          resultado: {
            edital: { banca: 'FGV', cargo: 'Analista', orgao: null, dataProva: null, totalQuestoes: null, modulos: [], disciplinas: [{ nome: 'Português', topicos: ['Crase'] }] },
            avisos: [],
          },
        })
      ),
    ]);

    await screen.findByRole('button', { name: 'Na fila, já começo...' });
    expect(POST.mock.calls[0][0]).toBe('/edital/extrair');
    rodando.abrir();
    await screen.findByRole('button', { name: 'Extraindo...' });
    expect(screen.queryByText('Na fila, já começo...')).not.toBeInTheDocument();
    pronta.abrir();

    await screen.findByText('Português');
    expect(screen.getByRole('button', { name: 'Extrair disciplinas' })).toBeEnabled();
  });

  it('tarefa com erro depois da fila devolve o botão Extrair disciplinas habilitado', async () => {
    const erro = comporta();
    const parada = comporta();
    await comResumoCarregado([
      async () => ok({ status: 'fila' }),
      async () => (await erro.porta, ok({ status: 'erro', erro: 'falhou', codigo: 500 })),
      async () => (await parada.porta, ok({ status: 'erro', erro: 'fim', codigo: 500 })), // encerra o polling
    ]);

    await screen.findByRole('button', { name: 'Na fila, já começo...' });
    erro.abrir();

    expect(await screen.findByRole('button', { name: 'Extrair disciplinas' })).toBeEnabled();
    expect(screen.queryByText('Na fila, já começo...')).not.toBeInTheDocument();

    // fila velha não pode vazar para a próxima extração
    fireEvent.click(screen.getByRole('button', { name: 'Extrair disciplinas' }));
    expect(await screen.findByRole('button', { name: 'Extraindo...' })).toBeDisabled();
    parada.abrir();
    // espera o polling terminar para não vazar GETs no teste seguinte
    await waitFor(() => expect(screen.getByRole('button', { name: 'Extrair disciplinas' })).toBeEnabled());
  });

  it('POST /edital/extrair com erro HTTP avisa o detail, não consulta tarefa e libera o botão', async () => {
    const { GET } = await comResumoCarregado(
      [],
      async () => ({
        error: { detail: 'Ainda estou lendo o edital anterior. Espere terminar.' },
        response: { status: 429 },
      }),
    );

    await waitFor(() =>
      expect(avisar).toHaveBeenCalledWith('Ainda estou lendo o edital anterior. Espere terminar.', 'alerta'),
    );
    expect(await screen.findByRole('button', { name: 'Extrair disciplinas' })).toBeEnabled();
    expect(avisar).toHaveBeenCalledTimes(1);
    expect(GET).toHaveBeenCalledTimes(1); // só a consulta do "Ler edital" (t1)
    expect(GET.mock.calls.some((c) => (c[1] as any).params.path.tarefaId === 't2')).toBe(false);
  });

  it('POST /edital/extrair que lança avisa falha de rede e libera o botão', async () => {
    await comResumoCarregado([], async () => {
      throw new TypeError('fetch failed');
    });

    await waitFor(() =>
      expect(avisar).toHaveBeenCalledWith('Não consegui falar com a API. Ela está rodando?', 'alerta'),
    );
    expect(await screen.findByRole('button', { name: 'Extrair disciplinas' })).toBeEnabled();
  });
});
