import { Link } from 'react-router-dom';
import type { Cartao } from '../../shared/api/tipos';
import { Icone, type NomeIcone } from '../../shared/components/Icone';

interface Aparencia {
  destino: string;
  icone: NomeIcone;
  rotulo: string;
  total: string;
}

function plural(n: number, um: string, varios: string): string {
  return `${n} ${n === 1 ? um : varios}`;
}

function aparencia(cartao: Cartao): Aparencia {
  if (cartao.tipo === 'resumo') {
    return {
      destino: `/resumos/${encodeURIComponent(cartao.id)}`,
      icone: 'documento',
      rotulo: 'Resumo pronto',
      total: plural(cartao.total, 'seção', 'seções'),
    };
  }
  if (cartao.tipo === 'plano') {
    const foco = cartao.prioridades?.length ? ` · foco em ${cartao.prioridades.join(', ')}` : '';
    return {
      destino: '/plano',
      icone: 'calendario',
      rotulo: 'Plano pronto',
      total: `${plural(cartao.total, 'dia de estudo', 'dias de estudo')}${foco}`,
    };
  }
  return {
    destino: `/questoes/${encodeURIComponent(cartao.id)}`,
    icone: 'questoes',
    rotulo: 'Caderno pronto',
    total: plural(cartao.total, 'questão', 'questões'),
  };
}

/** Atalho para o que o assistente acabou de criar: caderno, resumo ou plano. */
export function CartaoCaderno({ cartao }: { cartao: Cartao }) {
  const { destino, icone, rotulo, total } = aparencia(cartao);
  return (
    <Link className="cartao-chat-caderno" to={destino}>
      <span className="cartao-chat-caderno-icone" aria-hidden="true">
        <Icone nome={icone} />
      </span>
      <span className="cartao-chat-caderno-corpo">
        <span className="cartao-chat-caderno-rotulo">{rotulo}</span>
        <strong className="cartao-chat-caderno-titulo">{cartao.titulo}</strong>
        <span className="cartao-chat-caderno-total">{total}</span>
      </span>
      <span className="cartao-chat-caderno-acao">
        Abrir <span aria-hidden="true">→</span>
      </span>
    </Link>
  );
}
