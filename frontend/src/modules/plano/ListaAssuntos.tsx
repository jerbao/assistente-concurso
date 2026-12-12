import type { AssuntoPlano } from '../../shared/api/tipos';
import { NOMES_PRIORIDADE } from './plano';

interface ListaAssuntosProps {
  assuntos: AssuntoPlano[];
  ocupado: boolean;
  aoFixar: (assunto: AssuntoPlano, fixado: boolean) => void;
}

/** Assuntos do plano do mais ao menos urgente, com o porquê; fixar põe o assunto no topo. */
export function ListaAssuntos({ assuntos, ocupado, aoFixar }: ListaAssuntosProps) {
  return (
    <section className="cartao lista-assuntos" aria-labelledby="tituloAssuntos">
      <h2 id="tituloAssuntos">Prioridades</h2>
      <p className="nota sem-topo">
        Calculadas pelos seus erros, revisões vencidas, dificuldades e peso no edital. Fixe um assunto para ele vir
        primeiro.
      </p>
      <ol>
        {assuntos.map((assunto) => {
          const fixado = assunto.fixado ?? false;
          const fontes = (assunto.fontes ?? []).map(
            (f) =>
              `${f.arquivo.replace(/\.pdf$/i, "")}, p. ${f.paginaInicio}${f.paginaFim > f.paginaInicio ? `–${f.paginaFim}` : ''}`,
          );
          return (
            <li key={assunto.id} className={`assunto ${assunto.prioridade}${fixado ? ' fixado' : ''}`}>
              <div className="pontuacao" aria-hidden="true">
                <span style={{ transform: `scaleY(${assunto.pontuacao / 100})` }} />
              </div>
              <div className="dados-assunto">
                <div className="topo-assunto">
                  <h3>{assunto.nome}</h3>
                  <span className={`chip-prioridade ${assunto.prioridade}`}>
                    {NOMES_PRIORIDADE[assunto.prioridade]} · {assunto.pontuacao}
                  </span>
                </div>
                {assunto.meta && <p className="meta-assunto">{assunto.meta}</p>}
                <p className="motivos-assunto">{assunto.motivos.join(' · ')}</p>
                {fontes.length > 0 && <p className="fontes-assunto">{fontes.join(' · ')}</p>}
              </div>
              <button
                type="button"
                className="fixar"
                aria-pressed={fixado}
                aria-label={`Fixar ${assunto.nome} no topo`}
                disabled={ocupado}
                onClick={() => aoFixar(assunto, !fixado)}
              >
                {fixado ? 'Fixado' : 'Fixar'}
              </button>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
