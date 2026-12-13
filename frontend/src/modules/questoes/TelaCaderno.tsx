import { useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useMateriais } from '../../shared/api/hooks';
import type { Caderno } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Alerta, Botao } from '../../shared/components/UI';
import {
  apagarCaderno,
  chaveCaderno,
  chaveCadernos,
  gerarMaisQuestoes,
  renomearCaderno,
  responderQuestao,
  useCaderno,
  verTextoQuestao,
} from './api';
import { GerandoQuestoes } from './GerandoQuestoes';
import { ListaQuestoes } from './ListaQuestoes';
import {
  aplicarCorrecao,
  indiceParaRetomar,
  limitarIndice,
  NOMES_DIFICULDADE,
  NOMES_TIPO,
  percentual,
  QUANTIDADE_MAXIMA,
  questoesDe,
  resumoAssunto,
  resumoBase,
  type Dificuldade,
  type TipoQuestao,
} from './prova';
import { AvaliacaoQuestao } from './AvaliacaoQuestao';
import { VistaProva } from './VistaProva';

type Aba = 'resolver' | 'questoes';

function alternar(conjunto: ReadonlySet<string>, id: string): Set<string> {
  const novo = new Set(conjunto);
  if (novo.has(id)) novo.delete(id);
  else novo.add(id);
  return novo;
}

function Desempenho({ caderno }: { caderno: Caderno }) {
  const { total, respondidas, acertos } = caderno;
  const taxa = percentual(acertos, respondidas);
  return (
    <dl className="desempenho-caderno">
      <div>
        <dt>Acerto</dt>
        <dd className={taxa === null ? '' : taxa >= 70 ? 'bom' : taxa < 50 ? 'ruim' : ''}>
          {taxa === null ? '—' : `${taxa}%`}
        </dd>
      </div>
      <div>
        <dt>Certas</dt>
        <dd>{acertos}</dd>
      </div>
      <div>
        <dt>Erradas</dt>
        <dd>{respondidas - acertos}</dd>
      </div>
      <div>
        <dt>Em branco</dt>
        <dd>{total - respondidas}</dd>
      </div>
    </dl>
  );
}

function GerarMais({
  caderno,
  aoGerado,
  aoCancelado,
}: {
  caderno: Caderno;
  aoGerado: (atualizado: Caderno, primeiroNovo: number) => void;
  aoCancelado: () => void;
}) {
  const { avisar } = useApp();
  const [quantidade, setQuantidade] = useState(5);
  const [gerando, setGerando] = useState(false);
  const [erro, setErro] = useState('');
  const cancelarRef = useRef<AbortController | null>(null);

  useEffect(() => () => cancelarRef.current?.abort(), []);

  async function gerar() {
    setErro('');
    setGerando(true);
    const controle = new AbortController();
    cancelarRef.current = controle;
    const antes = caderno.total;
    const resultado = await gerarMaisQuestoes(caderno.id, quantidade, controle.signal);
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    setGerando(false);
    if (!resultado.ok) {
      setErro(resultado.erro);
      return;
    }
    const novas = resultado.dados.total - antes;
    avisar(`${novas} ${novas === 1 ? 'questão nova' : 'questões novas'} no caderno.`, 'certo');
    aoGerado(resultado.dados, antes);
  }

  if (gerando) {
    return (
      <GerandoQuestoes
        quantidade={quantidade}
        banca={caderno.banca ?? null}
        aoCancelar={() => {
          cancelarRef.current?.abort();
          cancelarRef.current = null;
          setGerando(false);
          aoCancelado();
        }}
      />
    );
  }

  return (
    <section className="cartao gerar-mais" aria-labelledby="tituloGerarMais">
      <h2 id="tituloGerarMais" className="titulo-etapa">
        Gerar mais questões
      </h2>
      <p className="nota sem-topo">Mesma base e configuração; o assistente evita repetir o que você já fez.</p>
      {erro && <Alerta tipo="erro">{erro}</Alerta>}
      <div className="fila espaco-topo">
        <div className="contador" role="group" aria-label="Quantidade de questões novas">
          <button
            type="button"
            aria-label="Menos uma questão"
            disabled={quantidade <= 1}
            onClick={() => setQuantidade((q) => Math.max(1, q - 1))}
          >
            −
          </button>
          <output aria-live="polite">{quantidade}</output>
          <button
            type="button"
            aria-label="Mais uma questão"
            disabled={quantidade >= QUANTIDADE_MAXIMA}
            onClick={() => setQuantidade((q) => Math.min(QUANTIDADE_MAXIMA, q + 1))}
          >
            +
          </button>
        </div>
        <Botao variante="primario" icone="mais" onClick={() => void gerar()}>
          Gerar {quantidade} {quantidade === 1 ? 'questão' : 'questões'}
        </Botao>
      </div>
    </section>
  );
}

