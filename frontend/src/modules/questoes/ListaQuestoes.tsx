import { useState } from 'react';
import type { QuestaoCaderno } from '../../shared/api/tipos';
import { filtrar, situacao, type Filtro } from './prova';

const FILTROS: { valor: Filtro; rotulo: string }[] = [
  { valor: 'todas', rotulo: 'Todas' },
  { valor: 'emBranco', rotulo: 'Em branco' },
  { valor: 'erradas', rotulo: 'Erradas' },
  { valor: 'certas', rotulo: 'Certas' },
];

const DESCRICAO = { certa: 'certa', errada: 'errada', emBranco: 'em branco' } as const;

export function ListaQuestoes({
  questoes,
  aoAbrir,
}: {
  questoes: QuestaoCaderno[];
  aoAbrir: (indice: number) => void;
}) {
  const [filtro, setFiltro] = useState<Filtro>('todas');
  const visiveis = filtrar(questoes, filtro);

  return (
    <div>
      <div className="segmentado filtros-questoes" role="radiogroup" aria-label="Filtrar questões">
        {FILTROS.map((f) => (
          <label key={f.valor}>
            <input
              type="radio"
              name="filtroQuestoes"
              value={f.valor}
              checked={filtro === f.valor}
              onChange={() => setFiltro(f.valor)}
            />
            <span>
              {f.rotulo} ({filtrar(questoes, f.valor).length})
            </span>
          </label>
        ))}
      </div>
      {visiveis.length ? (
        <ol className="lista-resultado">
          {visiveis.map(({ questao, indice }) => {
            const s = situacao(questao);
            return (
              <li key={questao.id}>
                <button type="button" onClick={() => aoAbrir(indice)}>
                  <span className={`pagina ${s === 'certa' ? 'acerto' : s === 'errada' ? 'erro' : ''}`.trim()}>
                    {indice + 1}
                  </span>
                  <span className="resumo-enunciado">{questao.enunciado}</span>
                  <span className="sr-only">, {DESCRICAO[s]}</span>
                </button>
              </li>
            );
          })}
        </ol>
      ) : (
        <p className="nota">Nenhuma questão neste filtro.</p>
      )}
    </div>
  );
}
