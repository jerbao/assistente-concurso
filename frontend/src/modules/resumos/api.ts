import { cabecalhoUsuario, clienteApi, TIMEOUT_CHAT_MS, type Resultado } from '../../shared/api/cliente';
import { chamar, sinal } from '../../shared/api/requisicao';
import type { Resumo } from '../../shared/api/tipos';
import type { BaseConversa } from '../../shared/lib/conversas';
import type { EstiloResumo } from './resumos';

export function gerarResumo(
  base: BaseConversa,
  configuracao: { assunto: string; estilo: EstiloResumo; pdfInteiro?: boolean },
  cancelar?: AbortSignal,
): Promise<Resultado<Resumo>> {
  return chamar(
    () =>
      clienteApi.POST('/resumos', {
        params: { header: cabecalhoUsuario() },
        body: { ...configuracao, pdfInteiro: configuracao.pdfInteiro ?? false, materiais: base.materiais },
        signal: sinal(cancelar, TIMEOUT_CHAT_MS),
      }),
    cancelar,
  );
}
