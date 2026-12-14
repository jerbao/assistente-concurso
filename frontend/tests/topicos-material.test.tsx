import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { EtapaConfigurar } from '../src/modules/questoes/EtapaConfigurar';

const PDFS = [
  { nome: 'aula07.pdf', topicos: ['Localização', 'YOLO', 'Segmentação'] },
  { nome: 'aula08.pdf', topicos: ['Transformers'] },
];
const INICIAL = {
  nome: '',
  assunto: '',
  quantidade: 5,
  dificuldade: 'medio' as const,
  tipo: 'multiplaEscolha' as const,
};

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
    this.open = true;
  });
  HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
    this.open = false;
  });
});

describe('tópicos do material no novo caderno', () => {
  it('marca o PDF inteiro e gera com um tópico por linha', () => {
    const aoGerar = vi.fn();
    render(<EtapaConfigurar inicial={INICIAL} topicosMaterial={PDFS} aoVoltar={vi.fn()} aoGerar={aoGerar} />);

    fireEvent.click(screen.getByRole('button', { name: /Escolher tópicos do material/ }));
    expect(screen.getByRole('heading', { name: /Tópicos do material/ })).toBeTruthy();
    fireEvent.click(screen.getAllByLabelText('Marcar o PDF inteiro')[0]);
    fireEvent.click(screen.getByRole('button', { name: /Usar 3 tópicos/ }));
    fireEvent.click(screen.getByRole('button', { name: /Criar e gerar/ }));

    expect(aoGerar).toHaveBeenCalledWith(expect.objectContaining({ assunto: 'Localização\nYOLO\nSegmentação' }));
  });

  it('sem PDF nem edital não mostra o seletor', () => {
    render(<EtapaConfigurar inicial={INICIAL} aoVoltar={vi.fn()} aoGerar={vi.fn()} />);
    expect(screen.queryByRole('button', { name: /Escolher tópicos/ })).toBeNull();
  });

  it('com edital e PDF junta os dois no mesmo seletor', () => {
    const edital = [{ nome: 'Banco de Dados', topicos: ['SQL'] }];
    render(
      <EtapaConfigurar
        inicial={INICIAL}
        disciplinas={edital}
        topicosMaterial={PDFS}
        aoVoltar={vi.fn()}
        aoGerar={vi.fn()}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: /^Escolher tópicos$/ }));
    expect(screen.getAllByLabelText('Marcar a disciplina inteira')).toHaveLength(1);
    expect(screen.getAllByLabelText('Marcar o PDF inteiro')).toHaveLength(2);
  });
});

describe('enquanto lê os tópicos do material', () => {
  it('mostra o botão ocupado e não abre o seletor', () => {
    render(<EtapaConfigurar inicial={INICIAL} carregandoTopicos aoVoltar={vi.fn()} aoGerar={vi.fn()} />);
    const botao = screen.getByRole('button', { name: /Lendo tópicos do material/ }) as HTMLButtonElement;
    expect(botao.disabled).toBe(true);
  });
});
