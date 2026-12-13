import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { MensagemChat } from '../src/modules/chat/MensagemChat';
import { FormularioCaderno } from '../src/modules/chat/FormularioCaderno';
import { ResumoAprovacao } from '../src/modules/chat/ResumoAprovacao';

const ID = 'a'.repeat(32);

describe('card do caderno no chat', () => {
  it('mostra o caderno criado com link para abrir', () => {
    render(
      <MemoryRouter>
        <MensagemChat
          msg={{
            papel: 'assistente',
            texto: 'Pronto!',
            cartoes: [
              {
                tipo: 'caderno',
                id: ID,
                titulo: 'Atos administrativos',
                total: 20,
              },
            ],
          }}
          aoCopiar={vi.fn()}
        />
      </MemoryRouter>,
    );
    const link = screen.getByRole('link', { name: /Atos administrativos/ });
    expect(link).toHaveAttribute('href', `/questoes/${ID}`);
    expect(link).toHaveTextContent('20 questões');
  });

  it('mensagem antiga, sem cartoes, continua renderizando', () => {
    render(
      <MemoryRouter>
        <MensagemChat msg={{ papel: 'assistente', texto: 'Resposta antiga' }} aoCopiar={vi.fn()} />
      </MemoryRouter>,
    );
    expect(screen.getByText('Resposta antiga')).toBeInTheDocument();
    expect(screen.queryByRole('link')).toBeNull();
  });
});

describe('aprovação no chat', () => {
  it('criarCaderno abre o formulário de configuração já preenchido e envia o que o estudante ajustou', () => {
    const aoGerar = vi.fn();
    render(
      <FormularioCaderno
        argumentos={{
          assunto: 'Atos\nPoderes',
          quantidade: 20,
          tipo: 'certoErrado',
          dificuldade: 'dificil',
        }}
        disciplinas={[]}
        ocupado={false}
        aoGerar={aoGerar}
        aoCancelar={vi.fn()}
      />,
    );
    expect(screen.getByLabelText(/Assunto/)).toHaveValue('Atos\nPoderes');
    expect(screen.getByRole('radio', { name: 'Difícil' })).toBeChecked();
    fireEvent.click(screen.getByRole('button', { name: '5' }));
    fireEvent.click(screen.getByRole('button', { name: /Gerar 5 questões/ }));
    expect(aoGerar).toHaveBeenCalledWith({
      assunto: 'Atos\nPoderes',
      quantidade: 5,
      tipo: 'certoErrado',
      dificuldade: 'dificil',
      nome: '',
    });
  });

  it('sem os campos, abre com os padrões e só gera com assunto', () => {
    const aoGerar = vi.fn();
    const aoCancelar = vi.fn();
    render(
      <FormularioCaderno argumentos={{}} disciplinas={[]} ocupado={false} aoGerar={aoGerar} aoCancelar={aoCancelar} />,
    );
    expect(screen.getByRole('button', { name: /Gerar 10 questões/ })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(aoCancelar).toHaveBeenCalled();
  });

  it('outras ações continuam com o aviso genérico', () => {
    render(<ResumoAprovacao aprovacao={{ ferramenta: 'apagarProgresso', argumentos: {} }} />);
    expect(screen.getByText('apagarProgresso')).toBeInTheDocument();
  });
});

describe('aprovação que demorou', () => {
  it('tira a aprovação pendente para não gerar o caderno duas vezes', async () => {
    const { encerrarAprovacao } = await import('../src/shared/lib/conversas');
    const fio = {
      id: 'f1',
      mensagens: [],
      base: null,
      aprovacao: { ferramenta: 'criarCaderno', argumentos: { quantidade: 20 } },
    };
    const proximo = encerrarAprovacao(fio);
    expect(proximo.aprovacao).toBeNull();
    expect(fio.aprovacao).not.toBeNull();
  });
});
