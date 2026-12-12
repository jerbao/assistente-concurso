import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useMemo } from 'react';
import {
  cabecalhoUsuario,
  clienteApi,
  extrairErro,
  TIMEOUT_CHAT_MS,
  TIMEOUT_CONSULTA_MS,
  type Resultado,
} from '../../shared/api/cliente';
import { chamar, sinal } from '../../shared/api/requisicao';
import type { PerfilEstudo, Plano, PreferenciasPlano } from '../../shared/api/tipos';
import type { BaseConversa } from '../../shared/lib/conversas';
import type { Avaliacao } from './plano';

export const chavePlano = (usuario: string) => ['plano', usuario] as const;
export const chavePerfil = (usuario: string) => ['perfil', usuario] as const;

export function usePlano(usuario: string) {
  return useQuery<Plano | null, Error>({
    queryKey: chavePlano(usuario),
    queryFn: async () => {
      const { data, error, response } = await clienteApi.GET('/plano', {
        params: { header: cabecalhoUsuario() },
        signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
      });
      if (error || data === undefined) throw new Error(extrairErro(error, response.status));
      return data;
    },
  });
}

export function usePerfil(usuario: string) {
  return useQuery<PerfilEstudo, Error>({
    queryKey: chavePerfil(usuario),
    queryFn: async () => {
      const { data, error, response } = await clienteApi.GET('/perfil', {
        params: { header: cabecalhoUsuario() },
        signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
      });
      if (error || !data) throw new Error(extrairErro(error, response.status));
      return data;
    },
  });
}

export function gerarPlano(
  base: BaseConversa,
  perfil: PerfilEstudo,
  cancelar?: AbortSignal,
): Promise<Resultado<Plano>> {
  return chamar(
    () =>
      clienteApi.POST('/plano', {
        params: { header: cabecalhoUsuario() },
        body: { ...perfil, materiais: base.materiais, usarEdital: base.usarEdital },
        signal: sinal(cancelar, TIMEOUT_CHAT_MS),
      }),
    cancelar,
  );
}

export interface MudancasPlano {
  tempoHoje: (minutos: number | null) => Promise<Resultado<Plano>>;
  fixar: (assuntoId: string, fixado: boolean) => Promise<Resultado<Plano>>;
  marcar: (blocoId: string, feito: boolean, avaliacao: Avaliacao | null) => Promise<Resultado<Plano>>;
  folga: (data: string, folga: boolean) => Promise<Resultado<Plano>>;
  preferencias: (preferencias: PreferenciasPlano) => Promise<Resultado<Plano>>;
}

/** Mudanças no plano salvo: o servidor refaz o cronograma (sem modelo) e devolve o plano novo. */
export function useMudarPlano(usuario: string): MudancasPlano {
  const cliente = useQueryClient();

  return useMemo(() => {
    async function aplicar(fazer: () => Promise<Resultado<Plano>>): Promise<Resultado<Plano>> {
      const resultado = await fazer();
      if (resultado.ok) cliente.setQueryData(chavePlano(usuario), resultado.dados);
      return resultado;
    }
    const cabecalho = () => ({ header: cabecalhoUsuario() });
    const limite = () => AbortSignal.timeout(TIMEOUT_CONSULTA_MS);

    return {
      tempoHoje: (minutos) =>
        aplicar(() =>
          chamar(() => clienteApi.PUT('/plano/hoje', { params: cabecalho(), body: { minutos }, signal: limite() })),
        ),
      fixar: (assuntoId, fixado) =>
        aplicar(() =>
          chamar(() =>
            clienteApi.PUT('/plano/assuntos/{assuntoId}', {
              params: { ...cabecalho(), path: { assuntoId } },
              body: { fixado },
              signal: limite(),
            }),
          ),
        ),
      marcar: (blocoId, feito, avaliacao) =>
        aplicar(() =>
          chamar(() =>
            clienteApi.PUT('/plano/blocos/{blocoId}', {
              params: { ...cabecalho(), path: { blocoId } },
              body: { feito, avaliacao },
              signal: limite(),
            }),
          ),
        ),
      folga: (data, folga) =>
        aplicar(() =>
          chamar(() =>
            clienteApi.PUT('/plano/folgas/{data}', {
              params: { ...cabecalho(), path: { data } },
              body: { folga },
              signal: limite(),
            }),
          ),
        ),
      preferencias: (preferencias) =>
        aplicar(() =>
          chamar(() =>
            clienteApi.PUT('/plano/preferencias', {
              params: cabecalho(),
              body: preferencias,
              signal: limite(),
            }),
          ),
        ),
    };
  }, [cliente, usuario]);
}
