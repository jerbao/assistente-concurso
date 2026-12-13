import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { faltouMaterial } from '../src/shared/api/materialWeb';
import { BuscarNaWeb } from '../src/shared/components/BuscarNaWeb';
import { comMateriais } from '../src/shared/lib/conversas';

const adicionar = vi.hoisted(() => vi.fn());
const avisar = vi.hoisted(() => vi.fn());

vi.mock('../src/shared/api/materialWeb', async (original) => ({
  ...(await original<typeof import('../src/shared/api/materialWeb')>()),
  adicionarMaterialDaWeb: adicionar,
}));
vi.mock('../src/app/AppContext', () => ({ useApp: () => ({ usuario: 'ana', avisar }) }));

function renderizar(props: Parameters<typeof BuscarNaWeb>[0]) {
  const cliente = new QueryClient();
  return render(
    <QueryClientProvider client={cliente}>
      <BuscarNaWeb {...props} />
    </QueryClientProvider>,
  );
}

const PAGINA = { arquivo: 'Web - Atos administrativos', trechos: 4, url: 'https://a.gov.br/atos' };

beforeEach(() => {
  adicionar.mockReset();
  avisar.mockReset();
});

describe('utilidades do material da web', () => {
  it('reconhece o erro de assunto fora do material', () => {
    expect(faltouMaterial('Não achei nada sobre "crase" no material escolhido.')).toBe(true);
    expect(faltouMaterial('Não consegui consultar seu material agora.')).toBe(false);
  });

  it('acrescenta materiais à base sem repetir e sem mexer na original', () => {
    const base = { materiais: ['a.pdf'], usarEdital: true };
    const nova = comMateriais(base, [{ arquivo: 'a.pdf' }, { arquivo: 'Web - X' }]);
    expect(nova).toEqual({ materiais: ['a.pdf', 'Web - X'], usarEdital: true });
    expect(base.materiais).toEqual(['a.pdf']);
    expect(comMateriais(null, [{ arquivo: 'Web - X' }])).toEqual({ materiais: ['Web - X'], usarEdital: false });
  });
});

describe('BuscarNaWeb', () => {
  it('com assunto fixo busca, avisa e devolve as páginas adicionadas', async () => {
    adicionar.mockResolvedValue({ ok: true, dados: [PAGINA] });
    const aoAdicionar = vi.fn();
    renderizar({ assuntoFixo: 'atos administrativos', aoAdicionar });

    fireEvent.click(screen.getByRole('button', { name: /Buscar "atos administrativos" na web/ }));

    await waitFor(() => expect(aoAdicionar).toHaveBeenCalledWith([PAGINA]));
    expect(adicionar).toHaveBeenCalledWith('atos administrativos', expect.any(AbortSignal));
    expect(avisar).toHaveBeenCalledWith('1 página adicionada ao seu material.', 'certo');
  });

  it('sem assunto fixo pede o assunto antes de liberar a busca', async () => {
    adicionar.mockResolvedValue({ ok: true, dados: [PAGINA, { ...PAGINA, arquivo: 'Web - Y' }] });
    renderizar({});
    const botao = screen.getByRole('button', { name: 'Buscar conteúdo na web' });
    expect(botao).toBeDisabled();

    fireEvent.change(screen.getByLabelText('Assunto'), { target: { value: '  crase  ' } });
    fireEvent.click(botao);

    await waitFor(() => expect(avisar).toHaveBeenCalledWith('2 páginas adicionadas ao seu material.', 'certo'));
    expect(adicionar).toHaveBeenCalledWith('crase', expect.any(AbortSignal));
    expect(screen.getByLabelText('Assunto')).toHaveValue('');
  });

  it('mostra o erro do backend e não chama aoAdicionar', async () => {
    adicionar.mockResolvedValue({ ok: false, erro: 'Você já fez 10 buscas de conteúdo na web hoje.' });
    const aoAdicionar = vi.fn();
    renderizar({ assuntoFixo: 'crase', aoAdicionar });

    fireEvent.click(screen.getByRole('button', { name: /na web/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent('10 buscas');
    expect(aoAdicionar).not.toHaveBeenCalled();
  });
});

describe('consultasDaWeb', () => {
  it('quebra subtópicos e junta vizinhos para não passar do limite', async () => {
    const { consultasDaWeb } = await vi.importActual<typeof import('../src/shared/api/materialWeb')>(
      '../src/shared/api/materialWeb',
    );
    expect(consultasDaWeb('Aprendizado não supervisionado: PCA. K-Means.\nCrase')).toEqual([
      'Aprendizado não supervisionado: PCA',
      'Aprendizado não supervisionado: K-Means',
      'Crase',
    ]);
    const grande = consultasDaWeb(
      'Supervisionado: Regressão. Métricas de avaliação. Overfitting. Regularização. Validação cruzada. SVM. K-NN.',
    );
    expect(grande).toHaveLength(4);
    expect(grande[0]).toBe('Supervisionado: Regressão, Métricas de avaliação');
    expect(consultasDaWeb('Lei 8.112/90. Art. 5')).toEqual(['Lei 8.112/90', 'Art. 5']);
  });
});
