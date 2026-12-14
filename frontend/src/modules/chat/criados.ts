import type { QueryClient } from '@tanstack/react-query';
import type { Cartao } from '../../shared/api/tipos';
import { chavePlano } from '../plano/api';
import { guardarResumo } from '../resumos/resumos';

/**
 * O que o assistente criou chega nos cartões: o resumo vai para a tela Resumos (guardada no navegador),
 * e cadernos e plano recarregam. Devolve os cartões sem o texto do resumo, para a conversa guardada não repeti-lo.
 */
export function receberCriados(usuario: string, cartoes: Cartao[] | undefined, cliente: QueryClient): Cartao[] {
  const lista = cartoes ?? [];
  for (const cartao of lista) {
    if (cartao.tipo === 'resumo' && cartao.resumo) guardarResumo(usuario, cartao.resumo);
  }
  if (lista.some((c) => c.tipo === 'caderno')) void cliente.invalidateQueries({ queryKey: ['cadernos'] });
  if (lista.some((c) => c.tipo === 'plano')) void cliente.invalidateQueries({ queryKey: chavePlano(usuario) });
  return lista.map((c) => (c.resumo ? { ...c, resumo: null } : c));
}
