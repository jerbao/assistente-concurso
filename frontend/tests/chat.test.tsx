import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { Digitando, MensagemChat, RespostasRapidas } from '../src/modules/chat/MensagemChat';

describe('balões do chat', () => {
  it('mensagem do estudante sai num balão à direita, sem markdown nem copiar', () => {
    const { container } = render(<MensagemChat msg={{ papel: 'usuario', texto: '**oi**' }} aoCopiar={vi.fn()} />);
    expect(container.querySelector('.linha-chat.usuario .balao.usuario')).not.toBeNull();
    expect(screen.getByText('**oi**')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Copiar/ })).toBeNull();
  });

  it('resposta do assistente tem nome, markdown, etiquetas e copiar', () => {
    const aoCopiar = vi.fn();
    render(
      <MensagemChat
        msg={{
          papel: 'assistente',
          texto: 'Veja **isto**',
          ferramentas: ['buscarNoMaterial'],
          agentes: [],
          bloqueio: 'injeção',
        }}
        aoCopiar={aoCopiar}
      />,
    );
    expect(screen.getByText('Assistente')).toBeInTheDocument();
    expect(screen.getByText('isto').tagName).toBe('STRONG');
    expect(screen.getByText('Ferramenta · buscarNoMaterial')).toBeInTheDocument();
    expect(screen.getByText('Bloqueado · injeção')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Copiar/ }));
    expect(aoCopiar).toHaveBeenCalledWith('Veja **isto**');
  });

  it('digitando é anunciado como status', () => {
    render(<Digitando />);
    expect(screen.getByRole('status')).toHaveTextContent('O assistente está respondendo');
  });

  it('respostas rápidas são botões que enviam o texto', () => {
    const aoEscolher = vi.fn();
    render(<RespostasRapidas opcoes={['Simplifique', 'Aprofunde']} desativado={false} aoEscolher={aoEscolher} />);
    fireEvent.click(screen.getByRole('button', { name: 'Simplifique' }));
    expect(aoEscolher).toHaveBeenCalledWith('Simplifique');
  });

  it('sem opções, não mostra o grupo de respostas rápidas', () => {
    const { container } = render(<RespostasRapidas opcoes={[]} desativado={false} aoEscolher={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });
});
