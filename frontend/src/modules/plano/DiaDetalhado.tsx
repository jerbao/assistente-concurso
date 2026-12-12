import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { AssuntoPlano, BlocoPlano, DiaPlano } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import {
  AVALIACOES,
  blocosDeEstudo,
  formatarMinutos,
  linhaDoTempo,
  linkDaAcao,
  NOMES_PRIORIDADE,
  relogio,
  rotuloDia,
  TIPOS,
  type Avaliacao,
} from './plano';

const OPCOES_TEMPO = [0, 30, 45, 60, 90, 120, 180, 240];

interface DiaDetalhadoProps {
  dia: DiaPlano;
  ehHoje: boolean;
  /** Dia que ainda não chegou: mostra o plano, mas não deixa marcar como feito. */
  futuro: boolean;
  /** Folga marcada pelo estudante nesta data (e não pelos dias de estudo da semana). */
  folgaMarcada: boolean;
  assuntos: AssuntoPlano[];
  minutosHoje: number | null;
  inicio: number | null;
  ocupado: boolean;
  aoComecar: () => void;
  aoTempoHoje: (minutos: number | null) => void;
  aoMarcar: (bloco: BlocoPlano, feito: boolean, avaliacao: Avaliacao | null) => void;
  aoFolga: (folga: boolean) => void;
}

/** Um dia do plano em linha do tempo: o que fazer, por quanto tempo, por que e com qual ação. */
export function DiaDetalhado({
  dia,
  ehHoje,
  futuro,
  folgaMarcada,
  assuntos,
  minutosHoje,
  inicio,
  ocupado,
  aoComecar,
  aoTempoHoje,
  aoMarcar,
  aoFolga,
}: DiaDetalhadoProps) {
  const [avaliando, setAvaliando] = useState<string | null>(null);
  const rotulo = rotuloDia(dia.data);
  const estudo = blocosDeEstudo(dia);
  const feitos = estudo.filter((b) => b.feito).length;
  const linhas = linhaDoTempo(dia.blocos ?? [], inicio ?? 0);
  const total = dia.totalMinutos ?? 0;

  return (
    <section className="cartao dia-detalhado" aria-labelledby="tituloDia">
      <header className="topo-dia">
        <div>
          <p className="sobre-dia">{ehHoje ? 'Hoje' : rotulo.semana}</p>
          <h2 id="tituloDia">
            <span className="semana-dia">{rotulo.semana}</span> {rotulo.data}
          </h2>
          {dia.foco && <p className="foco-dia">{dia.foco}</p>}
        </div>
        <dl className="numeros-dia">
          <div>
            <dt>Tempo</dt>
            <dd>{dia.folga ? 'folga' : formatarMinutos(total)}</dd>
          </div>
          <div>
            <dt>Feitos</dt>
            <dd>
              {feitos}/{estudo.length}
            </dd>
          </div>
        </dl>
      </header>

      {futuro && (
        <div className="controles-dia">
          {folgaMarcada ? (
            <>
              <span className="nota-folga">Você marcou folga neste dia.</span>
              <Botao variante="discreto" icone="refazer" disabled={ocupado} onClick={() => aoFolga(false)}>
                Desfazer folga
              </Botao>
            </>
          ) : dia.folga ? (
            <span className="nota-folga">Folga pelos seus dias de estudo da semana.</span>
          ) : (
            <>
              <span className="nota-folga">Não vai dar para estudar? O plano passa este dia para frente.</span>
              <Botao variante="discreto" icone="calendario" disabled={ocupado} onClick={() => aoFolga(true)}>
                Folga neste dia
              </Botao>
            </>
          )}
        </div>
      )}

      {ehHoje && (
        <div className="controles-dia">
          <label className="tempo-hoje">
            <span>Tempo hoje</span>
            <select
              className="campo"
              value={minutosHoje === null ? '' : String(minutosHoje)}
              disabled={ocupado}
              onChange={(e) => aoTempoHoje(e.target.value === '' ? null : Number(e.target.value))}
            >
              <option value="">Como no plano</option>
              {OPCOES_TEMPO.map((m) => (
                <option key={m} value={m}>
                  {m === 0 ? 'Folga hoje' : formatarMinutos(m)}
                </option>
              ))}
            </select>
          </label>
          {!dia.folga &&
            estudo.length > 0 &&
            (inicio === null ? (
              <Botao variante="primario" icone="relogio" onClick={aoComecar}>
                Começar o dia
              </Botao>
            ) : (
              <span className="inicio-dia">
                <Icone nome="relogio" /> Começou às <strong>{relogio(inicio)}</strong>
                <button type="button" className="botao-texto" onClick={aoComecar}>
                  Recomeçar agora
                </button>
              </span>
            ))}
        </div>
      )}

      {dia.folga || !estudo.length ? (
        <p className="dia-vazio">
          {dia.folga ? 'Dia de descanso. Amanhã o plano continua de onde parou.' : 'Nada marcado para este dia.'}
        </p>
      ) : (
        <ol className="linha-tempo" aria-label={`Blocos de ${rotulo.semana}, ${rotulo.data}`}>
          {linhas.map(({ bloco, inicio: comeco, fim }) =>
            bloco.tipo === 'pausa' ? (
              <li key={bloco.id} className="linha pausa">
                <span className="hora">{relogio(comeco)}</span>
                <span className="marco" aria-hidden="true" />
                <span className="texto-pausa">
                  <Icone nome="relogio" /> Pausa de {formatarMinutos(bloco.minutos)}
                </span>
              </li>
            ) : (
              <BlocoLinha
                key={bloco.id}
                bloco={bloco}
                comeco={comeco}
                fim={fim}
                assunto={assuntos.find((a) => a.id === bloco.assuntoId)}
                futuro={futuro}
                avaliando={avaliando === bloco.id}
                ocupado={ocupado}
                aoAvaliar={setAvaliando}
                aoMarcar={(feito, avaliacao) => {
                  setAvaliando(null);
                  aoMarcar(bloco, feito, avaliacao);
                }}
              />
            ),
          )}
        </ol>
      )}
      {!ehHoje && inicio === null && !dia.folga && estudo.length > 0 && (
        <p className="nota">Horários contados a partir do começo do estudo do dia.</p>
      )}
    </section>
  );
}

