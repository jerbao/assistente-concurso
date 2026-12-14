import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import { adicionarTopicosDaWeb, faltouMaterial, LIMITE_TOPICOS_WEB } from '../../shared/api/materialWeb';
import { BuscarNaWeb } from '../../shared/components/BuscarNaWeb';
import { EtapaBase } from '../../shared/components/fluxo/EtapaBase';
import { Passos } from '../../shared/components/fluxo/EtapaGerando';
import { Alerta } from '../../shared/components/UI';
import { comMateriais, type BaseConversa } from '../../shared/lib/conversas';
import { baseDoPedido, lerPedidoDoPlano } from '../../shared/lib/pedidoDoPlano';
import {
  chaveCaderno,
  chaveCadernos,
  conferirCobertura,
  criarCaderno,
  useTopicosDoMaterial,
  type Cobertura,
} from './api';
import { AvisoCobertura } from './AvisoCobertura';
import { EtapaConfigurar } from './EtapaConfigurar';
import { GerandoQuestoes } from './GerandoQuestoes';
import { QUANTIDADE_MAXIMA, type ConfiguracaoProva } from './prova';

type Etapa = 'base' | 'configurar' | 'gerando';

interface OpcoesGeracao {
  /** Conferir antes se o material cobre cada tópico (desligado quando o aluno já decidiu). */
  conferir?: boolean;
  /** Tópicos a buscar na web antes de gerar. */
  buscarNaWeb?: string;
}

const PASSOS: { etapa: Etapa; rotulo: string }[] = [
  { etapa: 'base', rotulo: 'Base' },
  { etapa: 'configurar', rotulo: 'Configurar' },
  { etapa: 'gerando', rotulo: 'Gerando' },
];

const CONFIGURACAO_PADRAO: ConfiguracaoProva = {
  nome: '',
  assunto: '',
  quantidade: 5,
  dificuldade: 'medio',
  tipo: 'multiplaEscolha',
};

