import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useEdital } from '../../shared/api/hooks';
import { Icone, type NomeIcone } from '../../shared/components/Icone';

interface FluxoSlide {
  id: string;
  aba: string;
  titulo: string;
  subtitulo: string;
  usuario: string;
  resposta: string;
  destaque: string;
  destaqueTipo: 'verde' | 'azul';
  rota: string;
  cta: string;
}

const FLUXOS: FluxoSlide[] = [
  {
    id: 'edital',
    aba: '1. Edital',
    titulo: 'Extração com confirmação',
    subtitulo: 'Para concurso: opcional, nada pré-definido',
    usuario: 'Subi o PDF do edital do TJPB e escolhi o cargo Analista Judiciário.',
    resposta:
      'Encontrei banca FGV, prova em 18/08/2026 e 6 disciplinas (Constitucional, Administrativo, Português...). Revise a lista e clique em Confirmar para salvar.',
    destaque: 'Só salva após sua confirmação',
    destaqueTipo: 'azul',
    rota: '/materiais',
    cta: 'Ir para Materiais',
  },
  {
    id: 'duvida',
    aba: '2. Assistente',
    titulo: 'Resposta baseada no seu material',
    subtitulo: 'Citação verificada de arquivo e página',
    usuario: 'Por que o gradiente desaparece em redes recorrentes longas?',
    resposta:
      'No BPTT o gradiente é um produto de muitos Jacobianos; quando eles têm norma menor que 1, o produto encolhe a cada passo e os primeiros tokens quase não aprendem. LSTM e GRU contornam isso com portões.',
    destaque: 'aula08_redes_recorrentes.pdf · p. 23',
    destaqueTipo: 'verde',
    rota: '/assistente',
    cta: 'Abrir o Assistente',
  },
  {
    id: 'plano',
    aba: '3. Plano',
    titulo: 'Cronograma que se adapta à rotina',
    subtitulo: 'Por semana e por dia',
    usuario: 'Só tenho 8 horas esta semana e estou travado em Direito Constitucional.',
    resposta:
      'Ajustei sua semana: 3h em Constitucional (foco nos tópicos com mais questões), 2h em Administrativo, 2h em Português e 1h para suas revisões pendentes.',
    destaque: 'Considera prazo da prova + revisões do dia',
    destaqueTipo: 'azul',
    rota: '/plano',
    cta: 'Montar meu plano',
  },
  {
    id: 'questao',
    aba: '4. Questão e revisão',
    titulo: 'Prática com revisão espaçada',
    subtitulo: 'Seus erros viram agenda de revisão',
    usuario: 'Minha resposta para a questão de Atos Administrativos é letra C.',
    resposta:
      'Não foi dessa vez — o gabarito é B (lei_9784_1999.pdf, p. 4). Registrei esse erro no seu histórico e agendei revisões automáticas para você fixar o assunto.',
    destaque: 'Revisões agendadas: +1, +3, +7 e +15 dias',
    destaqueTipo: 'verde',
    rota: '/questoes',
    cta: 'Praticar questões',
  },
];

const PASSOS: { num: number; icone: NomeIcone; titulo: string; texto: string; detalhe: string }[] = [
  {
    num: 1,
    icone: 'livro',
    titulo: '1. Suba seus materiais',
    texto:
      'Envie aulas, apostilas, livros, leis e resumos em PDF. Leis são organizadas por artigo para respostas exatas. Em cada estudo você escolhe quais PDFs entram.',
    detalhe: 'Cada usuário tem sua própria biblioteca isolada.',
  },
  {
    num: 2,
    icone: 'documento',
    titulo: '2. Edital, se for concurso',
    texto:
      'Estudando para concurso? Envie o PDF do edital (ou preencha à mão). O sistema separa cargo, banca, data da prova e disciplinas, e pede sua confirmação antes de salvar.',
    detalhe: 'Opcional: para a faculdade ou estudo livre, os materiais bastam.',
  },
  {
    num: 3,
    icone: 'mensagem',
    titulo: '3. Estude pelos modos',
    texto:
      'Tire dúvidas no chat; monte plano, resumos e cadernos de questões em poucos passos. Tudo fica salvo e usa só os materiais (e o edital, se houver) que você escolheu.',
    detalhe: 'Sempre citando arquivo e página do que você enviou.',
  },
  {
    num: 4,
    icone: 'calendario',
    titulo: '4. Revisão automática',
    texto:
      'Errou uma questão no modo Questões? O sistema registra o tópico e agenda 4 revisões (+1, +3, +7 e +15 dias). Quando você acerta, a revisão é concluída.',
    detalhe: 'As revisões pendentes entram no seu plano de estudos.',
  },
];

