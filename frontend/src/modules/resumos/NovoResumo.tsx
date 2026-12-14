import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useMateriais } from '../../shared/api/hooks';
import { faltouMaterial } from '../../shared/api/materialWeb';
import { BuscarNaWeb } from '../../shared/components/BuscarNaWeb';
import { EtapaBase } from '../../shared/components/fluxo/EtapaBase';
import { EtapaGerando, Passos } from '../../shared/components/fluxo/EtapaGerando';
import { Alerta, Botao } from '../../shared/components/UI';
import { comMateriais, type BaseConversa } from '../../shared/lib/conversas';
import { baseDoPedido, lerPedidoDoPlano } from '../../shared/lib/pedidoDoPlano';
import { gerarResumo } from './api';
import { ESTILOS, guardarResumo, type EstiloResumo } from './resumos';

type Etapa = 'base' | 'configurar' | 'gerando';

/** Rótulo do resumo do PDF inteiro: o nome dos PDFs marcados, sem a extensão. */
export function nomeDosPdfs(materiais: string[]): string {
  return materiais.map((m) => m.replace(/\.pdf$/i, '')).join(' e ').slice(0, 300);
}

const PASSOS: { etapa: Etapa; rotulo: string }[] = [
  { etapa: 'base', rotulo: 'Base' },
  { etapa: 'configurar', rotulo: 'Configurar' },
  { etapa: 'gerando', rotulo: 'Gerando' },
];

/** Base (PDFs) -> assunto e estilo -> geração; ao terminar, abre o resumo guardado. */
export function NovoResumo() {
  const { usuario, avisar } = useApp();
  const navegar = useNavigate();
  const { data: materiais = [], isLoading, error } = useMateriais(usuario);
  const [etapa, setEtapa] = useState<Etapa>('base');
  const [busca] = useSearchParams();
  const [pedido] = useState(() => lerPedidoDoPlano(busca));
  const [base, setBase] = useState<BaseConversa | null>(() => baseDoPedido(pedido));
  const [assunto, setAssunto] = useState(pedido?.assunto ?? '');
  const [estilo, setEstilo] = useState<EstiloResumo>('topicos');
  const [pdfInteiro, setPdfInteiro] = useState(false);
  const [erro, setErro] = useState('');
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  const temPdf = (base?.materiais.length ?? 0) > 0;
  const varios = (base?.materiais.length ?? 0) > 1;

  async function gerar(baseUsada: BaseConversa | null = base) {
    const inteiro = pdfInteiro && baseUsada !== null && baseUsada.materiais.length > 0;
    const assuntoFinal = inteiro && baseUsada ? nomeDosPdfs(baseUsada.materiais) : assunto.trim();
    if (cancelarRef.current || !baseUsada || !assuntoFinal) return;
    setErro('');
    setEtapa('gerando');
    const controle = new AbortController();
    cancelarRef.current = controle;
    const resultado = await gerarResumo(
      baseUsada,
      { assunto: assuntoFinal, estilo, pdfInteiro: inteiro },
      controle.signal,
    );
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    if (!resultado.ok) {
      setErro(resultado.erro);
      setEtapa('configurar');
      return;
    }
    if (!guardarResumo(usuario, resultado.dados)) avisar('Não consegui guardar o resumo neste navegador.', 'alerta');
    navegar(`/resumos/${resultado.dados.id}`, { replace: true });
  }

  function cancelar() {
    cancelarRef.current?.abort();
    cancelarRef.current = null;
    setEtapa('configurar');
  }

  return (
    <>
      <Passos passos={PASSOS} atual={etapa} />
      {error && <Alerta tipo="erro">Não consegui listar seus materiais: {error.message}</Alerta>}

      {etapa === 'base' &&
        (isLoading ? (
          <section className="cartao" aria-busy="true">
            <p className="nota sem-topo">Carregando seus materiais…</p>
          </section>
        ) : (
          <EtapaBase
            titulo="De onde sai o resumo?"
            descricao="O resumo só usa os PDFs marcados e cita arquivo e página em cada seção."
            textoEdital={null}
            avisoSemMaterial="O resumo sai dos seus PDFs."
            materiais={materiais}
            edital={null}
            inicial={base}
            aoContinuar={(escolhida) => {
              setBase(escolhida);
              setEtapa('configurar');
            }}
          />
        ))}

      {etapa === 'configurar' && (
        <section className="cartao" aria-labelledby="tituloConfigurarResumo">
          <h2 id="tituloConfigurarResumo" className="titulo-etapa">
            Novo resumo
          </h2>
          {erro && <Alerta tipo="erro">{erro}</Alerta>}
          {erro && faltouMaterial(erro) && !pdfInteiro && assunto.trim() && (
            <BuscarNaWeb
              assuntoFixo={assunto.trim()}
              aoAdicionar={(novos) => {
                const novaBase = comMateriais(base, novos);
                setBase(novaBase);
                void gerar(novaBase);
              }}
            />
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void gerar();
            }}
          >
            {temPdf && (
              <label className={`opcao-estilo opcao-pdf-inteiro${pdfInteiro ? ' marcada' : ''}`}>
                <input type="checkbox" checked={pdfInteiro} onChange={(e) => setPdfInteiro(e.target.checked)} />
                <span>
                  <strong>{varios ? 'Resumir os PDFs marcados inteiros' : 'Resumir o PDF inteiro'}</strong>
                  <small>
                    Sem assunto: o resumo cobre o material do começo ao fim, na ordem dele, em até 12 seções com a
                    página de cada uma.
                  </small>
                </span>
              </label>
            )}
            {!pdfInteiro && (
              <div className="grupo-campo">
                <label className="rotulo-campo" htmlFor="assuntoResumo">
                  Assunto
                </label>
                <input
                  id="assuntoResumo"
                  className="campo"
                  maxLength={300}
                  placeholder="Ex.: gradiente em redes recorrentes, crase, contratos administrativos"
                  value={assunto}
                  onChange={(e) => setAssunto(e.target.value)}
                  autoFocus
                />
              </div>
            )}
            <fieldset className="grupo-campo estilos-resumo">
              <legend className="rotulo-campo">Estilo</legend>
              {ESTILOS.map((e) => (
                <label key={e.valor} className={`opcao-estilo${estilo === e.valor ? ' marcada' : ''}`}>
                  <input
                    type="radio"
                    name="estiloResumo"
                    value={e.valor}
                    checked={estilo === e.valor}
                    onChange={() => setEstilo(e.valor)}
                  />
                  <span>
                    <strong>{e.rotulo}</strong>
                    <small>{e.descricao}</small>
                  </span>
                </label>
              ))}
            </fieldset>
            <div className="fila espaco-topo">
              <Botao variante="discreto" onClick={() => setEtapa('base')}>
                Voltar
              </Botao>
              <Botao variante="primario" icone="brilho" type="submit" disabled={!pdfInteiro && !assunto.trim()}>
                Gerar resumo
              </Botao>
            </div>
          </form>
        </section>
      )}

      {etapa === 'gerando' && (
        <EtapaGerando
          titulo="Escrevendo seu resumo…"
          etapas={[
            pdfInteiro ? 'Lendo o PDF inteiro' : 'Buscando no seu material',
            'Organizando as seções',
            'Conferindo as fontes',
          ]}
          estimadoSegundos={(estilo === 'detalhado' ? 30 : 20) * (pdfInteiro ? 2 : 1)}
          aoCancelar={cancelar}
        />
      )}
    </>
  );
}
