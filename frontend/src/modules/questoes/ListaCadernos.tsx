import { Link } from 'react-router-dom';
import type { ResumoCaderno } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Alerta } from '../../shared/components/UI';
import { formatarData } from '../../shared/lib/datas';
import {
  NOMES_DIFICULDADE,
  NOMES_TIPO,
  percentual,
  resumoAssunto,
  resumoBase,
  type Dificuldade,
  type TipoQuestao,
} from './prova';

function CartaoCaderno({ caderno }: { caderno: ResumoCaderno }) {
  const { configuracao: c, total, respondidas, acertos } = caderno;
  const taxa = percentual(acertos, respondidas);
  const emBranco = total - respondidas;
  return (
    <li>
      <Link to={`/questoes/${caderno.id}`} className="cartao-caderno">
        <span className="cartao-caderno-topo">
          <strong>{caderno.nome}</strong>
          <span className="selos-caderno">
            <span>{NOMES_TIPO[c.tipo as TipoQuestao]}</span>
            <span>{NOMES_DIFICULDADE[c.dificuldade as Dificuldade]}</span>
          </span>
        </span>
        <span className="cartao-caderno-meta">
          {resumoAssunto(c.assunto) !== caderno.nome && <>{resumoAssunto(c.assunto)} · </>}
          {resumoBase(c.materiais, c.usarEdital)}
          {caderno.banca ? ` · estilo ${caderno.banca}` : ''}
        </span>
        <span
          className="barra-caderno"
          role="img"
          aria-label={`${acertos} certas, ${respondidas - acertos} erradas e ${emBranco} em branco de ${total}`}
        >
          <span className="certas" style={{ flexGrow: acertos }} />
          <span className="erradas" style={{ flexGrow: respondidas - acertos }} />
          <span className="branco" style={{ flexGrow: emBranco }} />
        </span>
        <span className="cartao-caderno-numeros">
          <span>
            <strong>{respondidas}</strong>/{total} feitas
          </span>
          <span className={taxa === null ? '' : taxa >= 70 ? 'bom' : taxa < 50 ? 'ruim' : ''}>
            {taxa === null ? 'sem respostas' : `${taxa}% de acerto`}
          </span>
          <span className="nota sem-topo">atualizado {formatarData(caderno.atualizadoEm.slice(0, 10))}</span>
        </span>
      </Link>
    </li>
  );
}

export function ListaCadernos({
  cadernos,
  carregando,
  erro,
}: {
  cadernos: ResumoCaderno[];
  carregando: boolean;
  erro: string | null;
}) {
  if (erro) return <Alerta tipo="erro">Não consegui carregar seus cadernos: {erro}</Alerta>;
  if (carregando) {
    return (
      <section className="cartao" aria-busy="true">
        <p className="nota sem-topo">Carregando seus cadernos…</p>
      </section>
    );
  }
  if (!cadernos.length) {
    return (
      <section className="cartao vazio-cadernos">
        <Icone nome="questoes" />
        <h2 className="titulo-etapa">Nenhum caderno ainda</h2>
        <p className="nota sem-topo">
          Um caderno guarda as questões de um assunto: você resolve, volta depois, gera mais e acompanha o desempenho.
        </p>
        <Link to="/questoes/novo" className="botao primario espaco-topo">
          <Icone nome="mais" />
          <span>Criar o primeiro caderno</span>
        </Link>
      </section>
    );
  }
  return (
    <ul className="lista-cadernos" aria-label="Seus cadernos">
      {cadernos.map((c) => (
        <CartaoCaderno key={c.id} caderno={c} />
      ))}
    </ul>
  );
}
