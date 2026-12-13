import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { EtapaConfigurar } from '../src/modules/questoes/EtapaConfigurar';
import { QUANTIDADE_MAXIMA, resumoAssunto } from '../src/modules/questoes/prova';

const DISCIPLINAS = [
  { nome: 'Língua Portuguesa', topicos: ['Emprego da crase', 'Concordância verbal'] },
  { nome: 'Banco de Dados', topicos: ['Linguagem SQL'] },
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

describe('assunto com vários tópicos', () => {
  it('resume o assunto como o nome padrão do caderno', () => {
    expect(resumoAssunto('Crase\n\n Regência \nSQL')).toBe('Crase e mais 2 tópico(s)');
    expect(resumoAssunto('  Crase ')).toBe('Crase');
    expect(QUANTIDADE_MAXIMA).toBe(30);
  });

  it('popup marca a disciplina inteira e preenche um tópico por linha', () => {
    const aoGerar = vi.fn();
    render(<EtapaConfigurar inicial={INICIAL} disciplinas={DISCIPLINAS} aoVoltar={vi.fn()} aoGerar={aoGerar} />);

    fireEvent.click(screen.getByRole('button', { name: /Escolher tópicos do edital/ }));
    fireEvent.click(screen.getAllByLabelText('Marcar a disciplina inteira')[0]);
    fireEvent.click(screen.getByLabelText('Linguagem SQL'));
    fireEvent.click(screen.getByRole('button', { name: /Usar 3 tópicos/ }));

    const campo = screen.getByLabelText(/Assunto/) as HTMLTextAreaElement;
    expect(campo.value).toBe('Emprego da crase\nConcordância verbal\nLinguagem SQL');

    fireEvent.click(screen.getByRole('button', { name: '20' }));
    fireEvent.click(screen.getByRole('button', { name: /Criar e gerar 20 questões/ }));
    expect(aoGerar).toHaveBeenCalledWith(
      expect.objectContaining({ assunto: 'Emprego da crase\nConcordância verbal\nLinguagem SQL', quantidade: 20 }),
    );
  });

  it('sem edital não mostra o botão de tópicos', () => {
    render(<EtapaConfigurar inicial={INICIAL} aoVoltar={vi.fn()} aoGerar={vi.fn()} />);
    expect(screen.queryByRole('button', { name: /Escolher tópicos do edital/ })).toBeNull();
  });
});
