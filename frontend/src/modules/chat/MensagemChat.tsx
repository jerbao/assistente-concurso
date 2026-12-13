import { Icone } from '../../shared/components/Icone';
import { TextoRico } from '../../shared/components/TextoRico';
import type { FioConversa } from '../../shared/lib/conversas';
import { CartaoCaderno } from './CartaoCaderno';
import { SelosOrigem } from './SelosOrigem';

type Mensagem = FioConversa['mensagens'][number];

export const NOME_ASSISTENTE = 'Assistente';

/** Ícone e nome acima do balão do assistente, como num chat comum. */
function Autor() {
  return (
    <div className="balao-autor">
      <span className="balao-avatar" aria-hidden="true">
        <Icone nome="brilho" />
      </span>
      <span>{NOME_ASSISTENTE}</span>
    </div>
  );
}

function Etiquetas({ msg }: { msg: Mensagem }) {
  const ferramentas = msg.ferramentas ?? [];
  const agentes = msg.agentes ?? [];
  if (!ferramentas.length && !agentes.length && !msg.bloqueio) return null;
  return (
    <div className="etiquetas" aria-label="Como a resposta foi feita">
      {ferramentas.map((nome) => (
        <span key={`f-${nome}`} className="etiqueta">
          Ferramenta · {nome}
        </span>
      ))}
      {agentes.map((nome) => (
        <span key={`a-${nome}`} className="etiqueta">
          Agente · {nome}
        </span>
      ))}
      {msg.bloqueio && <span className="etiqueta bloqueio">Bloqueado · {msg.bloqueio}</span>}
    </div>
  );
}

export function MensagemChat({ msg, aoCopiar }: { msg: Mensagem; aoCopiar: (texto: string) => void }) {
  if (msg.papel === 'usuario') {
    return (
      <article className="linha-chat usuario" aria-label="Você">
        <div className="balao usuario">
          <p>{msg.texto}</p>
        </div>
      </article>
    );
  }
  return (
    <article className="linha-chat assistente" aria-label={NOME_ASSISTENTE}>
      <Autor />
      <div className="balao assistente">
        <TextoRico>{msg.texto}</TextoRico>
      </div>
      <SelosOrigem fontes={msg.fontes} criouCartao={Boolean(msg.cartoes?.length)} />
      {(msg.cartoes ?? []).map((cartao) => (
        <CartaoCaderno key={cartao.id} cartao={cartao} />
      ))}
      <div className="rodape-balao">
        <Etiquetas msg={msg} />
        <button type="button" className="copiar-balao" onClick={() => aoCopiar(msg.texto)}>
          <Icone nome="copiar" /> Copiar
        </button>
      </div>
    </article>
  );
}

/** Balão de "digitando" enquanto a resposta não chega. */
export function Digitando() {
  return (
    <div className="linha-chat assistente" role="status">
      <Autor />
      <div className="balao assistente digitando">
        <span className="pontos" aria-hidden="true">
          <i />
          <i />
          <i />
        </span>
        <span className="sr-only">O assistente está respondendo…</span>
      </div>
    </div>
  );
}

/** Mensagem de abertura quando a conversa está vazia. */
export function BoasVindas({ texto }: { texto: string }) {
  return (
    <div className="linha-chat assistente">
      <Autor />
      <div className="balao assistente">
        <p>{texto}</p>
      </div>
    </div>
  );
}

/** Pílulas de resposta rápida logo abaixo da última fala do assistente. */
export function RespostasRapidas({
  opcoes,
  desativado,
  aoEscolher,
}: {
  opcoes: string[];
  desativado: boolean;
  aoEscolher: (texto: string) => void;
}) {
  if (!opcoes.length) return null;
  return (
    <div className="respostas-rapidas" role="group" aria-label="Respostas rápidas">
      {opcoes.map((texto) => (
        <button key={texto} type="button" className="pilula" disabled={desativado} onClick={() => aoEscolher(texto)}>
          {texto}
        </button>
      ))}
    </div>
  );
}
