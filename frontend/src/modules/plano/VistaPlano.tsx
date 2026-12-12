import { Link } from 'react-router-dom';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import { diasAte, formatarData } from '../../shared/lib/datas';
import {
  chaveItem,
  formatarMinutos,
  hojeIso,
  NOMES_ATIVIDADE,
  rotuloDia,
  totalItens,
  type PlanoGuardado,
} from './plano';

export function VistaPlano({
  guardado,
  aoAlternar,
  aoRefazer,
}: {
  guardado: PlanoGuardado;
  aoAlternar: (chave: string) => void;
  aoRefazer: () => void;
}) {
  const { plano, feitos } = guardado;
  const hoje = hojeIso();
  const total = totalItens(plano);
  const prontos = feitos.length;
  const fracao = total ? prontos / total : 0;
  const diasProva = plano.dataProva ? diasAte(plano.dataProva) : null;

  return (
    <div className="vista-plano">
      <section className="cartao resumo-plano" aria-label="Resumo do plano">
        <dl className="numeros-plano">
          <div>
            <dt>Prova</dt>
            <dd>
              {plano.dataProva ? formatarData(plano.dataProva) : 'sem data'}
              {diasProva !== null && diasProva >= 0 && <small> · faltam {diasProva} dias</small>}
            </dd>
          </div>
          <div>
            <dt>Ritmo</dt>
            <dd>{plano.horasSemana}h por semana</dd>
          </div>
          <div>
            <dt>Base</dt>
            <dd>{plano.origem === 'edital' ? 'Edital' : 'Meus PDFs'}</dd>
          </div>
        </dl>
        <div className="progresso-plano">
          <div
            className="barra-progresso"
            role="progressbar"
            aria-label="Itens feitos"
            aria-valuemin={0}
            aria-valuemax={total}
            aria-valuenow={prontos}
          >
            <div style={{ transform: `scaleX(${fracao})` }} />
          </div>
          <small>
            {prontos} de {total} feitos
          </small>
        </div>
        <div className="fila">
          <Botao icone="refazer" onClick={aoRefazer}>
            Novo plano
          </Botao>
          <Link className="botao" to="/questoes/novo">
            <Icone nome="questoes" /> Fazer questões
          </Link>
        </div>
      </section>

      {plano.revisoes.length > 0 && (
        <section className="cartao revisoes-plano" aria-labelledby="tituloRevisoes">
          <h2 id="tituloRevisoes" className="titulo-etapa">
            <Icone nome="repetir" /> Revisões pendentes
          </h2>
          <p className="nota sem-topo">Assuntos que você errou nas questões e já passaram do dia de revisar.</p>
          <ul className="lista-revisoes">
            {plano.revisoes.map((r) => (
              <li key={r.topico}>
                {r.topico} <small>desde {formatarData(r.dia)}</small>
              </li>
            ))}
          </ul>
        </section>
      )}

      <ol className="semanas-plano">
        {plano.semanas.map((semana) => (
          <li key={semana.numero} className="cartao semana-plano">
            <header>
              <h2>
                Semana {semana.numero}{' '}
                <small>
                  {formatarData(semana.inicio)} a {formatarData(semana.fim)}
                </small>
              </h2>
              <span className="carga-semana">{formatarMinutos(semana.totalMinutos)}</span>
            </header>
            {semana.foco && <p className="foco-semana">{semana.foco}</p>}
            <ol className="dias-plano">
              {semana.dias.map((dia) => {
                const rotulo = rotuloDia(dia.data);
                const ehHoje = dia.data === hoje;
                return (
                  <li key={dia.data} className={`dia-plano${ehHoje ? ' hoje' : ''}`} aria-current={ehHoje ? 'date' : undefined}>
                    <div className="dia-rotulo">
                      <strong>{ehHoje ? 'Hoje' : rotulo.semana}</strong>
                      <small>{rotulo.data}</small>
                    </div>
                    <ul className="itens-dia">
                      {dia.itens.map((item, i) => {
                        const chave = chaveItem(dia.data, i);
                        const feito = feitos.includes(chave);
                        return (
                          <li key={chave} className={feito ? 'feito' : undefined}>
                            <label>
                              <input type="checkbox" checked={feito} onChange={() => aoAlternar(chave)} />
                              <span className="topico-item">{item.topico}</span>
                              <span className={`atividade ${item.atividade}`}>{NOMES_ATIVIDADE[item.atividade]}</span>
                              <span className="minutos-item">{formatarMinutos(item.minutos)}</span>
                            </label>
                          </li>
                        );
                      })}
                    </ul>
                  </li>
                );
              })}
            </ol>
          </li>
        ))}
      </ol>

      {plano.dicas.length > 0 && (
        <section className="cartao dicas-plano" aria-labelledby="tituloDicas">
          <h2 id="tituloDicas" className="titulo-etapa">
            Dicas
          </h2>
          <ul>
            {plano.dicas.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
