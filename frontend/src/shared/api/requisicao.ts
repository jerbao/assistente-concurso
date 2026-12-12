import { extrairErro, type Resultado } from './cliente';

/** Mensagem amigável para falha de rede, tempo esgotado ou cancelamento. */
export function erroDeRede(erro: unknown, cancelado: boolean): string {
  if (cancelado) return 'Geração cancelada.';
  const demorou = erro instanceof Error && erro.name === 'TimeoutError';
  return demorou ? 'A API demorou demais. Tente de novo.' : 'Não consegui falar com a API. Ela está rodando?';
}

/** Chama o cliente openapi e devolve Resultado, sem lançar. */
export async function chamar<T>(
  fazer: () => Promise<{ data?: T; error?: unknown; response: Response }>,
  cancelar?: AbortSignal,
): Promise<Resultado<T>> {
  try {
    const { data, error, response } = await fazer();
    if (error || data === undefined) return { ok: false, erro: extrairErro(error, response.status) };
    return { ok: true, dados: data };
  } catch (erro) {
    return { ok: false, erro: erroDeRede(erro, cancelar?.aborted ?? false) };
  }
}

/** Sinal que aborta no cancelamento do usuário ou no limite de tempo. */
export function sinal(cancelar: AbortSignal | undefined, limiteMs: number): AbortSignal {
  const tempo = AbortSignal.timeout(limiteMs);
  return cancelar ? AbortSignal.any([cancelar, tempo]) : tempo;
}
