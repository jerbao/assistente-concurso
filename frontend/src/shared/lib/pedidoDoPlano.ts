import type { BaseConversa } from './conversas';

/** O que o plano manda pelo link de um bloco: assunto, PDFs e, para questões, quantidade e dificuldade. */
export interface PedidoDoPlano {
  assunto: string;
  arquivos: string[];
  quantidade: number | null;
  dificuldade: 'facil' | 'medio' | 'dificil' | null;
}

const DIFICULDADES = ['facil', 'medio', 'dificil'] as const;
const LIMITE_ASSUNTO = 200;

/** Lê e valida os parâmetros do link; nada vindo da URL entra sem conferência. */
export function lerPedidoDoPlano(busca: URLSearchParams): PedidoDoPlano | null {
  const assunto = (busca.get('assunto') ?? '').trim().slice(0, LIMITE_ASSUNTO);
  if (!assunto) return null;
  const quantidade = Number(busca.get('quantidade'));
  const dificuldade = busca.get('dificuldade');
  return {
    assunto,
    arquivos: busca.getAll('arquivo').filter((a) => a && !a.includes('/') && !a.includes('\\')),
    quantidade: Number.isInteger(quantidade) && quantidade > 0 ? quantidade : null,
    dificuldade: DIFICULDADES.find((d) => d === dificuldade) ?? null,
  };
}

/** Base já marcada com os PDFs do assunto; sem PDFs, deixa a escolha com o estudante. */
export function baseDoPedido(pedido: PedidoDoPlano | null): BaseConversa | null {
  return pedido?.arquivos.length ? { materiais: pedido.arquivos, usarEdital: false } : null;
}
