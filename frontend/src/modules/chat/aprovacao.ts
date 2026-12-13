import { useCallback, useRef } from 'react';

/**
 * Trava síncrona para ações que não podem rodar duas vezes (ex.: aprovar a criação de um caderno).
 * O estado `enviando` do React só muda no próximo render: um duplo clique passaria pelos dois cliques.
 */
export function useTravaUnica(): (acao: () => Promise<void>) => Promise<void> {
  const ocupada = useRef(false);
  return useCallback(async (acao: () => Promise<void>) => {
    if (ocupada.current) return;
    ocupada.current = true;
    try {
      await acao();
    } finally {
      ocupada.current = false;
    }
  }, []);
}

interface FalhaAprovacao {
  status?: number;
  erro?: unknown;
}

/** Sem resposta (rede, timeout) ou erro 5xx: o servidor pode ter executado a ação antes de falhar. */
export function falhaAmbigua({ status, erro }: FalhaAprovacao): boolean {
  if (erro !== undefined) return true;
  return status === undefined || status >= 500;
}

export function avisoFalhaAmbigua(ferramenta: string | undefined): string {
  return ferramenta === 'criarCaderno'
    ? 'Não sei se o caderno foi criado. Confira em Questões antes de pedir de novo.'
    : 'Não sei se a ação foi concluída. Confira antes de pedir de novo.';
}
