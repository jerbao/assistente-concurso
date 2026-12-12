import { useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import type { Plano } from '../../shared/api/tipos';
import { Botao } from '../../shared/components/UI';
import { diasAte, formatarData } from '../../shared/lib/datas';
import { gravarGuardado, lerGuardado } from '../../shared/lib/guardados';
import { useMudarPlano } from './api';
import { CalendarioMes } from './CalendarioMes';
import { DiaDetalhado } from './DiaDetalhado';
import { ListaAssuntos } from './ListaAssuntos';
import { PreferenciasPlano } from './PreferenciasPlano';
import { blocosDeEstudo, hojeIso, minutosAgora, OBJETIVOS } from './plano';

const TIPO_INICIO = 'plano-inicio-dia';
/** Altura do cabeçalho fixo, para o dia não ficar escondido atrás dele. */
const MARGEM_CABECALHO = 80;

interface InicioDia {
  data: string;
  minutos: number;
}

/** Plano salvo: o dia escolhido em linha do tempo, o calendário do mês e os assuntos por prioridade. */
export function VistaPlano({ plano, aoRefazer }: { plano: Plano; aoRefazer: () => void }) {
  const { usuario, avisar } = useApp();
  const mudar = useMudarPlano(usuario);
  const hoje = hojeIso();
  const [selecionado, setSelecionado] = useState(() =>
    plano.dias.some((d) => d.data === hoje) ? hoje : (plano.dias.find((d) => d.data >= hoje)?.data ?? hoje),
  );
  const [ocupado, setOcupado] = useState(false);
  const [inicio, setInicio] = useState<InicioDia | null>(() => {
    const salvo = lerGuardado<InicioDia | null>(TIPO_INICIO, usuario, null);
    return salvo?.data === hoje && typeof salvo.minutos === 'number' ? salvo : null;
  });

  const dia = plano.dias.find((d) => d.data === selecionado);
  const futuros = plano.dias.filter((d) => d.data >= hoje && !d.folga);
  const blocosRestantes = futuros.flatMap(blocosDeEstudo);
  const feitosRestantes = blocosRestantes.filter((b) => b.feito).length;
  const diasProva = plano.dataProva ? diasAte(plano.dataProva) : null;
  const objetivo = OBJETIVOS.find((o) => o.valor === plano.objetivo)?.nome ?? plano.objetivo;

  async function executar(fazer: () => Promise<{ ok: boolean; erro?: string }>, sucesso?: string) {
    if (ocupado) return;
    setOcupado(true);
    const resultado = await fazer();
    setOcupado(false);
    if (!resultado.ok) avisar(resultado.erro ?? 'Não consegui atualizar o plano.', 'alerta');
    else if (sucesso) avisar(sucesso, 'certo');
  }

  const colunaDia = useRef<HTMLDivElement>(null);

  /** No celular o calendário fica abaixo do dia: ao escolher uma data, volta para o dia escolhido. */
  function escolherDia(data: string) {
    setSelecionado(data);
    const coluna = colunaDia.current;
    const topo = coluna?.getBoundingClientRect().top ?? 0;
    if (topo < 0) {
      const suave = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: window.scrollY + topo - MARGEM_CABECALHO, behavior: suave ? 'smooth' : 'instant' });
    }
  }

  function comecar() {
    const novo = { data: hoje, minutos: minutosAgora() };
    setInicio(novo);
    gravarGuardado(TIPO_INICIO, usuario, novo);
  }

  return (
    <div className="vista-plano">
      <section className="faixa-plano" aria-label="Resumo do plano">
        <dl>
          <div>
            <dt>Objetivo</dt>
            <dd>{objetivo}</dd>
          </div>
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
            <dt>Daqui para frente</dt>
            <dd>
              {feitosRestantes}/{blocosRestantes.length} <small>blocos feitos</small>
            </dd>
          </div>
        </dl>
        <Botao icone="refazer" onClick={aoRefazer}>
          Refazer plano
        </Botao>
      </section>

      <div className="grade-plano">
        <div className="coluna-dia" ref={colunaDia}>
          {dia ? (
            <DiaDetalhado
              key={dia.data}
              dia={dia}
              ehHoje={dia.data === hoje}
              futuro={dia.data > hoje}
              folgaMarcada={(plano.folgas ?? []).includes(dia.data)}
              assuntos={plano.assuntos}
              minutosHoje={plano.minutosHoje ?? null}
              inicio={dia.data === hoje && inicio ? inicio.minutos : null}
              ocupado={ocupado}
              aoComecar={comecar}
              aoFolga={(folga) =>
                void executar(
                  () => mudar.folga(dia.data, folga),
                  folga ? 'Folga marcada. O plano seguiu para os próximos dias.' : 'Folga desfeita.',
                )
              }
              aoTempoHoje={(minutos) => void executar(() => mudar.tempoHoje(minutos), 'Dia de hoje refeito.')}
              aoMarcar={(bloco, feito, avaliacao) =>
                void executar(
                  () => mudar.marcar(bloco.id, feito, avaliacao),
                  avaliacao === 'dificil' ? 'Anotado: os próximos dias trazem mais revisão desse assunto.' : undefined,
                )
              }
            />
          ) : (
            <section className="cartao">
              <p className="dia-vazio">Este dia está fora do plano.</p>
            </section>
          )}
          <PreferenciasPlano
            observacoes={plano.observacoes ?? ''}
            preferencias={plano.preferencias}
            ocupado={ocupado}
            aoMudar={(preferencias) =>
              void executar(() => mudar.preferencias(preferencias), 'Plano refeito com o novo ajuste.')
            }
          />
          {plano.dicas && plano.dicas.length > 0 && (
            <section className="cartao dicas-plano" aria-labelledby="tituloDicas">
              <h2 id="tituloDicas">Dicas</h2>
              <ul>
                {plano.dicas.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </section>
          )}
        </div>
        <aside className="coluna-lado" aria-label="Calendário e prioridades">
          <CalendarioMes
            dias={plano.dias}
            hoje={hoje}
            selecionado={selecionado}
            dataProva={plano.dataProva}
            aoEscolher={escolherDia}
          />
          <ListaAssuntos
            assuntos={plano.assuntos}
            ocupado={ocupado}
            aoFixar={(assunto, fixado) =>
              void executar(
                () => mudar.fixar(assunto.id, fixado),
                fixado ? `${assunto.nome} fixado no topo.` : `${assunto.nome} voltou à ordem normal.`,
              )
            }
          />
        </aside>
      </div>
    </div>
  );
}
