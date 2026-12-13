import { afterEach, describe, expect, it, vi } from 'vitest';
import { aguardarTarefa, clienteApi } from '../src/shared/api/cliente';

type Resposta = { data?: unknown; error?: unknown; response: { status: number } };

function responder(...respostas: Resposta[]) {
  const GET = vi.fn();
  for (const r of respostas) GET.mockResolvedValueOnce(r);
  vi.spyOn(clienteApi, 'GET').mockImplementation(GET as never);
  return GET;
}

const ok = (data: unknown): Resposta => ({ data, response: { status: 200 } });

afterEach(() => vi.restoreAllMocks());

describe('aguardarTarefa', () => {
  it('espera rodando e devolve o resultado quando fica pronta', async () => {
    const GET = responder(ok({ status: 'rodando' }), ok({ status: 'pronta', resultado: { cargos: ['A'] } }));

    const r = await aguardarTarefa<{ cargos: string[] }>('t1', 1000, 1);

    expect(r).toEqual({ ok: true, dados: { cargos: ['A'] } });
    expect(GET).toHaveBeenCalledTimes(2);
    expect(GET.mock.calls[0][1].params.path).toEqual({ tarefaId: 't1' });
  });

  it('devolve o erro da tarefa quando o status é erro', async () => {
    responder(ok({ status: 'erro', erro: 'não achei os cargos', codigo: 422 }));

    expect(await aguardarTarefa('t1', 1000, 1)).toEqual({ ok: false, erro: 'não achei os cargos' });
  });

  it('usa o código quando a tarefa com erro vem sem mensagem', async () => {
    responder(ok({ status: 'erro', codigo: 500 }));

    expect(await aguardarTarefa('t1', 1000, 1)).toEqual({ ok: false, erro: 'Erro 500.' });
  });

  it.each([429, 503])('continua o polling quando o GET responde %i', async (status) => {
    const GET = responder(
      { error: { detail: 'ocupado' }, response: { status } },
      ok({ status: 'pronta', resultado: { cargos: ['A'] } }),
    );

    expect(await aguardarTarefa('t1', 1000, 1)).toEqual({ ok: true, dados: { cargos: ['A'] } });
    expect(GET).toHaveBeenCalledTimes(2);
  });

  it('devolve o detail da API quando a consulta falha (tarefa sumiu)', async () => {
    responder({ error: { detail: 'Tarefa não encontrada.' }, response: { status: 404 } });

    expect(await aguardarTarefa('t1', 1000, 1)).toEqual({ ok: false, erro: 'Tarefa não encontrada.' });
  });

  it('estoura com a mensagem de tempo quando passa de limiteMs', async () => {
    const GET = vi.fn().mockResolvedValue(ok({ status: 'rodando' }));
    vi.spyOn(clienteApi, 'GET').mockImplementation(GET as never);

    const r = await aguardarTarefa('t1', 30, 5);

    expect(r).toEqual({ ok: false, erro: 'A API demorou demais para responder. Tente de novo.' });
    expect(GET).toHaveBeenCalled();
  });

  it('não estoura enquanto o GET devolve fila, mesmo passando de limiteMs, e devolve o resultado', async () => {
    const fila = Array.from({ length: 12 }, () => ok({ status: 'fila' }));
    const GET = responder(...fila, ok({ status: 'pronta', resultado: { cargos: ['A'] } }));

    // 12 consultas x 10 ms = 120 ms de fila, acima de limiteMs = 50
    const r = await aguardarTarefa<{ cargos: string[] }>('t1', 50, 10);

    expect(r).toEqual({ ok: true, dados: { cargos: ['A'] } });
    expect(GET).toHaveBeenCalledTimes(13);
  });

  it('depois de rodando o prazo corre normal e estoura com a mensagem de tempo', async () => {
    const GET = vi.fn().mockResolvedValueOnce(ok({ status: 'fila' })).mockResolvedValue(ok({ status: 'rodando' }));
    vi.spyOn(clienteApi, 'GET').mockImplementation(GET as never);

    expect(await aguardarTarefa('t1', 30, 5)).toEqual({
      ok: false,
      erro: 'A API demorou demais para responder. Tente de novo.',
    });
    expect(GET.mock.calls.length).toBeGreaterThan(2);
  });

  it('continua o polling quando o GET lança (erro de rede) e depois fica pronta', async () => {
    const GET = vi
      .fn()
      .mockRejectedValueOnce(new TypeError('fetch failed'))
      .mockResolvedValueOnce(ok({ status: 'pronta', resultado: { cargos: ['A'] } }));
    vi.spyOn(clienteApi, 'GET').mockImplementation(GET as never);

    expect(await aguardarTarefa('t1', 1000, 1)).toEqual({ ok: true, dados: { cargos: ['A'] } });
    expect(GET).toHaveBeenCalledTimes(2);
  });

  it('avisa aoMudar com fila, fila, rodando e nunca com pronta', async () => {
    responder(
      ok({ status: 'fila' }),
      ok({ status: 'fila' }),
      ok({ status: 'rodando' }),
      ok({ status: 'pronta', resultado: { cargos: ['A'] } }),
    );
    const aoMudar = vi.fn();

    const r = await aguardarTarefa('t1', 1000, 1, aoMudar);

    expect(r).toEqual({ ok: true, dados: { cargos: ['A'] } });
    expect(aoMudar.mock.calls.map((c) => c[0])).toEqual(['fila', 'fila', 'rodando']);
  });

  it('estoura com a mensagem de tempo quando o GET lança sempre', async () => {
    const GET = vi.fn().mockRejectedValue(new TypeError('fetch failed'));
    vi.spyOn(clienteApi, 'GET').mockImplementation(GET as never);

    expect(await aguardarTarefa('t1', 30, 5)).toEqual({
      ok: false,
      erro: 'A API demorou demais para responder. Tente de novo.',
    });
    expect(GET.mock.calls.length).toBeGreaterThan(1);
  });
});
