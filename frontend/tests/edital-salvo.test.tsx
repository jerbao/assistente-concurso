import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { EditalSalvo } from '../src/modules/materiais/EditalSalvo';
import type { Edital } from '../src/shared/api/tipos';

const apagar = vi.hoisted(() => vi.fn());
const avisar = vi.hoisted(() => vi.fn());

vi.mock('../src/shared/api/cliente', () => ({
  clienteApi: { DELETE: apagar },
  cabecalhoUsuario: () => ({ 'X-Usuario': 'ana' }),
  extrairErro: () => 'falhou',
}));
vi.mock('../src/app/AppContext', () => ({ useApp: () => ({ usuario: 'ana', avisar }) }));

const EDITAL: Edital = {
  banca: 'FGV',
  cargo: 'Inteligência da Informação',
  orgao: 'DATAPREV',
  dataProva: null,
  totalQuestoes: 70,
  modulos: [],
  disciplinas: [
    { nome: 'Língua Portuguesa', topicos: ['Crase', 'Regência'] },
    { nome: 'Banco de Dados', topicos: ['SQL'] },
  ],
};

beforeEach(() => {
  apagar.mockReset();
  avisar.mockReset();
  HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
    this.open = true;
  });
  HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
    this.open = false;
  });
});

describe('EditalSalvo', () => {
  it('mostra o resumo do edital', () => {
    render(<EditalSalvo edital={EDITAL} aoExcluir={vi.fn()} />);
    expect(document.getElementById('tituloEditalSalvo')).toHaveTextContent('Inteligência da Informação');
    expect(screen.getByText('DATAPREV · FGV')).toBeInTheDocument();
    expect(screen.getByText('2 disciplinas')).toBeInTheDocument();
    expect(screen.getByText('3 tópicos')).toBeInTheDocument();
    expect(screen.getByText('70 questões')).toBeInTheDocument();
  });

  it('expandir abre o diálogo com os tópicos', () => {
    render(<EditalSalvo edital={EDITAL} aoExcluir={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: /Expandir/ }));
    expect(HTMLDialogElement.prototype.showModal).toHaveBeenCalled();
  });

  it('excluir pede confirmação e só apaga se o aluno confirmar', async () => {
    const aoExcluir = vi.fn();
    apagar.mockResolvedValue({ error: undefined, response: { status: 200 } });
    const confirmar = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
    render(<EditalSalvo edital={EDITAL} aoExcluir={aoExcluir} />);

    fireEvent.click(screen.getByRole('button', { name: /Excluir/ }));
    expect(apagar).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: /Excluir/ }));
    await waitFor(() => expect(aoExcluir).toHaveBeenCalled());
    expect(apagar).toHaveBeenCalledWith('/edital', { params: { header: { 'X-Usuario': 'ana' } } });
    expect(avisar).toHaveBeenCalledWith('Edital excluído.', 'certo');
    confirmar.mockRestore();
  });

  it('erro da API avisa e não some com o card', async () => {
    const aoExcluir = vi.fn();
    apagar.mockResolvedValue({ error: { detail: 'x' }, response: { status: 500 } });
    vi.spyOn(window, 'confirm').mockReturnValueOnce(true);
    render(<EditalSalvo edital={EDITAL} aoExcluir={aoExcluir} />);

    fireEvent.click(screen.getByRole('button', { name: /Excluir/ }));
    await waitFor(() => expect(avisar).toHaveBeenCalledWith('falhou', 'alerta'));
    expect(aoExcluir).not.toHaveBeenCalled();
  });
});
