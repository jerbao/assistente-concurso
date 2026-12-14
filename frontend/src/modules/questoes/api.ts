import { useQuery } from '@tanstack/react-query';
import {
  cabecalhoUsuario,
  clienteApi,
  TIMEOUT_CHAT_MS,
  TIMEOUT_CONSULTA_MS,
  extrairErro,
  type Resultado,
} from '../../shared/api/cliente';
import { chamar, erroDeRede, sinal } from '../../shared/api/requisicao';
import type {
  AvaliacaoQuestao,
  Caderno,
  Correcao,
  Disciplina,
  ReporteQuestao,
  ResumoCaderno,
} from '../../shared/api/tipos';
import type { BaseConversa } from '../../shared/lib/conversas';
import type { ConfiguracaoProva } from './prova';

export const chaveCadernos = (usuario: string) => ['cadernos', usuario] as const;
export const chaveCaderno = (usuario: string, id: string) => ['cadernos', usuario, id] as const;

export function useCadernos(usuario: string) {
  return useQuery<ResumoCaderno[], Error>({
    queryKey: chaveCadernos(usuario),
    queryFn: async () => {
      const r = await chamar(() =>
        clienteApi.GET('/cadernos', {
          params: { header: cabecalhoUsuario() },
          signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
        }),
      );
      if (!r.ok) throw new Error(r.erro);
      return r.dados;
    },
  });
}

/** Assuntos de cada PDF marcado, no formato das disciplinas do edital: um grupo por PDF, para o mesmo seletor.
 *  A primeira vez de cada PDF chama o modelo (até ~1 min); depois vem do cache do servidor. */
export function useTopicosDoMaterial(usuario: string, materiais: string[]) {
  return useQuery<Disciplina[], Error>({
    queryKey: ['topicosMaterial', usuario, [...materiais].sort()],
    enabled: materiais.length > 0,
    staleTime: 5 * 60_000,
    retry: false,
    queryFn: async () => {
      const r = await chamar(() =>
        clienteApi.POST('/cadernos/topicos', {
          params: { header: cabecalhoUsuario() },
          body: { materiais },
          signal: sinal(undefined, TIMEOUT_CHAT_MS),
        }),
      );
      if (!r.ok) throw new Error(r.erro);
      return r.dados.map(({ arquivo, topicos }) => ({ nome: arquivo, topicos }));
    },
  });
}

export function useCaderno(usuario: string, id: string) {
  return useQuery<Caderno, Error>({
    queryKey: chaveCaderno(usuario, id),
    queryFn: async () => {
      const r = await chamar(() =>
        clienteApi.GET('/cadernos/{cadernoId}', {
          params: { header: cabecalhoUsuario(), path: { cadernoId: id } },
          signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
        }),
      );
      if (!r.ok) throw new Error(r.erro);
      return r.dados;
    },
  });
}

export function criarCaderno(
  base: BaseConversa,
  configuracao: ConfiguracaoProva,
  cancelar: AbortSignal,
): Promise<Resultado<Caderno>> {
  return chamar(
    () =>
      clienteApi.POST('/cadernos', {
        params: { header: cabecalhoUsuario() },
        body: { ...configuracao, materiais: base.materiais, usarEdital: base.usarEdital },
        signal: sinal(cancelar, TIMEOUT_CHAT_MS),
      }),
    cancelar,
  );
}

export interface Cobertura {
  cobertos: string[];
  semMaterial: string[];
}

/** Antes de gerar: quais tópicos o material marcado cobre (só busca, sem chamar o modelo). */
export function conferirCobertura(
  base: BaseConversa,
  assunto: string,
  cancelar: AbortSignal,
): Promise<Resultado<Cobertura>> {
  return chamar(
    () =>
      clienteApi.POST('/cadernos/cobertura', {
        params: { header: cabecalhoUsuario() },
        body: { assunto, materiais: base.materiais },
        signal: sinal(cancelar, TIMEOUT_CONSULTA_MS),
      }),
    cancelar,
  );
}

export function gerarMaisQuestoes(id: string, quantidade: number, cancelar: AbortSignal): Promise<Resultado<Caderno>> {
  return chamar(
    () =>
      clienteApi.POST('/cadernos/{cadernoId}/questoes', {
        params: { header: cabecalhoUsuario(), path: { cadernoId: id } },
        body: { quantidade },
        signal: sinal(cancelar, TIMEOUT_CHAT_MS),
      }),
    cancelar,
  );
}

export function responderQuestao(id: string, questaoId: string, alternativa: number): Promise<Resultado<Correcao>> {
  return chamar(() =>
    clienteApi.POST('/cadernos/{cadernoId}/questoes/{questaoId}/resposta', {
      params: { header: cabecalhoUsuario(), path: { cadernoId: id, questaoId } },
      body: { alternativa },
      signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
    }),
  );
}

export function verTextoQuestao(
  id: string,
  questaoId: string,
  campo: 'dica' | 'resolucao',
): Promise<Resultado<{ texto: string }>> {
  const params = { header: cabecalhoUsuario(), path: { cadernoId: id, questaoId } };
  const signal = sinal(undefined, TIMEOUT_CONSULTA_MS);
  return chamar(() =>
    campo === 'dica'
      ? clienteApi.GET('/cadernos/{cadernoId}/questoes/{questaoId}/dica', { params, signal })
      : clienteApi.GET('/cadernos/{cadernoId}/questoes/{questaoId}/resolucao', { params, signal }),
  );
}

export function renomearCaderno(id: string, nome: string): Promise<Resultado<ResumoCaderno>> {
  return chamar(() =>
    clienteApi.PATCH('/cadernos/{cadernoId}', {
      params: { header: cabecalhoUsuario(), path: { cadernoId: id } },
      body: { nome },
      signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
    }),
  );
}

export async function apagarCaderno(id: string): Promise<Resultado<null>> {
  try {
    const { error, response } = await clienteApi.DELETE('/cadernos/{cadernoId}', {
      params: { header: cabecalhoUsuario(), path: { cadernoId: id } },
      signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
    });
    if (error || !response.ok) return { ok: false, erro: extrairErro(error, response.status) };
    return { ok: true, dados: null };
  } catch (erro) {
    return { ok: false, erro: erroDeRede(erro, false) };
  }
}

export function avaliarQuestao(
  id: string,
  questaoId: string,
  avaliacao: AvaliacaoQuestao,
): Promise<Resultado<{ avaliacao?: AvaliacaoQuestao }>> {
  return chamar(() =>
    clienteApi.PUT('/cadernos/{cadernoId}/questoes/{questaoId}/avaliacao', {
      params: { header: cabecalhoUsuario(), path: { cadernoId: id, questaoId } },
      body: { avaliacao },
      signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
    }),
  );
}

export function reportarQuestao(
  id: string,
  questaoId: string,
  reporte: ReporteQuestao,
): Promise<Resultado<{ status: string }>> {
  return chamar(() =>
    clienteApi.POST('/cadernos/{cadernoId}/questoes/{questaoId}/reporte', {
      params: { header: cabecalhoUsuario(), path: { cadernoId: id, questaoId } },
      body: reporte,
      signal: sinal(undefined, TIMEOUT_CONSULTA_MS),
    }),
  );
}