/** Base -> configuração -> geração; ao terminar, abre o caderno criado. */
export function NovoCaderno() {
  const { usuario } = useApp();
  const navegar = useNavigate();
  const [busca] = useSearchParams();
  const cliente = useQueryClient();
  const { data: edital = null, isPending: carregandoEdital } = useEdital(usuario);
  const { data: materiais = [], isPending: carregandoMateriais, error: erroMateriais } = useMateriais(usuario);

  const [etapa, setEtapa] = useState<Etapa>('base');
  // Vindo de um bloco do plano: assunto, PDFs, quantidade e dificuldade já preenchidos.
  const [pedido] = useState(() => lerPedidoDoPlano(busca));
  const [base, setBase] = useState<BaseConversa | null>(() => baseDoPedido(pedido));
  const { data: topicosMaterial = [], isFetching: carregandoTopicos } = useTopicosDoMaterial(
    usuario,
    base?.materiais ?? [],
  );
  const [configuracao, setConfiguracao] = useState<ConfiguracaoProva>(() =>
    pedido
      ? {
          ...CONFIGURACAO_PADRAO,
          assunto: pedido.assunto,
          quantidade: Math.min(pedido.quantidade ?? CONFIGURACAO_PADRAO.quantidade, QUANTIDADE_MAXIMA),
          dificuldade: pedido.dificuldade ?? CONFIGURACAO_PADRAO.dificuldade,
        }
      : CONFIGURACAO_PADRAO,
  );
  const [erro, setErro] = useState('');
  const [lacuna, setLacuna] = useState<Cobertura | null>(null);
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  async function gerar(
    nova: ConfiguracaoProva,
    baseUsada: BaseConversa | null = base,
    { conferir = true, buscarNaWeb }: OpcoesGeracao = {},
  ) {
    if (!baseUsada) return;
    setConfiguracao(nova);
    setErro('');
    setLacuna(null);
    setEtapa('gerando');
    const controle = new AbortController();
    cancelarRef.current = controle;
    let baseFinal = baseUsada;
    if (conferir && baseFinal.materiais.length) {
      // Tópico sem material vira questão de outro assunto: o aluno decide antes de gastar a geração.
      const cobertura = await conferirCobertura(baseFinal, nova.assunto, controle.signal);
      if (controle.signal.aborted) return;
      if (cobertura.ok && cobertura.dados.semMaterial.length) {
        cancelarRef.current = null;
        setLacuna(cobertura.dados);
        setEtapa('configurar');
        return;
      }
    }
    // Só o edital marcado (sem PDF) busca o assunto inteiro; senão, só os tópicos que faltaram.
    const paraBuscar = baseFinal.materiais.length ? buscarNaWeb : nova.assunto;
    if (paraBuscar) {
      const daWeb = await adicionarTopicosDaWeb(paraBuscar, controle.signal);
      if (controle.signal.aborted) return;
      if (!daWeb.ok) {
        cancelarRef.current = null;
        setErro(`Não consegui buscar o assunto na web: ${daWeb.erro}`);
        setEtapa('configurar');
        return;
      }
      baseFinal = comMateriais(baseFinal, daWeb.dados);
      setBase(baseFinal);
      void cliente.invalidateQueries({ queryKey: ['materiais', usuario] });
    }
    const resultado = await criarCaderno(baseFinal, nova, controle.signal);
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    if (!resultado.ok) {
      setErro(resultado.erro);
      setEtapa('configurar');
      return;
    }
    cliente.setQueryData(chaveCaderno(usuario, resultado.dados.id), resultado.dados);
    void cliente.invalidateQueries({ queryKey: chaveCadernos(usuario), exact: true });
    navegar(`/questoes/${resultado.dados.id}`, { replace: true });
  }

  function cancelar() {
    cancelarRef.current?.abort();
    cancelarRef.current = null;
    setEtapa('configurar');
  }

  return (
    <>
      <Passos passos={PASSOS} atual={etapa} />
      {erroMateriais && <Alerta tipo="erro">Não consegui listar seus materiais: {erroMateriais.message}</Alerta>}

      {etapa === 'base' &&
        (carregandoEdital || carregandoMateriais ? (
          <section className="cartao" aria-busy="true">
            <p className="nota sem-topo">Carregando seus materiais…</p>
          </section>
        ) : (
          <EtapaBase
            titulo="De onde saem as questões?"
            descricao="As questões só usam o que estiver marcado e sempre citam arquivo e página."
            textoEdital="Só para concurso: as questões seguem o estilo da banca."
            avisoSemMaterial="As questões saem dos seus PDFs ou de páginas da web."
            pdfObrigatorio={false}
            mostrarPesquisa
            edital={edital}
            materiais={materiais}
            inicial={base}
            aoContinuar={(escolhida) => {
              setBase(escolhida);
              setEtapa('configurar');
            }}
          />
        ))}

      {etapa === 'configurar' && base && (
        <>
          {erro && <Alerta tipo="erro">{erro}</Alerta>}
          {lacuna && (
            <AvisoCobertura
              cobertura={lacuna}
              aoBuscarNaWeb={() =>
                void gerar(configuracao, base, { conferir: false, buscarNaWeb: lacuna.semMaterial.join('\n') })
              }
              aoGerarSoCobertos={() =>
                void gerar({ ...configuracao, assunto: lacuna.cobertos.join('\n') }, base, { conferir: false })
              }
              aoVoltar={() => setLacuna(null)}
            />
          )}
          {erro && faltouMaterial(erro) && configuracao.assunto.trim() && (
            <BuscarNaWeb
              assuntoFixo={configuracao.assunto.trim()}
              aoAdicionar={(novos) => {
                const novaBase = comMateriais(base, novos);
                setBase(novaBase);
                void gerar(configuracao, novaBase);
              }}
            />
          )}
          {!base.materiais.length && !erro && (
            <Alerta tipo="aviso">
              Nenhum PDF marcado: antes de gerar, busco na web cada tópico (até {LIMITE_TOPICOS_WEB}), leio até 3
              páginas de cada e guardo em Materiais com o link. As questões citam essas páginas. Leva até 1 minuto a
              mais; cada tópico conta no limite de 10 buscas por dia.
            </Alerta>
          )}
          <EtapaConfigurar
            disciplinas={base.usarEdital ? (edital?.disciplinas ?? []) : []}
            topicosMaterial={topicosMaterial}
            carregandoTopicos={carregandoTopicos}
            inicial={configuracao}
            aoVoltar={() => setEtapa('base')}
            aoGerar={(nova) => void gerar(nova)}
          />
        </>
      )}

      {etapa === 'gerando' && (
        <GerandoQuestoes
          quantidade={configuracao.quantidade}
          banca={base?.usarEdital ? (edital?.banca ?? null) : null}
          aoCancelar={cancelar}
        />
      )}
    </>
  );
}
