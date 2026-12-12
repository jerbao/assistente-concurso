import type { ReactNode } from 'react';
import Markdown, { type Components } from 'react-markdown';
import rehypeKatex from 'rehype-katex';
import remarkMath from 'remark-math';
import 'katex/dist/katex.min.css';

/**
 * O modelo escreve fórmulas em LaTeX ($S \times S$, \(x^2\), $$...$$).
 * Os delimitadores \( \) e \[ \] viram $ e $$, que o remark-math entende.
 * "R$" de dinheiro é escapado para não abrir uma fórmula por engano.
 */
export function prepararFormulas(texto: string): string {
  return texto
    .replace(/R\$/g, 'R\\$')
    .replace(/\\\[([\s\S]+?)\\\]/g, (_, formula: string) => `$$${formula}$$`)
    .replace(/\\\(([\s\S]+?)\\\)/g, (_, formula: string) => `$${formula}$`);
}

const SEM_PARAGRAFO: Components = { p: ({ children }) => <>{children}</> };
const SO_EM_LINHA = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'blockquote', 'pre', 'table', 'hr', 'img', 'a'];

interface TextoRicoProps {
  children: string;
  /** Texto que veio de PDF: sem imagens remotas e links só como texto. */
  semMidia?: boolean;
  /** Para enunciados e alternativas: só formatação dentro da linha, sem parágrafos nem listas. */
  emLinha?: boolean;
}

export function TextoRico({ children, semMidia = false, emLinha = false }: TextoRicoProps): ReactNode {
  const bloqueados = emLinha ? SO_EM_LINHA : semMidia ? ['img', 'a'] : undefined;
  return (
    <Markdown
      remarkPlugins={[remarkMath]}
      rehypePlugins={[[rehypeKatex, { throwOnError: false, strict: false }]]}
      disallowedElements={bloqueados}
      unwrapDisallowed
      skipHtml={semMidia || emLinha}
      components={emLinha ? SEM_PARAGRAFO : undefined}
    >
      {prepararFormulas(children)}
    </Markdown>
  );
}
