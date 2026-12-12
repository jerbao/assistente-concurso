import { useEffect, useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import type { Plano } from '../../shared/api/tipos';
import { EtapaBase } from '../../shared/components/fluxo/EtapaBase';
import { EtapaGerando, Passos } from '../../shared/components/fluxo/EtapaGerando';
import { Alerta, Botao } from '../../shared/components/UI';
import type { BaseConversa } from '../../shared/lib/conversas';
import { formatarData } from '../../shared/lib/datas';
import { gerarPlano, type PreferenciasPlano } from './api';
import { hojeIso } from './plano';

type Etapa = 'base' | 'configurar' | 'gerando';

const PASSOS: { etapa: Etapa; rotulo: string }[] = [
  { etapa: 'base', rotulo: 'Base' },
  { etapa: 'configurar', rotulo: 'Configurar' },
  { etapa: 'gerando', rotulo: 'Gerando' },
];

/** Base (edital e/ou PDFs) -> horas, data e dificuldades -> geração. */
export function NovoPlano({ aoGerado, aoCancelar }: { aoGerado: (plano: Plano) => void; aoCancelar?: () => void }) {
  const { usuario } = useApp();
  const { data: edital = null, isLoading: carregandoEdital } = useEdital(usuario);
  const { data: materiais = [], isLoading: carregandoMateriais, error } = useMateriais(usuario);
  const [etapa, setEtapa] = useState<Etapa>('base');
  const [base, setBase] = useState<BaseConversa | null>(null);
  const [preferencias, setPreferencias] = useState<PreferenciasPlano>({ horasSemana: 10, dataProva: '', dificuldades: '' });
  const [erro, setErro] = useState('');
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  const dataDoEdital = base?.usarEdital ? (edital?.dataProva ?? null) : null;
  const semanasEstimadas = preferencias.dataProva || dataDoEdital ? 6 : 4;

  async function gerar() {
    if (cancelarRef.current || !base) return;
    setErro('');
    setEtapa('gerando');
    const controle = new AbortController();
    cancelarRef.current = controle;
    const resultado = await gerarPlano(base, preferencias, controle.signal);
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    if (!resultado.ok) {
      setErro(resultado.erro);
      setEtapa('configurar');
      return;
    }
    aoGerado(resultado.dados);
  }

  function mudar<K extends keyof PreferenciasPlano>(campo: K, valor: PreferenciasPlano[K]) {
    setPreferencias((atual) => ({ ...atual, [campo]: valor }));
  }

  return (
    <>
      <Passos passos={PASSOS} atual={etapa} />
      {error && <Alerta tipo="erro">Não consegui listar seus materiais: {error.message}</Alerta>}

      {etapa === 'base' &&
        (carregandoEdital || carregandoMateriais ? (
          <section className="cartao" aria-busy="true">
            <p className="nota sem-topo">Carregando seus materiais…</p>
          </section>
        ) : (
          <>
            <EtapaBase
              titulo="De onde saem os assuntos do plano?"
              descricao="Com o edital, o plano segue as disciplinas dele. Sem edital, uso os títulos das páginas dos PDFs marcados."
              textoEdital="Os assuntos e a data da prova vêm do edital."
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
        <section className="cartao" aria-labelledby="tituloConfigurarPlano">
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
            <div className="grupo-campo">
              <label className="rotulo-campo" htmlFor="horasSemana">
                Horas por semana: <strong>{preferencias.horasSemana}h</strong>
              </label>
              <input
                id="horasSemana"
                type="range"
                min={1}
                max={40}
                step={1}
                value={preferencias.horasSemana}
                onChange={(e) => mudar('horasSemana', Number(e.target.value))}
              />
            </div>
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
                  value={preferencias.dataProva}
                  onChange={(e) => mudar('dataProva', e.target.value)}
                  aria-describedby="dataProvaAjuda"
                />
                <small id="dataProvaAjuda" className="nota sem-topo">
                  {dataDoEdital
                    ? `Em branco, uso a data do edital (${formatarData(dataDoEdital)}).`
                    : 'Em branco, monto 4 semanas.'}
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
                  value={preferencias.dificuldades}
                  onChange={(e) => mudar('dificuldades', e.target.value)}
                />
              </div>
            </div>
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
          etapas={['Lendo os assuntos da base', 'Distribuindo pelas semanas', 'Encaixando as revisões']}
          estimadoSegundos={10 + 4 * semanasEstimadas}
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
