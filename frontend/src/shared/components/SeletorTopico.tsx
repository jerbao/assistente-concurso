import type { Edital } from '../api/tipos';

export function textoAssunto(edital: Edital | null, disciplina: string, topico: string): string {
  const disciplinas = edital?.disciplinas ?? [];
  if (!disciplinas.length) return topico.trim();
  const disc = disciplina || disciplinas[0]?.nome || '';
  return topico ? `${topico} (${disc})` : disc;
}

export function SeletorTopico({
  edital,
  prefixo,
  disciplina,
  topico,
  aoMudarDisciplina,
  aoMudarTopico,
}: {
  edital: Edital | null;
  prefixo: string;
  disciplina: string;
  topico: string;
  aoMudarDisciplina: (d: string) => void;
  aoMudarTopico: (t: string) => void;
}) {
  const disciplinas = edital?.disciplinas ?? [];
  const atual = disciplinas.find((d) => d.nome === disciplina) ?? disciplinas[0];
  const topicos = atual?.topicos ?? [];

  if (!disciplinas.length) {
    return (
      <div className="grupo-campo">
        <label className="rotulo-campo" htmlFor={`${prefixo}-assunto`}>
          Assunto
        </label>
        <input
          id={`${prefixo}-assunto`}
          className="campo"
          placeholder="Ex.: Atos administrativos"
          value={topico}
          onChange={(e) => aoMudarTopico(e.target.value)}
        />
      </div>
    );
  }

  return (
    <div className="duas-colunas">
      <div className="grupo-campo">
        <label className="rotulo-campo" htmlFor={`${prefixo}-disc`}>
          Disciplina
        </label>
        <select
          id={`${prefixo}-disc`}
          className="campo"
          value={atual?.nome ?? ''}
          onChange={(e) => {
            aoMudarDisciplina(e.target.value);
            aoMudarTopico('');
          }}
        >
          {disciplinas.map((d) => (
            <option key={d.nome} value={d.nome}>
              {d.nome}
            </option>
          ))}
        </select>
      </div>
      <div className="grupo-campo">
        <label className="rotulo-campo" htmlFor={`${prefixo}-top`}>
          Tópico
        </label>
        <select
          id={`${prefixo}-top`}
          className="campo"
          value={topico}
          onChange={(e) => aoMudarTopico(e.target.value)}
        >
          <option value="">Qualquer tópico da disciplina</option>
          {topicos.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
