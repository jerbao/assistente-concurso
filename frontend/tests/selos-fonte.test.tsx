import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { MensagemChat } from '../src/modules/chat/MensagemChat';
import { AVISO_SEM_FONTE } from '../src/modules/chat/SelosOrigem';
import type { FonteResposta } from '../src/shared/api/tipos';

function fonte(dados: Partial<FonteResposta> & Pick<FonteResposta, 'origem'>): FonteResposta {
  return { arquivo: null, pagina: null, artigo: null, url: null, ...dados };
}

function mostrar(fontes?: FonteResposta[]) {
  render(<MensagemChat msg={{ papel: 'assistente', texto: 'Resposta', fontes }} aoCopiar={vi.fn()} />);
}

describe('selos de fonte no chat', () => {
  it('mostra um selo por origem, com arquivo, página e artigo', () => {
    mostrar([
      fonte({ origem: 'lei', arquivo: 'constituicao.pdf', pagina: 1, artigo: '1º' }),
      fonte({ origem: 'material', arquivo: 'aula.pdf', pagina: 3 }),
    ]);
    const [lei, material] = screen.getAllByRole('listitem');
    expect(lei).toHaveTextContent('Lei oficialconstituicao.pdf, p. 1 · art. 1º');
    expect(material).toHaveTextContent('Seu materialaula.pdf, p. 3');
    expect(screen.queryByText(AVISO_SEM_FONTE)).toBeNull();
  });

  it('página da web tem link com o site', () => {
    mostrar([fonte({ origem: 'web', url: 'https://www.exemplo.org/edital' })]);
    expect(screen.getByRole('link', { name: 'exemplo.org' })).toHaveAttribute('href', 'https://www.exemplo.org/edital');
    expect(screen.getByRole('listitem')).toHaveTextContent('Web');
  });

  it('link que não é http não vira âncora', () => {
    mostrar([fonte({ origem: 'web', url: 'javascript:alert(1)' })]);
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('sem fonte, mostra o aviso', () => {
    mostrar([fonte({ origem: 'semFonte' })]);
    expect(screen.getByText(AVISO_SEM_FONTE)).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'Fontes da resposta' })).toBeNull();
  });

  it('conversa antiga ou mensagem bloqueada não ganha selo nem aviso', () => {
    mostrar(undefined);
    mostrar([]);
    expect(screen.queryByText(AVISO_SEM_FONTE)).toBeNull();
    expect(screen.queryByRole('listitem')).toBeNull();
  });
});