interface BlocoLinhaProps {
  bloco: BlocoPlano;
  comeco: number;
  fim: number;
  assunto: AssuntoPlano | undefined;
  futuro: boolean;
  avaliando: boolean;
  ocupado: boolean;
  aoAvaliar: (id: string | null) => void;
  aoMarcar: (feito: boolean, avaliacao: Avaliacao | null) => void;
}

function BlocoLinha({ bloco, comeco, fim, assunto, futuro, avaliando, ocupado, aoAvaliar, aoMarcar }: BlocoLinhaProps) {
  const tipo = TIPOS[bloco.tipo];
  const arquivos = [...new Set((assunto?.fontes ?? []).map((f) => f.arquivo))];
  const acao = bloco.acao ? linkDaAcao(bloco.acao, arquivos) : null;
  const feito = bloco.feito ?? false;
  const idTitulo = `bloco-${bloco.id}`;

  return (
    <li className={`linha bloco tipo-${bloco.tipo}${feito ? ' feito' : ''}`} aria-labelledby={idTitulo}>
      <span className="hora">
        {relogio(comeco)}
        <small>{relogio(fim)}</small>
      </span>
      <span className="marco" aria-hidden="true">
        <Icone nome={tipo.icone} />
      </span>
      <article className="corpo-bloco">
        <header>
          <label className="marcar-bloco" style={futuro ? { visibility: 'hidden' } : undefined}>
            <input
              type="checkbox"
              checked={feito}
              disabled={ocupado}
              onChange={() => (feito ? aoMarcar(false, null) : aoAvaliar(avaliando ? null : bloco.id))}
              aria-describedby={idTitulo}
            />
            <span className="sr-only">{feito ? 'Desmarcar como feito' : 'Marcar como feito'}</span>
          </label>
          <span className={`chip-tipo tipo-${bloco.tipo}`}>{tipo.nome}</span>
          <h3 id={idTitulo}>{bloco.assunto}</h3>
          <span className="duracao-bloco">
            {formatarMinutos(bloco.minutos)}
            {bloco.duracao && <small> · {bloco.duracao === 'medio' ? 'médio' : bloco.duracao}</small>}
          </span>
        </header>
        {bloco.objetivo && <p className="objetivo-bloco">{bloco.objetivo}</p>}
        <footer>
          {bloco.prioridade && (
            <span className={`chip-prioridade ${bloco.prioridade}`}>
              Prioridade {NOMES_PRIORIDADE[bloco.prioridade].toLowerCase()}
            </span>
          )}
          {bloco.motivo && <span className="motivo-bloco">{bloco.motivo}</span>}
          {feito && bloco.avaliacao && (
            <span className="avaliado">Você achou {AVALIACOES.find((a) => a.valor === bloco.avaliacao)?.nome.toLowerCase()}</span>
          )}
          {acao && !feito && (
            <Link className="botao acao-bloco" to={acao.para}>
              <Icone nome={tipo.icone} /> {acao.rotulo}
            </Link>
          )}
        </footer>
        {avaliando && (
          <div className="avaliar-bloco" role="group" aria-label="Como foi este bloco?">
            <span>Como foi?</span>
            {AVALIACOES.map((a) => (
              <button
                key={a.valor}
                type="button"
                className={`chip-avaliacao ${a.valor}`}
                disabled={ocupado}
                onClick={() => aoMarcar(true, a.valor)}
              >
                {a.nome}
              </button>
            ))}
            <button type="button" className="botao-texto" onClick={() => aoAvaliar(null)}>
              Cancelar
            </button>
          </div>
        )}
      </article>
    </li>
  );
}
