import { useState } from 'react';
import type { DiaPlano } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { mesDe, nomeDoMes, semanasDoMes, situacaoDoDia, somarMeses, type SituacaoDia } from './plano';

const INICIAIS = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];
const NOMES_SITUACAO: Record<SituacaoDia, string> = {
  feito: 'tudo feito',
  parcial: 'em parte',
  pendente: 'a fazer',
  folga: 'folga',
  vazio: 'sem plano',
};

interface CalendarioMesProps {
  dias: DiaPlano[];
  hoje: string;
  selecionado: string;
  dataProva: string | null;
  aoEscolher: (data: string) => void;
}

/** Mês do plano: cada dia mostra se foi feito, se tem simulado e se é folga; clicar abre o dia. */
export function CalendarioMes({ dias, hoje, selecionado, dataProva, aoEscolher }: CalendarioMesProps) {
  const porData = new Map(dias.map((d) => [d.data, d]));
  const primeiro = dias[0]?.data ?? hoje;
  const ultimo = dias.at(-1)?.data ?? hoje;
  const [mes, setMes] = useState(() => mesDe(selecionado));
  const podeVoltar = mes > mesDe(primeiro);
  const podeAvancar = mes < mesDe(dataProva && dataProva > ultimo ? dataProva : ultimo);

  return (
    <section className="cartao calendario-mes" aria-labelledby="tituloMes">
      <header>
        <button
          type="button"
          className="botao-icone"
          disabled={!podeVoltar}
          onClick={() => setMes(somarMeses(mes, -1))}
          aria-label="Mês anterior"
        >
          ‹
        </button>
        <h2 id="tituloMes">{nomeDoMes(mes)}</h2>
        <button
          type="button"
          className="botao-icone"
          disabled={!podeAvancar}
          onClick={() => setMes(somarMeses(mes, 1))}
          aria-label="Próximo mês"
        >
          ›
        </button>
      </header>
      <table>
        <thead>
          <tr>
            {INICIAIS.map((inicial, i) => (
              <th key={i} scope="col" aria-hidden="true">
                {inicial}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {semanasDoMes(mes).map((semana, i) => (
            <tr key={i}>
              {semana.map((data, j) => {
                if (!data) return <td key={j} />;
                const dia = porData.get(data);
                const situacao = situacaoDoDia(dia);
                const simulado = dia?.blocos?.some((b) => b.tipo === 'simulado');
                const ehProva = data === dataProva;
                const classes = [
                  'dia-mes',
                  situacao,
                  data === hoje && 'hoje',
                  data === selecionado && 'selecionado',
                  ehProva && 'prova',
                ]
                  .filter(Boolean)
                  .join(' ');
                const descricao = [
                  ehProva ? 'dia da prova' : NOMES_SITUACAO[situacao],
                  simulado && 'simulado',
                  data === hoje && 'hoje',
                ]
                  .filter(Boolean)
                  .join(', ');
                return (
                  <td key={data}>
                    <button
                      type="button"
                      className={classes}
                      disabled={!dia}
                      aria-pressed={data === selecionado}
                      aria-label={`${Number(data.slice(8))}: ${descricao}`}
                      onClick={() => aoEscolher(data)}
                    >
                      <span>{Number(data.slice(8))}</span>
                      {simulado && (
                        <i className="marca-simulado" aria-hidden="true">
                          <Icone nome="cronometro" />
                        </i>
                      )}
                    </button>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="legenda-mes" aria-label="Legenda">
        <li>
          <i className="ponto feito" /> feito
        </li>
        <li>
          <i className="ponto parcial" /> em parte
        </li>
        <li>
          <i className="ponto pendente" /> a fazer
        </li>
        <li>
          <i className="ponto folga" /> folga
        </li>
      </ul>
    </section>
  );
}
