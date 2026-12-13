import createClient from 'openapi-fetch';
import type { paths } from './schema';
import type { RespostaUploadMaterial } from './tipos';
import { lerUsuario } from '../lib/usuario';

export const BASE_API = '/api';
export const TIMEOUT_CONSULTA_MS = 30_000;
// Gerar um caderno pelo chat (agente + geração em lotes) pode passar de 3 min; o nginx corta em 330 s.
export const TIMEOUT_CHAT_MS = 300_000;
// folga sobre os 300 s do backend, que viram 504: a tela não desiste antes dele
export const TIMEOUT_EXTRACAO_MS = 330_000;
export const INTERVALO_TAREFA_MS = 2_000;

export type Resultado<T> = { ok: true; dados: T } | { ok: false; erro: string };

export const clienteApi = createClient<paths>({ baseUrl: BASE_API });

export function extrairErro(erro: unknown, status?: number): string {
  if (erro && typeof erro === 'object' && 'detail' in erro) {
    const detail = (erro as { detail?: unknown }).detail;
    if (Array.isArray(detail)) return 'Dados inválidos: confira os campos.';
    if (typeof detail === 'string' && detail) return detail;
  }
  return status ? `Erro ${status}.` : 'Não consegui falar com a API. Ela está rodando?';
}

export function cabecalhoUsuario(): { 'X-Usuario': string } {
  return { 'X-Usuario': lerUsuario() };
}

export async function enviarPdf(
  arquivo: File,
  tipo: 'edital',
): Promise<Resultado<{ tarefa: string }>>;
export async function enviarPdf(
  arquivo: File,
  tipo: 'material',
): Promise<Resultado<RespostaUploadMaterial>>;
export async function enviarPdf(
  arquivo: File,
  tipo: 'edital' | 'material',
): Promise<Resultado<{ tarefa: string } | RespostaUploadMaterial>> {
  const form = new FormData();
  form.append('arquivo', arquivo);
  form.append('tipo', tipo);

  let resposta: Response;
  try {
    resposta = await fetch(`${BASE_API}/material`, {
      method: 'POST',
      headers: cabecalhoUsuario(),
      body: form,
      signal: AbortSignal.timeout(TIMEOUT_EXTRACAO_MS),
    });
  } catch (erro) {
    const demorou = erro instanceof Error && erro.name === 'TimeoutError';
    return {
      ok: false,
      erro: demorou
        ? 'A API demorou demais para responder. Tente de novo.'
        : 'Não consegui falar com a API. Ela está rodando?',
    };
  }

  let dados: unknown = null;
  try {
    dados = await resposta.json();
  } catch {
    /* corpo vazio */
  }
  if (!resposta.ok) {
    return { ok: false, erro: extrairErro(dados, resposta.status) };
  }
  return { ok: true, dados: dados as { tarefa: string } | RespostaUploadMaterial };
}

export async function aguardarTarefa<T>(
  tarefa: string,
  limiteMs = TIMEOUT_EXTRACAO_MS,
  intervaloMs = INTERVALO_TAREFA_MS,
  aoMudar?: (status: 'fila' | 'rodando') => void,
): Promise<Resultado<T>> {
  const fim0 = () => Date.now() + limiteMs;
  let fim = fim0();
  while (Date.now() < fim) {
    await new Promise((pronto) => setTimeout(pronto, intervaloMs));
    try {
      const { data, error, response } = await clienteApi.GET('/tarefas/{tarefaId}', {
        params: { header: cabecalhoUsuario(), path: { tarefaId: tarefa } },
        signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
      });
      if (response.status === 429 || response.status === 503) continue;
      if (error || !data) return { ok: false, erro: extrairErro(error, response.status) };
      // como no backend, o prazo só corre depois que a tarefa sai da fila
      if (data.status === 'fila') fim = fim0();
      if (data.status === 'fila' || data.status === 'rodando') aoMudar?.(data.status);
      if (data.status === 'pronta') return { ok: true, dados: data.resultado as T };
      if (data.status === 'erro') return { ok: false, erro: data.erro || extrairErro(null, data.codigo ?? undefined) };
    } catch {
      // a tarefa segue no backend: um soluço de rede não pode fazer o usuário perdê-la
      continue;
    }
  }
  return { ok: false, erro: 'A API demorou demais para responder. Tente de novo.' };
}

export async function removerMaterial(arquivo: string): Promise<Resultado<{ arquivo: string; trechosRemovidos: number }>> {
  try {
    const { data, error, response } = await clienteApi.DELETE('/material', {
      params: { header: cabecalhoUsuario(), query: { arquivo } },
      signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
    });
    if (error || !data) return { ok: false, erro: extrairErro(error, response.status) };
    return { ok: true, dados: data };
  } catch {
    return { ok: false, erro: 'Não consegui falar com a API. Ela está rodando?' };
  }
}
