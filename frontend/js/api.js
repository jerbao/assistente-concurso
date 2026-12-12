// Chamadas à API (mesma origem). Nunca lança: devolve {ok, dados, erro} para a tela mostrar.

import { usuarioAtual } from './estado.js';

// O nginx do frontend repassa /api/ para o backend (mesma origem, sem CORS).
export const BASE_API = '/api';
export const TIMEOUT_CONSULTA_MS = 30_000;
export const TIMEOUT_CHAT_MS = 180_000;
export const TIMEOUT_EXTRACAO_MS = 300_000;

/**
 * @typedef {{ok: true, dados: any} | {ok: false, erro: string}} Resultado
 */

function detalheErro(status, corpo) {
  const detalhe = corpo?.detail;
  if (Array.isArray(detalhe)) return 'Dados inválidos: confira os campos.';
  if (typeof detalhe === 'string' && detalhe) return detalhe;
  return `Erro ${status}.`;
}

/**
 * @param {'GET'|'POST'} metodo
 * @param {string} caminho  ex.: '/chat'
 * @param {{json?: unknown, form?: FormData, timeout?: number}} [opcoes]
 * @returns {Promise<Resultado>} GET 404 vira {ok: true, dados: null} ("não existe").
 */
export async function chamar(metodo, caminho, { json, form, timeout = TIMEOUT_CONSULTA_MS } = {}) {
  const cabecalhos = { 'X-Usuario': usuarioAtual() };
  let corpo;
  if (json !== undefined) {
    cabecalhos['Content-Type'] = 'application/json';
    corpo = JSON.stringify(json);
  } else if (form) {
    corpo = form;
  }
  let resposta;
  try {
    resposta = await fetch(`${BASE_API}${caminho}`, { method: metodo, headers: cabecalhos, body: corpo, signal: AbortSignal.timeout(timeout) });
  } catch (erro) {
    const demorou = erro?.name === 'TimeoutError';
    return { ok: false, erro: demorou ? 'A API demorou demais para responder. Tente de novo.' : 'Não consegui falar com a API. Ela está rodando?' };
  }
  if (resposta.status === 404 && metodo === 'GET') return { ok: true, dados: null };
  let dados = null;
  try {
    dados = await resposta.json();
  } catch {
    dados = null;
  }
  if (!resposta.ok) return { ok: false, erro: detalheErro(resposta.status, dados) };
  return { ok: true, dados };
}

export function enviarPdf(arquivo, tipo) {
  const form = new FormData();
  form.append('arquivo', arquivo, arquivo.name);
  form.append('tipo', tipo);
  return chamar('POST', '/material', { form, timeout: TIMEOUT_EXTRACAO_MS });
}
