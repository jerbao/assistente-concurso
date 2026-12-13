import type { AprovacaoPendente, Cartao, FonteResposta } from '../api/tipos';

export type ModoId = 'duvidas' | 'plano' | 'resumos' | 'questoes';

export interface BaseConversa {
  materiais: string[];
  usarEdital: boolean;
  usarLeis?: boolean;
}

/** Nova base com os materiais acrescentados (sem repetir); sem base, começa uma só com eles. */
export function comMateriais(base: BaseConversa | null, novos: { arquivo: string }[]): BaseConversa {
  const atual = base ?? { materiais: [], usarEdital: false };
  const materiais = [...new Set([...atual.materiais, ...novos.map((m) => m.arquivo)])];
  return { ...atual, materiais };
}

export interface MensagemChat {
  papel: 'usuario' | 'assistente';
  texto: string;
  ferramentas?: string[];
  agentes?: string[];
  bloqueio?: string | null;
  /** Atalhos para o que a conversa criou (ex.: caderno); conversas antigas não têm. */
  cartoes?: Cartao[];
  /** De onde veio a informação; conversas antigas não têm. */
  fontes?: FonteResposta[];
}

export interface FioConversa {
  id: string;
  mensagens: MensagemChat[];
  aprovacao: AprovacaoPendente | null;
  base: BaseConversa | null;
}

const LIMITE_MENSAGENS = 200;

function chave(usuario: string): string {
  return `meuEdital:conversas:${usuario}`;
}

/** A geração estourou o tempo no navegador mas pode ter terminado no servidor: não deixa aprovar de novo. */
export function encerrarAprovacao(fio: FioConversa): FioConversa {
  return { ...fio, aprovacao: null };
}

export function novoFio(): FioConversa {
  return { id: crypto.randomUUID(), mensagens: [], aprovacao: null, base: null };
}

function lerTodos(usuario: string): Partial<Record<ModoId, FioConversa>> {
  try {
    const dados = JSON.parse(localStorage.getItem(chave(usuario)) ?? '{}');
    return dados && typeof dados === 'object' ? dados : {};
  } catch {
    return {};
  }
}

export function lerFio(usuario: string, modo: ModoId): FioConversa {
  const fio = lerTodos(usuario)[modo];
  return fio && Array.isArray(fio.mensagens) ? fio : novoFio();
}

export function gravarFio(usuario: string, modo: ModoId, fio: FioConversa): boolean {
  const mensagens = fio.mensagens.slice(-LIMITE_MENSAGENS);
  try {
    localStorage.setItem(chave(usuario), JSON.stringify({ ...lerTodos(usuario), [modo]: { ...fio, mensagens } }));
    return true;
  } catch {
    return false;
  }
}

export function resumoBase(base: BaseConversa): string {
  const partes: string[] = [];
  if (base.usarLeis) partes.push('leis base');
  if (base.usarEdital) partes.push('edital');
  const total = base.materiais.length;
  if (total === 1) partes.push(base.materiais[0]);
  else if (total > 1) partes.push(`${total} materiais`);
  return partes.length ? partes.join(' + ') : 'sem material (respostas gerais)';
}
