import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { prepararFormulas, TextoRico } from '../src/shared/components/TextoRico';

describe('fórmulas no texto do modelo', () => {
  it('desenha $...$ com KaTeX em vez de mostrar o LaTeX cru', () => {
    const { container } = render(<TextoRico>{'Grade $S \\times S$ de células.'}</TextoRico>);
    expect(container.querySelector('.katex')).not.toBeNull();
    expect(container.querySelector('.katex-html')?.textContent).toBe('S×S');
    expect(container.textContent).not.toContain('$S');
  });

  it('aceita \\( \\) e \\[ \\] como delimitadores', () => {
    expect(prepararFormulas('a \\(x^2\\) b')).toBe('a $x^2$ b');
    expect(prepararFormulas('\\[y = 2x\\]')).toBe('$$y = 2x$$');
  });

  it('dinheiro em reais não vira fórmula', () => {
    const { container } = render(<TextoRico>{'Custa R$ 10 e R$ 20.'}</TextoRico>);
    expect(container.querySelector('.katex')).toBeNull();
    expect(container.textContent).toBe('Custa R$ 10 e R$ 20.');
  });

  it('em linha não cria parágrafo nem lista', () => {
    const { container } = render(
      <p>
        <TextoRico emLinha>{'- item com $x^2$'}</TextoRico>
      </p>,
    );
    expect(container.querySelector('p p, ul, li')).toBeNull();
    expect(container.querySelector('.katex')).not.toBeNull();
  });

  it('sem mídia mantém links só como texto', () => {
    const { container } = render(<TextoRico semMidia>{'[site](https://exemplo.com) ![x](https://exemplo.com/a.png)'}</TextoRico>);
    expect(container.querySelector('a, img')).toBeNull();
  });
});