const AREAS: { icone: NomeIcone; nome: string; rota: string; resumo: string; quandoUsar: string }[] =
  [
    {
      icone: 'pasta',
      nome: 'Materiais',
      rota: '/materiais',
      resumo: 'Ponto de partida: envie seus PDFs de estudo e, se for concurso, o edital.',
      quandoUsar: 'Use primeiro, antes de começar a estudar',
    },
    {
      icone: 'mensagem',
      nome: 'Assistente',
      rota: '/assistente',
      resumo: 'Converse sobre qualquer assunto dos seus PDFs ou do edital e peça cadernos de questões pelo chat.',
      quandoUsar: 'Para entender conceitos com citação de página ou criar um caderno sem sair da conversa',
    },
    {
      icone: 'calendario',
      nome: 'Plano de estudos',
      rota: '/plano',
      resumo: 'Defina horas por semana, data da prova e dificuldades: sai um cronograma por semana e dia.',
      quandoUsar: 'No começo dos estudos ou quando a rotina mudar',
    },
    {
      icone: 'documento',
      nome: 'Resumos',
      rota: '/resumos',
      resumo: 'Escolha os PDFs, o assunto e o estilo (esquemático, tópicos ou detalhado).',
      quandoUsar: 'Para revisar um assunto rápido usando só o seu material',
    },
    {
      icone: 'questoes',
      nome: 'Questões',
      rota: '/questoes',
      resumo: 'Monte cadernos de questões do seu material (no estilo da banca, se usar o edital), resolva com correção e veja seu desempenho.',
      quandoUsar: 'Para treinar e alimentar suas revisões espaçadas',
    },
  ];

const COMPARATIVO = [
  {
    tradicional: 'Cronograma fixo e genérico do curso',
    meuEdital: 'Plano montado para as suas horas, prazo e dificuldades'
  },
  {
    tradicional: 'Só os concursos e cursos que já têm material pronto',
    meuEdital: 'Qualquer matéria ou edital em PDF — nada pré-definido',
  },
  {
    tradicional: 'PDFs estáticos sem verificação de fonte',
    meuEdital: 'Respostas com citação conferida de arquivo e página',
  },
];

const PREVIEW_SEMANA = [
  { disciplina: 'Direito Constitucional', feito: '3h', meta: '3h', pct: 100 },
  { disciplina: 'Direito Administrativo', feito: '1,5h', meta: '2h', pct: 75 },
  { disciplina: 'Língua Portuguesa', feito: '1h', meta: '2h', pct: 50 },
];

const PREVIEW_REVISOES = [
  { topico: 'Atos Administrativos', prazo: '+1d · Hoje', urgente: true },
  { topico: 'Princípios Fundamentais (CF)', prazo: '+3d · Seg', urgente: false },
  { topico: 'Processo Administrativo (9.784)', prazo: '+7d · Sex', urgente: false },
  { topico: 'Regime dos Servidores (8.112)', prazo: '+15d · Próx.', urgente: false },
];