export function TelaCaderno({ id }: { id: string }) {
  const { usuario, avisar } = useApp();
  const cliente = useQueryClient();
  const navegar = useNavigate();
  const { data: caderno, error, isPending } = useCaderno(usuario, id);
  const { data: materiais = [] } = useMateriais(usuario);
  const [parametros, setParametros] = useSearchParams();
  const [dicas, setDicas] = useState<ReadonlySet<string>>(new Set());
  const [resolucoes, setResolucoes] = useState<ReadonlySet<string>>(new Set());
  const [respondendo, setRespondendo] = useState(false);

  const questoes = caderno ? questoesDe(caderno) : [];
  const aba: Aba = parametros.get('aba') === 'questoes' ? 'questoes' : 'resolver';
  const parametroQuestao = parametros.get('q');
  const atual = limitarIndice(
    parametroQuestao === null ? indiceParaRetomar(questoes) : Math.trunc(Number(parametroQuestao)) - 1 || 0,
    questoes.length,
  );

  const navegarPara = useCallback(
    (proximo: { aba?: Aba; indice?: number }) => {
      setParametros(
        (atuais) => {
          const novos = new URLSearchParams(atuais);
          if (proximo.aba) {
            if (proximo.aba === 'resolver') novos.delete('aba');
            else novos.set('aba', proximo.aba);
          }
          if (proximo.indice !== undefined) novos.set('q', String(proximo.indice + 1));
          return novos;
        },
        { replace: true },
      );
    },
    [setParametros],
  );

  const aoIrPara = useCallback(
    (indice: number) => navegarPara({ indice: limitarIndice(indice, questoes.length) }),
    [navegarPara, questoes.length],
  );

  function atualizarCache(novo: Caderno) {
    cliente.setQueryData(chaveCaderno(usuario, id), novo);
    void cliente.invalidateQueries({ queryKey: chaveCadernos(usuario), exact: true });
  }

  async function aoResponder(alternativa: number) {
    const questao = questoes[atual];
    if (!caderno || !questao || respondendo) return;
    // Fixa a questão na URL: sem isso, "retomar na primeira em branco" pularia para a próxima ao responder.
    navegarPara({ indice: atual });
    setRespondendo(true);
    const resultado = await responderQuestao(caderno.id, questao.id, alternativa);
    setRespondendo(false);
    if (!resultado.ok) {
      avisar(resultado.erro, 'alerta');
      void cliente.invalidateQueries({ queryKey: chaveCaderno(usuario, id) });
      return;
    }
    const atualizado = cliente.getQueryData<Caderno>(chaveCaderno(usuario, id)) ?? caderno;
    atualizarCache(aplicarCorrecao(atualizado, resultado.dados));
  }

  // Dica e resolução não vêm com o caderno: só saem do servidor quando o aluno pede.
  async function abrirTexto(campo: 'dica' | 'resolucao', marcar: (questaoId: string) => void) {
    const questao = questoes[atual];
    if (!caderno || !questao) return;
    if (questao[campo] == null) {
      const resultado = await verTextoQuestao(caderno.id, questao.id, campo);
      if (!resultado.ok) {
        avisar(resultado.erro, 'alerta');
        return;
      }
      const texto = resultado.dados.texto;
      cliente.setQueryData<Caderno>(
        chaveCaderno(usuario, id),
        (atual) =>
          atual && { ...atual, questoes: questoesDe(atual).map((q) => (q.id === questao.id ? { ...q, [campo]: texto } : q)) },
      );
    }
    marcar(questao.id);
  }

  async function renomear() {
    if (!caderno) return;
    const nome = window.prompt('Novo nome do caderno', caderno.nome)?.trim();
    if (!nome || nome === caderno.nome) return;
    const resultado = await renomearCaderno(caderno.id, nome);
    if (!resultado.ok) {
      avisar(resultado.erro, 'alerta');
      return;
    }
    cliente.setQueryData<Caderno>(
      chaveCaderno(usuario, id),
      (atual) => atual && { ...atual, nome: resultado.dados.nome },
    );
    void cliente.invalidateQueries({ queryKey: chaveCadernos(usuario), exact: true });
  }

  async function apagar() {
    if (!caderno) return;
    const confirmou = window.confirm(
      `Apagar o caderno "${caderno.nome}" e suas ${caderno.total} questões? As respostas já registradas continuam no seu desempenho.`,
    );
    if (!confirmou) return;
    const resultado = await apagarCaderno(caderno.id);
    if (!resultado.ok) {
      avisar(resultado.erro, 'alerta');
      return;
    }
    cliente.removeQueries({ queryKey: chaveCaderno(usuario, id) });
    void cliente.invalidateQueries({ queryKey: chaveCadernos(usuario), exact: true });
    avisar('Caderno apagado.', 'certo');
    navegar('/questoes');
  }

  if (error) {
    return (
      <>
        <Alerta tipo="erro">{error.message}</Alerta>
        <Link to="/questoes">← Voltar aos cadernos</Link>
      </>
    );
  }
  if (isPending || !caderno) {
    return (
      <section className="cartao" aria-busy="true">
        <p className="nota sem-topo">Abrindo o caderno…</p>
      </section>
    );
  }

  const c = caderno.configuracao;
  const topicosDoCaderno = c.assunto
    .split('\n')
    .map((linha) => linha.trim())
    .filter(Boolean);
  return (
    <div className="tela-caderno">
      <Link to="/questoes" className="voltar">
        ← Cadernos
      </Link>
      <section className="cartao cabecalho-caderno" aria-labelledby="tituloCaderno">
        <div className="cabecalho-caderno-topo">
          <div>
            <h2 id="tituloCaderno">{caderno.nome}</h2>
            <p className="nota sem-topo">
              {[
                resumoAssunto(c.assunto),
                resumoBase(c.materiais, c.usarEdital),
                caderno.banca ? `estilo ${caderno.banca}` : null,
                NOMES_TIPO[c.tipo as TipoQuestao],
                NOMES_DIFICULDADE[c.dificuldade as Dificuldade],
              ]
                .filter((parte) => parte && parte !== caderno.nome)
                .join(' · ')}
            </p>
          </div>
          <div className="fila">
            <Botao variante="discreto pequeno" icone="editar" onClick={() => void renomear()}>
              Renomear
            </Botao>
            <Botao variante="discreto pequeno" icone="fechar" onClick={() => void apagar()}>
              Apagar
            </Botao>
          </div>
        </div>
        <Desempenho caderno={caderno} />
      </section>

      <section className="cartao">
        <div className="abas" role="tablist" aria-label="Modo do caderno">
          <button
            type="button"
            role="tab"
            id="abaResolver"
            aria-selected={aba === 'resolver'}
            aria-controls="painelCaderno"
            onClick={() => navegarPara({ aba: 'resolver' })}
          >
            <Icone nome="questoes" /> Resolver
          </button>
          <button
            type="button"
            role="tab"
            id="abaQuestoes"
            aria-selected={aba === 'questoes'}
            aria-controls="painelCaderno"
            onClick={() => navegarPara({ aba: 'questoes' })}
          >
            <Icone nome="documento" /> Questões ({caderno.total})
          </button>
        </div>
        <div role="tabpanel" id="painelCaderno" aria-labelledby={aba === 'resolver' ? 'abaResolver' : 'abaQuestoes'}>
          {aba === 'resolver' ? (
            <VistaProva
              questoes={questoes}
              tipo={c.tipo}
              atual={atual}
              dicas={dicas}
              resolucoes={resolucoes}
              respondendo={respondendo}
              aoResponder={(alternativa) => void aoResponder(alternativa)}
              aoIrPara={aoIrPara}
              aoDica={() => void abrirTexto('dica', (q) => setDicas((d) => new Set(d).add(q)))}
              aoResolucao={() =>
                questoes[atual] && resolucoes.has(questoes[atual]!.id)
                  ? setResolucoes((r) => alternar(r, questoes[atual]!.id))
                  : void abrirTexto('resolucao', (q) => setResolucoes((r) => alternar(r, q)))
              }
              aoVerLista={() => navegarPara({ aba: 'questoes' })}
              topicoPadrao={topicosDoCaderno.length === 1 ? topicosDoCaderno[0] : null}
              materiais={materiais}
              avaliacao={
                questoes[atual] && (
                  <AvaliacaoQuestao key={questoes[atual]!.id} cadernoId={caderno.id} questao={questoes[atual]!} />
                )
              }
            />
          ) : (
            <ListaQuestoes questoes={questoes} aoAbrir={(indice) => navegarPara({ aba: 'resolver', indice })} />
          )}
        </div>
      </section>

      <GerarMais
        caderno={caderno}
        aoCancelado={() => {
          // O servidor termina a geração mesmo com o cancelamento; revalida depois para mostrar o que entrou.
          window.setTimeout(() => void cliente.invalidateQueries({ queryKey: ['cadernos', usuario] }), 20000);
        }}
        aoGerado={(atualizado, primeiroNovo) => {
          atualizarCache(atualizado);
          void cliente.invalidateQueries({ queryKey: chaveCaderno(usuario, id) });
          navegarPara({ aba: 'resolver', indice: primeiroNovo });
        }}
      />
    </div>
  );
}
