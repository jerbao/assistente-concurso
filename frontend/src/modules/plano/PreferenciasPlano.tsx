import type { PreferenciasPlano as Preferencias } from '../../shared/api/tipos';

type Campo = keyof Preferencias;

/** Opções de cada preferência, com o texto que o estudante lê. */
const CAMPOS: { campo: Campo; rotulo: string; opcoes: [string, string][] }[] = [
  { campo: 'teoria', rotulo: 'Teoria', opcoes: [['menos', 'Menos'], ['normal', 'Normal'], ['mais', 'Mais']] },
  { campo: 'questoes', rotulo: 'Questões', opcoes: [['menos', 'Menos'], ['normal', 'Normal'], ['mais', 'Mais']] },
  {
    campo: 'resumos',
    rotulo: 'Resumos',
    opcoes: [
      ['nunca', 'Nenhum'],
      ['normal', 'Normal'],
      ['sempre', 'Sempre'],
    ],
  },
  { campo: 'revisoes', rotulo: 'Revisões', opcoes: [['menos', 'Menos'], ['normal', 'Normal'], ['mais', 'Mais']] },
  {
    campo: 'dificuldade',
    rotulo: 'Nível das questões',
    opcoes: [
      ['auto', 'Pelo plano'],
      ['facil', 'Fácil'],
      ['medio', 'Médio'],
      ['dificil', 'Difícil'],
    ],
  },
];

const PADRAO: Required<Preferencias> = {
  teoria: 'normal',
  questoes: 'normal',
  resumos: 'normal',
  revisoes: 'normal',
  dificuldade: 'auto',
};

interface PreferenciasPlanoProps {
  observacoes: string;
  preferencias: Partial<Preferencias> | undefined;
  ocupado: boolean;
  aoMudar: (preferencias: Required<Preferencias>) => void;
}

/** O que foi entendido das observações, em controles que o estudante pode corrigir (refaz sem modelo). */
export function PreferenciasPlano({ observacoes, preferencias, ocupado, aoMudar }: PreferenciasPlanoProps) {
  const atuais: Required<Preferencias> = { ...PADRAO, ...preferencias };
  const mudadas = CAMPOS.filter(({ campo }) => atuais[campo] !== PADRAO[campo]);

  return (
    <section className="cartao preferencias-plano" aria-labelledby="tituloPreferencias">
      <h2 id="tituloPreferencias">Como o plano está montado</h2>
      {observacoes ? (
        <>
          <blockquote className="observacoes-plano">{observacoes}</blockquote>
          <p className="nota sem-topo">
            {mudadas.length > 0
              ? 'Entendi assim. Se não for isso, ajuste abaixo: o plano é refeito na hora.'
              : 'Não achei nada para mudar no ritmo. Ajuste abaixo se quiser.'}
          </p>
        </>
      ) : (
        <p className="nota sem-topo">Ajuste o peso de cada atividade: o plano é refeito na hora, a partir de hoje.</p>
      )}
      <div className="campos-preferencias">
        {CAMPOS.map(({ campo, rotulo, opcoes }) => (
          <label key={campo} className={atuais[campo] !== PADRAO[campo] ? 'mudada' : undefined}>
            <span>{rotulo}</span>
            <select
              className="campo"
              value={atuais[campo]}
              disabled={ocupado}
              onChange={(e) => aoMudar({ ...atuais, [campo]: e.target.value })}
            >
              {opcoes.map(([valor, texto]) => (
                <option key={valor} value={valor}>
                  {texto}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
    </section>
  );
}
