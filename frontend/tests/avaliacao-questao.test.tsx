import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { chaveCaderno } from '../src/modules/questoes/api';
import { AvaliacaoQuestao } from '../src/modules/questoes/AvaliacaoQuestao';
import type { Caderno, QuestaoCaderno } from '../src/shared/api/tipos';

const avaliar = vi.hoisted(() => vi.fn());
const reportar = vi.hoisted(() => vi.fn());
const avisar = vi.hoisted(() => vi.fn());

vi.mock('../src/modules/questoes/api', async (original) => ({
  ...(await original<typeof import('../src/modules/questoes/api')>()),
  avaliarQuestao: avaliar,
  reportarQuestao: reportar,
}));
vi.mock('../src/app/AppContext', () => ({ useApp: () => ({ usuario: 'ana', avisar }) }));

const QUESTAO: QuestaoCaderno = {
  id: 'q1',
  enunciado: 'Enunciado',
  alternativas: ['a', 'b'],
  gabarito: 0,
  dica: '',
  resolucao: '',
  fontes: [],
  reportada: false,
};

function montar(questao: QuestaoCaderno = QUESTAO) {
  const cliente = new QueryClient();
  cliente.setQueryData<Caderno>(chaveCaderno('ana', 'c1'), { questoes: [questao] } as Caderno);
  const lerQuestao = () => cliente.getQueryData<Caderno>(chaveCaderno('ana', 'c1'))!.questoes![0]!;
  function Teste() {
    return <AvaliacaoQuestao cadernoId="c1" questao={lerQuestao()} />;
  }
  const tela = render(
    <QueryClientProvider client={cliente}>
      <Teste />
    </QueryClientProvider>,
  );
  return { lerQuestao, tela };
}

beforeEach(() => {
  avaliar.mockReset();
  reportar.mockReset();
  avisar.mockReset();
  HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
    this.open = true;
  });
  HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
    this.open = false;
  });
});

describe('AvaliacaoQuestao', () => {
  it('gostei grava e clicar de novo desfaz', async () => {
    avaliar.mockResolvedValue({ ok: true, dados: {} });
    const { lerQuestao } = montar();

    fireEvent.click(screen.getByRole('button', { name: 'Gostei' }));
    expect(avaliar).toHaveBeenCalledWith('c1', 'q1', 'gostei');
    await waitFor(() => expect(lerQuestao().avaliacao).toBe('gostei'));

    montar({ ...QUESTAO, avaliacao: 'gostei' });
    fireEvent.click(screen.getAllByRole('button', { name: 'Gostei' })[1]!);
    expect(avaliar).toHaveBeenLastCalledWith('c1', 'q1', null);
  });

  it('falha na avaliação volta ao estado anterior e avisa', async () => {
    avaliar.mockResolvedValue({ ok: false, erro: 'fora do ar' });
    const { lerQuestao } = montar();

    fireEvent.click(screen.getByRole('button', { name: 'Não gostei' }));

    await waitFor(() => expect(avisar).toHaveBeenCalledWith('fora do ar', 'alerta'));
    expect(lerQuestao().avaliacao ?? null).toBeNull();
  });

  it('reportar pede o motivo e marca a questão como reportada', async () => {
    reportar.mockResolvedValue({ ok: true, dados: { status: 'reportado' } });
    const { lerQuestao } = montar();

    fireEvent.click(screen.getByRole('button', { name: /Reportar erro/ }));
    const enviar = screen.getByRole('button', { name: /Enviar/ });
    expect(enviar).toBeDisabled();
    fireEvent.click(screen.getByLabelText('O gabarito está errado'));
    fireEvent.change(screen.getByLabelText(/Detalhes/), { target: { value: ' A certa é a B ' } });
    fireEvent.click(enviar);

    await waitFor(() => expect(lerQuestao().reportada).toBe(true));
    expect(reportar).toHaveBeenCalledWith('c1', 'q1', { motivo: 'gabaritoErrado', comentario: 'A certa é a B' });
    expect(avisar).toHaveBeenCalledWith('Obrigado! O erro foi registrado.', 'certo');
  });

  it('erro no reporte aparece no popup', async () => {
    reportar.mockResolvedValue({ ok: false, erro: 'Você já reportou esta questão.' });
    montar();

    fireEvent.click(screen.getByRole('button', { name: /Reportar erro/ }));
    fireEvent.click(screen.getByLabelText('Outro problema'));
    fireEvent.click(screen.getByRole('button', { name: /Enviar/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Você já reportou esta questão.');
  });
});
