import { cabecalhoUsuario, clienteApi, TIMEOUT_CHAT_MS, type Resultado } from '../../shared/api/cliente';
import { chamar, sinal } from '../../shared/api/requisicao';
import type { Plano } from '../../shared/api/tipos';
import type { BaseConversa } from '../../shared/lib/conversas';

export interface PreferenciasPlano {
  horasSemana: number;
  dataProva: string;
  dificuldades: string;
}

export function gerarPlano(
  base: BaseConversa,
  preferencias: PreferenciasPlano,
  cancelar?: AbortSignal,
): Promise<Resultado<Plano>> {
  return chamar(
    () =>
      clienteApi.POST('/plano', {
        params: { header: cabecalhoUsuario() },
        body: {
          horasSemana: preferencias.horasSemana,
          dataProva: preferencias.dataProva || null,
          dificuldades: preferencias.dificuldades.trim(),
          materiais: base.materiais,
          usarEdital: base.usarEdital,
        },
        signal: sinal(cancelar, TIMEOUT_CHAT_MS),
      }),
    cancelar,
  );
}
