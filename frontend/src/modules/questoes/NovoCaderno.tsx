import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import { EtapaBase } from '../../shared/components/fluxo/EtapaBase';
import { Passos } from '../../shared/components/fluxo/EtapaGerando';
import { Alerta } from '../../shared/components/UI';
import type { BaseConversa } from '../../shared/lib/conversas';
import { baseDoPedido, lerPedidoDoPlano } from '../../shared/lib/pedidoDoPlano';
import { chaveCaderno, chaveCadernos, criarCaderno } from './api';
import { EtapaConfigurar } from './EtapaConfigurar';
import { GerandoQuestoes } from './GerandoQuestoes';
import { QUANTIDADE_MAXIMA, type ConfiguracaoProva } from './prova';

type Etapa = 'base' | 'configurar' | 'gerando';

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
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  async function gerar(nova: ConfiguracaoProva) {
    if (!base) return;
    setConfiguracao(nova);
    setErro('');
    setEtapa('gerando');
    const controle = new AbortController();
    cancelarRef.current = controle;
    const resultado = await criarCaderno(base, nova, controle.signal);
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
            avisoSemMaterial="As questões saem dos seus PDFs."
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
          <EtapaConfigurar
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
