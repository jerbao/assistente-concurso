import { useEffect, useRef, type ReactNode } from 'react';
import type { ItemMaterial, QuestaoCaderno } from '../../shared/api/tipos';
import { FonteCitada, SelosFonte } from '../../shared/components/FonteCitada';
import { Icone } from '../../shared/components/Icone';
import { TextoRico } from '../../shared/components/TextoRico';
import { Botao } from '../../shared/components/UI';
import { letra, respondida as foiRespondida, situacao } from './prova';

/** Uma questão por vez, no estilo "vista de prova": alternativas, dica, resolução e paginação. */
export function VistaProva({
  questoes,
  tipo,
  atual,
  dicas,
  resolucoes,
  respondendo,
  aoResponder,
  aoIrPara,
  aoDica,
  aoResolucao,
  aoVerLista,
  topicoPadrao = null,
  avaliacao,
  materiais = [],
}: {
  questoes: QuestaoCaderno[];
  tipo: string;
  atual: number;
  dicas: ReadonlySet<string>;
  resolucoes: ReadonlySet<string>;
  respondendo: boolean;
  aoResponder: (alternativa: number) => void;
  aoIrPara: (indice: number) => void;
  aoDica: () => void;
  aoResolucao: () => void;
  aoVerLista: () => void;
  /** Tópico mostrado quando a questão não traz o seu (caderno de um tópico só). */
  topicoPadrao?: string | null;
  /** Gostei / não gostei / reportar, montado por quem tem o caderno. */
  avaliacao?: ReactNode;
  /** Material do aluno, para citar página da web pelo título e site. */
  materiais?: ItemMaterial[];
}) {
  const tituloRef = useRef<HTMLHeadingElement>(null);
  const vereditoRef = useRef<HTMLParagraphElement>(null);
  const questao = questoes[atual];
  const respondida = questao ? foiRespondida(questao) : false;
  const total = questoes.length;

  // Ao trocar de questão, o foco vai para o título (leitor de tela anuncia "Questão N de M").
  const primeiraVez = useRef(true);
  useEffect(() => {
    if (primeiraVez.current) {
      primeiraVez.current = false;
      return;
    }
    tituloRef.current?.focus();
  }, [atual]);

  // Responder trava as alternativas; o foco vai para o veredito em vez de cair no <body>.
  const anterior = useRef({ atual, respondida });
  useEffect(() => {
    const mesmaQuestao = anterior.current.atual === atual;
    if (mesmaQuestao && respondida && !anterior.current.respondida) vereditoRef.current?.focus();
    anterior.current = { atual, respondida };
  }, [respondida, atual]);

  useEffect(() => {
    function teclas(e: KeyboardEvent) {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const alvo = e.target as HTMLElement | null;
      if (alvo && (['INPUT', 'TEXTAREA', 'SELECT'].includes(alvo.tagName) || alvo.isContentEditable)) return;
      if (e.key === 'ArrowRight') aoIrPara(atual + 1);
      if (e.key === 'ArrowLeft') aoIrPara(atual - 1);
    }
    window.addEventListener('keydown', teclas);
    return () => window.removeEventListener('keydown', teclas);
  }, [atual, aoIrPara]);

  if (!questao) return null;
  const { gabarito } = questao;
  const resposta = questao.resposta ?? null;
  const dicaAberta = dicas.has(questao.id);
  const resolucaoAberta = resolucoes.has(questao.id);
  const letraGabarito = gabarito == null ? '' : letra(tipo, gabarito, questao.alternativas[gabarito] ?? '');

  function estadoAlternativa(i: number): string {
    if (!respondida) return '';
    if (i === gabarito) return 'certa';
    if (i === resposta) return 'errada';
    return 'apagada';
  }

  return (
    <div className="vista-prova">
      <header className="vista-cabecalho">
        <h2 id="tituloQuestao" ref={tituloRef} tabIndex={-1}>
          Questão {atual + 1} <span>de {total}</span>
        </h2>
        {questao.respondidaEm && (
          <span className="nota sem-topo">
            Respondida em {new Date(questao.respondidaEm).toLocaleDateString('pt-BR')}
          </span>
        )}
      </header>

      <div className="meta-questao">
        {(questao.topico || topicoPadrao) && (
          <p className="topico-questao">
            <span className="topico-rotulo">Tópico</span> {questao.topico || topicoPadrao}
          </p>
        )}
        <SelosFonte fontes={questao.fontes} materiais={materiais} />
      </div>

      <p className="enunciado">
        <TextoRico emLinha>{questao.enunciado}</TextoRico>
      </p>

      <div className="alternativas" role="group" aria-label="Alternativas" aria-busy={respondendo || undefined}>
        {questao.alternativas.map((texto, i) => {
          const estado = estadoAlternativa(i);
          return (
            <button
              key={i}
              type="button"
              className={`alternativa ${estado}`.trim()}
              disabled={respondida || respondendo}
              aria-pressed={resposta === i}
              onClick={() => aoResponder(i)}
            >
              <span className="letra" aria-hidden="true">
                {estado === 'certa' ? (
                  <Icone nome="certo" />
                ) : estado === 'errada' ? (
                  <Icone nome="fechar" />
                ) : (
                  letra(tipo, i, texto)
                )}
              </span>
              <span className="texto">
                <TextoRico emLinha>{texto}</TextoRico>
                {estado === 'certa' && <span className="sr-only"> (gabarito)</span>}
                {estado === 'errada' && <span className="sr-only"> (sua resposta, errada)</span>}
              </span>
            </button>
          );
        })}
      </div>

      <div aria-live="polite">
        {respondida && (
          <p ref={vereditoRef} tabIndex={-1} className={`veredito ${resposta === gabarito ? 'acerto' : 'erro'}`}>
            {resposta === gabarito
              ? 'Você acertou! Registrado no seu desempenho.'
              : `Resposta errada. O gabarito é ${letraGabarito}. Registrado para revisão.`}
          </p>
        )}
        {dicaAberta && !respondida && (
          <div className="caixa-dica">
            <strong>Dica.</strong> <TextoRico emLinha>{questao.dica ?? ''}</TextoRico>
          </div>
        )}
        {resolucaoAberta && (
          <div className="caixa-resolucao">
            <strong>Resolução.</strong> <TextoRico emLinha>{questao.resolucao ?? ''}</TextoRico>
            <div className="fontes">
              <span className="fontes-rotulo">
                <Icone nome="documento" /> {questao.fontes.length > 1 ? 'Fontes' : 'Fonte'}
              </span>
              <ul>
                {questao.fontes.map((f) => (
                  <li key={`${f.arquivo}-${f.pagina}`}>
                    <FonteCitada arquivo={f.arquivo} pagina={f.pagina} materiais={materiais} />
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      <div className="fila acoes-questao">
        <Botao variante="discreto" icone="brilho" disabled={respondida || dicaAberta} onClick={aoDica}>
          Dica
        </Botao>
        <Botao variante="discreto" icone="livro" aria-expanded={resolucaoAberta} onClick={aoResolucao}>
          {resolucaoAberta ? 'Esconder resolução' : 'Mostrar resolução'}
        </Botao>
      </div>

      {avaliacao}

      <nav className="paginacao" aria-label="Questões do caderno">
        <button
          type="button"
          className="pagina seta"
          aria-label="Questão anterior"
          disabled={atual === 0}
          onClick={() => aoIrPara(atual - 1)}
        >
          ‹
        </button>
        {questoes.map((q, i) => {
          const s = situacao(q);
          const classe = s === 'certa' ? 'acerto' : s === 'errada' ? 'erro' : '';
          const descricao = s === 'certa' ? 'certa' : s === 'errada' ? 'errada' : 'em branco';
          return (
            <button
              key={q.id}
              type="button"
              className={`pagina ${classe}`.trim()}
              aria-current={i === atual ? 'step' : undefined}
              aria-label={`Questão ${i + 1}, ${descricao}`}
              onClick={() => aoIrPara(i)}
            >
              {i + 1}
            </button>
          );
        })}
        <button
          type="button"
          className="pagina seta"
          aria-label="Próxima questão"
          disabled={atual === total - 1}
          onClick={() => aoIrPara(atual + 1)}
        >
          ›
        </button>
      </nav>

      <div className="fila rodape-prova">
        {atual < total - 1 ? (
          <Botao variante={respondida ? 'primario' : ''} onClick={() => aoIrPara(atual + 1)}>
            Próxima questão
          </Botao>
        ) : (
          <Botao variante={respondida ? 'primario' : 'discreto'} icone="questoes" onClick={aoVerLista}>
            Ver todas as questões
          </Botao>
        )}
      </div>
    </div>
  );
}
