import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { TextoRico } from '../src/shared/components/TextoRico';

const TABELA = [
  'Seu material separa três grupos:',
  '',
  '| Família | Atenção | Exemplos |',
  '|---|---|---|',
  '| **Encoder-only** | bidirecional | BERT |',
  '| Decoder-only | causal | GPT |',
].join('\n');

describe('tabelas no texto do assistente', () => {
  it('tabela em Markdown vira tabela de verdade, com rolagem própria', () => {
    const { container } = render(<TextoRico>{TABELA}</TextoRico>);
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getAllByRole('columnheader').map((th) => th.textContent)).toEqual(['Família', 'Atenção', 'Exemplos']);
    expect(screen.getByText('Encoder-only').tagName).toBe('STRONG');
    expect(container.querySelector('.tabela-rolagem > table')).not.toBeNull();
  });

  it('tabela logo depois do parágrafo, sem linha em branco, também renderiza', () => {
    render(<TextoRico>{TABELA.replace('grupos:\n\n', 'grupos:\n')}</TextoRico>);
    expect(screen.getByRole('table')).toBeInTheDocument();
  });

  it('em enunciados (emLinha) a tabela continua bloqueada', () => {
    render(<TextoRico emLinha>{TABELA}</TextoRico>);
    expect(screen.queryByRole('table')).toBeNull();
  });
});
