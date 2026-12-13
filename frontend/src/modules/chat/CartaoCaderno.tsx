import { Link } from 'react-router-dom';
import type { Cartao } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';

/** Atalho para o caderno que o assistente acabou de criar. */
export function CartaoCaderno({ cartao }: { cartao: Cartao }) {
  return (
    <Link className="cartao-chat-caderno" to={`/questoes/${encodeURIComponent(cartao.id)}`}>
      <span className="cartao-chat-caderno-icone" aria-hidden="true">
        <Icone nome="questoes" />
      </span>
      <span className="cartao-chat-caderno-corpo">
        <span className="cartao-chat-caderno-rotulo">Caderno pronto</span>
        <strong className="cartao-chat-caderno-titulo">{cartao.titulo}</strong>
        <span className="cartao-chat-caderno-total">
          {cartao.total} {cartao.total === 1 ? 'questão' : 'questões'}
        </span>
      </span>
      <span className="cartao-chat-caderno-acao">
        Abrir <span aria-hidden="true">→</span>
      </span>
    </Link>
  );
}
