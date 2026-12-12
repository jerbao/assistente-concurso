import { useEffect, useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import type { DuracoesPlano, PerfilEstudo, Plano } from '../../shared/api/tipos';
import { EtapaBase } from '../../shared/components/fluxo/EtapaBase';
import { EtapaGerando, Passos } from '../../shared/components/fluxo/EtapaGerando';
import { Alerta, Botao } from '../../shared/components/UI';
import type { BaseConversa } from '../../shared/lib/conversas';
import { formatarData } from '../../shared/lib/datas';
import { gerarPlano, usePerfil } from './api';
import { formatarMinutos, hojeIso, OBJETIVOS } from './plano';

type Etapa = 'base' | 'configurar' | 'gerando';

const PASSOS: { etapa: Etapa; rotulo: string }[] = [
  { etapa: 'base', rotulo: 'Base' },
  { etapa: 'configurar', rotulo: 'Configurar' },
  { etapa: 'gerando', rotulo: 'Gerando' },
];

const DURACOES_PADRAO: Required<DuracoesPlano> = { curto: 15, medio: 25, longo: 50, pausa: 10 };

const CAMPOS_DURACAO: { campo: keyof DuracoesPlano; nome: string; min: number; max: number; passo: number }[] = [
  { campo: 'curto', nome: 'Curto', min: 5, max: 30, passo: 5 },
  { campo: 'medio', nome: 'Médio', min: 10, max: 60, passo: 5 },
  { campo: 'longo', nome: 'Longo', min: 20, max: 120, passo: 5 },
  { campo: 'pausa', nome: 'Pausa', min: 0, max: 30, passo: 5 },
];

/** Dias da semana como o servidor conta: 0 = segunda ... 6 = domingo. */
const DIAS_SEMANA = [
  { valor: 0, curto: 'Seg', nome: 'segunda' },
  { valor: 1, curto: 'Ter', nome: 'terça' },
  { valor: 2, curto: 'Qua', nome: 'quarta' },
  { valor: 3, curto: 'Qui', nome: 'quinta' },
  { valor: 4, curto: 'Sex', nome: 'sexta' },
  { valor: 5, curto: 'Sáb', nome: 'sábado' },
  { valor: 6, curto: 'Dom', nome: 'domingo' },
];
const DIAS_PADRAO = [0, 1, 2, 3, 4, 5];

interface Preferencias {
  horasSemana: number;
  objetivo: NonNullable<PerfilEstudo['objetivo']>;
  duracoes: Required<DuracoesPlano>;
  dataProva: string;
  dificuldades: string;
  observacoes: string;
  diasEstudo: number[];
}

function dePerfil(perfil: PerfilEstudo | undefined): Preferencias {
  return {
    horasSemana: perfil?.horasSemana ?? 10,
    objetivo: perfil?.objetivo ?? 'prova',
    duracoes: { ...DURACOES_PADRAO, ...perfil?.duracoes },
    dataProva: perfil?.dataProva && perfil.dataProva > hojeIso() ? perfil.dataProva : '',
    dificuldades: perfil?.dificuldades ?? '',
    observacoes: perfil?.observacoes ?? '',
    diasEstudo: perfil?.diasEstudo?.length ? perfil.diasEstudo : DIAS_PADRAO,
  };
}

/** Base (edital e/ou PDFs) -> objetivo, ritmo e durações (vindos do perfil salvo) -> geração. */
export function NovoPlano({ aoGerado, aoCancelar }: { aoGerado: (plano: Plano) => void; aoCancelar?: () => void }) {
  const { usuario } = useApp();
  const { data: edital = null, isLoading: carregandoEdital } = useEdital(usuario);
  const { data: materiais = [], isLoading: carregandoMateriais, error } = useMateriais(usuario);
  const { data: perfil, isLoading: carregandoPerfil } = usePerfil(usuario);
  const [etapa, setEtapa] = useState<Etapa>('base');
  const [base, setBase] = useState<BaseConversa | null>(null);
  const [preferencias, setPreferencias] = useState<Preferencias | null>(null);
  const [erro, setErro] = useState('');
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  const atuais = preferencias ?? dePerfil(perfil);
  const dataDoEdital = base?.usarEdital ? (edital?.dataProva ?? null) : null;
  const minutosDia = Math.round((atuais.horasSemana * 60) / Math.max(1, atuais.diasEstudo.length));

  async function gerar() {
    if (cancelarRef.current || !base) return;
    setErro('');
    setEtapa('gerando');
    const controle = new AbortController();
    cancelarRef.current = controle;
    const resultado = await gerarPlano(
      base,
      {
        ...atuais,
        dataProva: atuais.dataProva || null,
        dificuldades: atuais.dificuldades.trim(),
        observacoes: atuais.observacoes.trim(),
      },
      controle.signal,
    );
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    if (!resultado.ok) {
      setErro(resultado.erro);
      setEtapa('configurar');
      return;
    }
    aoGerado(resultado.dados);
  }

  function mudar<K extends keyof Preferencias>(campo: K, valor: Preferencias[K]) {
    setPreferencias({ ...atuais, [campo]: valor });
  }

  return (
    <>
      <Passos passos={PASSOS} atual={etapa} />
      {error && <Alerta tipo="erro">Não consegui listar seus materiais: {error.message}</Alerta>}

      {etapa === 'base' &&
        (carregandoEdital || carregandoMateriais || carregandoPerfil ? (
          <section className="cartao" aria-busy="true">
            <p className="nota sem-topo">Carregando seus materiais…</p>
          </section>
        ) : (
          <>
            <EtapaBase
              titulo="De onde saem os assuntos do plano?"
              descricao="Com o edital, o plano segue as disciplinas dele. Sem edital, agrupo os títulos das páginas dos PDFs marcados em assuntos."
              textoEdital="Os assuntos, o peso de cada um e a data da prova vêm do edital."
              avisoSemMaterial="O plano sai dos seus PDFs ou do edital."
              pdfObrigatorio={false}
              edital={edital}
              materiais={materiais}
              inicial={base}
              aoContinuar={(escolhida) => {
                setBase(escolhida);
                setEtapa('configurar');
              }}
            />
            {aoCancelar && (
              <div className="fila espaco-topo">
                <Botao variante="discreto" onClick={aoCancelar}>
                  Voltar ao plano atual
                </Botao>
              </div>
            )}
          </>
        ))}

      {etapa === 'configurar' && (
        <section className="cartao configurar-plano" aria-labelledby="tituloConfigurarPlano">
          <h2 id="tituloConfigurarPlano" className="titulo-etapa">
            Seu ritmo
          </h2>
          {erro && <Alerta tipo="erro">{erro}</Alerta>}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void gerar();
            }}
          >
            <fieldset className="grupo-campo objetivos-plano">
              <legend className="rotulo-campo">Para que você estuda?</legend>
              <div className="opcoes-objetivo">
                {OBJETIVOS.map((o) => (
                  <label key={o.valor} className={atuais.objetivo === o.valor ? 'marcado' : undefined}>
                    <input
                      type="radio"
                      name="objetivo"
                      value={o.valor}
                      checked={atuais.objetivo === o.valor}
                      onChange={() => mudar('objetivo', o.valor)}
                    />
                    <strong>{o.nome}</strong>
                    <small>{o.texto}</small>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="grupo-campo">
              <label className="rotulo-campo" htmlFor="horasSemana">
                Horas por semana: <strong>{atuais.horasSemana}h</strong>{' '}
                <span className="opcional">
                  (cerca de {formatarMinutos(minutosDia)} em cada um dos {atuais.diasEstudo.length} dias)
                </span>
              </label>
              <input
                id="horasSemana"
                type="range"
                min={1}
                max={60}
                step={1}
                value={atuais.horasSemana}
                onChange={(e) => mudar('horasSemana', Number(e.target.value))}
              />
            </div>

            <fieldset className="grupo-campo dias-estudo">
              <legend className="rotulo-campo">Em que dias você estuda?</legend>
              <div className="opcoes-dias">
                {DIAS_SEMANA.map((d) => {
                  const marcado = atuais.diasEstudo.includes(d.valor);
                  const unico = marcado && atuais.diasEstudo.length === 1;
                  return (
                    <label key={d.valor} className={marcado ? 'marcado' : undefined} title={unico ? 'Deixe ao menos um dia' : undefined}>
                      <input
                        type="checkbox"
                        checked={marcado}
                        disabled={unico}
                        aria-label={d.nome}
                        onChange={() =>
                          mudar(
                            'diasEstudo',
                            marcado
                              ? atuais.diasEstudo.filter((v) => v !== d.valor)
                              : [...atuais.diasEstudo, d.valor].sort((a, b) => a - b),
                          )
                        }
                      />
                      <span aria-hidden="true">{d.curto}</span>
                    </label>
                  );
                })}
              </div>
              <p className="nota sem-topo">
                Os outros dias são folga. Para folgar num dia específico, use o calendário depois de montar o plano.
              </p>
            </fieldset>

            <div className="duas-colunas">
              <div className="grupo-campo">
                <label className="rotulo-campo" htmlFor="dataProvaPlano">
                  Data da prova <span className="opcional">(opcional)</span>
                </label>
                <input
                  id="dataProvaPlano"
                  className="campo"
                  type="date"
                  min={hojeIso()}
                  value={atuais.dataProva}
                  onChange={(e) => mudar('dataProva', e.target.value)}
                  aria-describedby="dataProvaAjuda"
                />
                <small id="dataProvaAjuda" className="nota sem-topo">
                  {dataDoEdital
                    ? `Em branco, uso a data do edital (${formatarData(dataDoEdital)}).`
                    : 'Em branco, monto as próximas 4 semanas.'}
                </small>
              </div>
              <div className="grupo-campo">
                <label className="rotulo-campo" htmlFor="dificuldadesPlano">
                  Onde você tem mais dificuldade? <span className="opcional">(opcional)</span>
                </label>
                <input
                  id="dificuldadesPlano"
                  className="campo"
                  maxLength={300}
                  placeholder="Ex.: Cálculo II, crase, redes recorrentes"
                  value={atuais.dificuldades}
                  onChange={(e) => mudar('dificuldades', e.target.value)}
                />
              </div>
            </div>

            <div className="grupo-campo">
              <label className="rotulo-campo" htmlFor="observacoesPlano">
                Como você quer o plano? <span className="opcional">(opcional)</span>
              </label>
              <textarea
                id="observacoesPlano"
                className="campo"
                rows={3}
                maxLength={500}
                placeholder="Ex.: prefiro mais questões que teoria, resumo só às vezes, foco em redes recorrentes, questões difíceis."
                value={atuais.observacoes}
                onChange={(e) => mudar('observacoes', e.target.value)}
                aria-describedby="observacoesAjuda"
              />
              <small id="observacoesAjuda" className="nota">
                Escreva do seu jeito. Eu traduzo em mais ou menos teoria, questões, resumos e revisões, e você
                confere depois no plano.
              </small>
            </div>

            <fieldset className="grupo-campo duracoes-plano">
              <legend className="rotulo-campo">Duração dos blocos</legend>
              <p className="nota sem-topo">
                Assunto difícil ganha bloco longo; revisão e resumo, curto. A pausa entra a cada 45 min seguidos.
              </p>
              <div className="campos-duracao">
                {CAMPOS_DURACAO.map(({ campo, nome, min, max, passo }) => (
                  <label key={campo}>
                    <span>{nome}</span>
                    <select
                      className="campo"
                      value={atuais.duracoes[campo]}
                      onChange={(e) => mudar('duracoes', { ...atuais.duracoes, [campo]: Number(e.target.value) })}
                    >
                      {Array.from({ length: (max - min) / passo + 1 }, (_, i) => min + i * passo).map((m) => (
                        <option key={m} value={m}>
                          {m === 0 ? 'sem pausa' : `${m} min`}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="fila espaco-topo">
              <Botao variante="discreto" onClick={() => setEtapa('base')}>
                Voltar
              </Botao>
              <Botao variante="primario" icone="calendario" type="submit">
                Montar plano
              </Botao>
            </div>
          </form>
        </section>
      )}

      {etapa === 'gerando' && (
        <EtapaGerando
          titulo="Montando seu plano…"
          etapas={['Agrupando o conteúdo em assuntos', 'Calculando as prioridades', 'Distribuindo os blocos pelos dias']}
          estimadoSegundos={20}
          aoCancelar={() => {
            cancelarRef.current?.abort();
            cancelarRef.current = null;
            setEtapa('configurar');
          }}
        />
      )}
    </>
  );
}