export function TelaInicio() {
  const { usuario } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const [slideAtual, setSlideAtual] = useState(0);
  const [pausado, setPausado] = useState(false);

  const fluxo = FLUXOS[slideAtual];

  function anterior() {
    setSlideAtual((i) => (i === 0 ? FLUXOS.length - 1 : i - 1));
  }

  function proximo() {
    setSlideAtual((i) => (i === FLUXOS.length - 1 ? 0 : i + 1));
  }

  return (
    <div className="home">
      <section className="hero-secao">
        <div className="hero-aurora" aria-hidden="true">
          <span className="aurora-orbe orbe-1" />
          <span className="aurora-orbe orbe-2" />
          <span className="aurora-orbe orbe-3" />
        </div>

        <div className="hero-grade">
          <div className="hero-texto">
            <span className="hero-pill">
              <Icone nome="brilho" /> Assistente de estudo sob medida
            </span>
            <h1 className="hero-titulo">O plano de estudos que segue você.</h1>
            <p className="hero-sub">
              Os cursos tradicionais pedem que você siga o plano deles. Aqui você envia os seus PDFs,
              da faculdade, de um curso ou o edital do seu concurso, estuda com citações
              verificadas e revisa automaticamente o que errou.
            </p>
            <div className="hero-acoes">
              <Link to="/materiais" className="botao primario grande">
                <Icone nome="enviar" />
                <span>{edital ? 'Gerenciar meus materiais' : 'Começar pelos materiais'}</span>
              </Link>
              <a href="#como-funciona" className="botao grande glass-btn">
                <Icone nome="info" />
                <span>Entender como funciona</span>
              </a>
            </div>
          </div>

          <div
            className={`hero-preview liquid-glass${pausado ? ' pausado' : ''}`}
            aria-label="Exemplos de uso do Meu Edital"
            onMouseEnter={() => setPausado(true)}
            onMouseLeave={() => setPausado(false)}
          >
            <div className="carrossel-abas" role="tablist" aria-label="Exemplos de fluxos">
              {FLUXOS.map((item, idx) => (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={idx === slideAtual}
                  className={`carrossel-aba${idx === slideAtual ? ' ativa' : ''}`}
                  onClick={() => setSlideAtual(idx)}
                >
                  {item.aba}
                </button>
              ))}
            </div>

            <div key={fluxo.id} className="carrossel-corpo slide-enter">
              <div className="preview-topo">
                <span className="preview-avatar" aria-hidden="true">
                  <Icone nome="brilho" />
                </span>
                <div>
                  <strong>{fluxo.titulo}</strong>
                  <span>{fluxo.subtitulo}</span>
                </div>
              </div>

              <div className="preview-balao usuario">{fluxo.usuario}</div>

              <div className="preview-balao assistente">
                <p>{fluxo.resposta}</p>
                <span
                  className={
                    fluxo.destaqueTipo === 'verde' ? 'preview-citacao' : 'preview-destaque-azul'
                  }
                >
                  <Icone nome="certo" /> {fluxo.destaque}
                </span>
              </div>
            </div>

            <div className="carrossel-progresso" aria-hidden="true">
              <span
                key={slideAtual}
                className="carrossel-progresso-barra"
                onAnimationEnd={proximo}
              />
            </div>

            <div className="carrossel-rodape">
              <Link to={fluxo.rota} className="home-link-inline">
                {fluxo.cta} →
              </Link>
              <div className="carrossel-controles">
                <span className="carrossel-contador">
                  {slideAtual + 1} / {FLUXOS.length}
                </span>
                <button
                  type="button"
                  className="botao pequeno"
                  aria-label="Exemplo anterior"
                  onClick={anterior}
                >
                  ←
                </button>
                <button
                  type="button"
                  className="botao pequeno"
                  aria-label="Próximo exemplo"
                  onClick={proximo}
                >
                  →
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="como-funciona" className="home-bloco">
        <div className="secao-titulo">
          <span className="sobre">Passo a passo</span>
          <h2>Como funciona na prática</h2>
          <p>
            Dos seus PDFs até as revisões espaçadas — tudo conectado sem precisar montar planilhas.
          </p>
        </div>

        <div className="passos-grade">
          {PASSOS.map((passo) => (
            <article key={passo.num} className="passo-card liquid-glass-suave">
              <span className="passo-icone" aria-hidden="true">
                <Icone nome={passo.icone} />
              </span>
              <h3>{passo.titulo}</h3>
              <p>{passo.texto}</p>
              <span className="passo-detalhe">{passo.detalhe}</span>
            </article>
          ))}
        </div>

        <div className="secao-titulo espaco-secao">
          <span className="sobre">Navegação</span>
          <h2>Conheça cada área do sistema</h2>
          <p>Escolha pelo menu superior o que você precisa fazer agora.</p>
        </div>

        <div className="areas-grade">
          {AREAS.map((area, idx) => (
            <Link
              key={area.nome}
              to={area.rota}
              className={`area-card liquid-glass-suave${idx < 2 ? ' destaque-area' : ''}`}
            >
              <div className="area-topo">
                <span className="motor-icone" aria-hidden="true">
                  <Icone nome={area.icone} />
                </span>
                <h3>{area.nome}</h3>
                {idx === 0 && <span className="tag-meu">Comece aqui</span>}
              </div>
              <p>{area.resumo}</p>
              <span className="area-quando">{area.quandoUsar} →</span>
            </Link>
          ))}
        </div>

        <div className="secao-titulo espaco-secao">
          <span className="sobre">Diferencial</span>
          <h2>Por que o Meu Edital é diferente?</h2>
          <p>Estudo guiado no seu ritmo, em vez de cursos prontos e estáticos.</p>
        </div>

        <div className="comparativo-card liquid-glass-suave">
          <div className="comparativo-lista">
            {COMPARATIVO.map((linha) => (
              <div key={linha.tradicional} className="comparativo-linha">
                <div className="comparativo-lado">
                  <span className="tag-trad">Tradicional</span>
                  <span>{linha.tradicional}</span>
                </div>
                <div className="comparativo-lado destaque">
                  <span className="tag-meu">Meu Edital</span>
                  <span>{linha.meuEdital}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="secao-titulo espaco-secao">
          <span className="sobre">Evolução · Pós-MVP</span>
          <h2>Painel visual de Plano e Revisões</h2>
          <p>
            Hoje o cronograma e as revisões já funcionam em <strong>Plano</strong> e{' '}
            <strong>Questões</strong>. Na próxima versão, eles também aparecem neste painel:
          </p>
        </div>

        <div className="painel-posmvp liquid-glass">
          <div className="posmvp-topo">
            <span className="selo" data-sem-margem="true">
              Em breve · Pós-MVP
            </span>
            <Link to="/plano" className="botao">
              <Icone nome="calendario" />
              <span>Abrir meu plano</span>
            </Link>
          </div>

          <div className="posmvp-grade">
            <div className="posmvp-bloco">
              <h3>Meta da semana (exemplo)</h3>
              <div className="posmvp-barras">
                {PREVIEW_SEMANA.map((item) => (
                  <div key={item.disciplina} className="posmvp-barra-item">
                    <div className="posmvp-barra-rotulo">
                      <span>{item.disciplina}</span>
                      <strong>
                        {item.feito} / {item.meta}
                      </strong>
                    </div>
                    <div className="posmvp-trilha">
                      <span style={{ width: `${item.pct}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="posmvp-bloco">
              <h3>Fila de revisões espaçadas (exemplo)</h3>
              <ul className="posmvp-revisoes">
                {PREVIEW_REVISOES.map((rev) => (
                  <li key={rev.topico}>
                    <span>{rev.topico}</span>
                    <span className={`posmvp-prazo${rev.urgente ? ' urgente' : ''}`}>
                      {rev.prazo}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        <div className="home-cta-final liquid-glass">
          <div>
            <h2>Pronto para testar com o seu edital?</h2>
            <p>
              Envie um PDF (ou cadastre manualmente) em menos de 1 minuto e comece a estudar no seu
              ritmo.
            </p>
          </div>
          <div className="fila">
            <Link to="/materiais" className="botao primario grande">
              <Icone nome="pasta" />
              <span>Abrir Materiais</span>
            </Link>
            <Link to="/assistente" className="botao grande glass-btn">
              <Icone nome="mensagem" />
              <span>Ir para o Assistente</span>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
