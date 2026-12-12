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
    subtitulo: 'Nenhum concurso vem pré-definido',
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
    aba: '2. Dúvida',
    titulo: 'Resposta baseada no seu material',
    subtitulo: 'Citação verificada de arquivo e página',
    usuario: 'Quais são os princípios expressos da Administração Pública na Constituição?',
    resposta:
      'Pelo art. 37, caput, da CF/88, são cinco: Legalidade, Impessoalidade, Moralidade, Publicidade e Eficiência (LIMPE).',
    destaque: 'constituicao.pdf · p. 12',
    destaqueTipo: 'verde',
    rota: '/duvidas',
    cta: 'Abrir Dúvidas',
  },
  {
    id: 'plano',
    aba: '3. Plano',
    titulo: 'Cronograma que se adapta à rotina',
    subtitulo: 'Recalculado por conversa',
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
    icone: 'documento',
    titulo: '1. Cadastre o edital',
    texto:
      'Envie o PDF do concurso (ou preencha manualmente). O sistema separa cargos, banca, data da prova e disciplinas — e pede sua confirmação antes de salvar.',
    detalhe: 'Você pode editar ou trocar o edital quando quiser.',
  },
  {
    num: 2,
    icone: 'livro',
    titulo: '2. Suba seus materiais',
    texto:
      'Envie leis, apostilas e resumos em PDF. Leis são organizadas por artigo para respostas exatas. Em cada conversa você escolhe quais PDFs o assistente pode consultar.',
    detalhe: 'Cada usuário tem sua própria biblioteca isolada.',
  },
  {
    num: 3,
    icone: 'mensagem',
    titulo: '3. Estude pelos modos',
    texto:
      'Use Dúvidas, Plano de estudos, Resumos e Questões — cada modo mantém sua própria conversa salva e usa o edital e os materiais que você escolheu.',
    detalhe: 'Sempre citando arquivo e página do que você enviou.',
  },
  {
    num: 4,
    icone: 'calendario',
    titulo: '4. Revisão automática',
    texto:
      'Errou uma questão no modo Questões? O sistema registra o tópico e agenda 4 revisões (+1, +3, +7 e +15 dias). Quando você acerta, a revisão é concluída.',
    detalhe: 'Consulte "Revisões de hoje" no modo Plano.',
  },
];

const AREAS: { icone: NomeIcone; nome: string; rota: string; resumo: string; quandoUsar: string }[] =
  [
    {
      icone: 'pasta',
      nome: 'Materiais',
      rota: '/materiais',
      resumo: 'Ponto de partida: cadastre o edital (PDF ou manual) e envie seus PDFs de estudo.',
      quandoUsar: 'Use primeiro, antes de começar a estudar',
    },
    {
      icone: 'mensagem',
      nome: 'Dúvidas',
      rota: '/duvidas',
      resumo: 'Converse livremente sobre qualquer assunto do edital ou trecho dos seus PDFs.',
      quandoUsar: 'Para entender conceitos e artigos com citação de página',
    },
    {
      icone: 'calendario',
      nome: 'Plano de estudos',
      rota: '/plano',
      resumo: 'Defina horas por semana e dificuldades para gerar ou recalcular seu cronograma.',
      quandoUsar: 'Quando sua rotina mudar ou para ver revisões do dia',
    },
    {
      icone: 'documento',
      nome: 'Resumos',
      rota: '/resumos',
      resumo: 'Escolha disciplina e tópico do edital para gerar resumo corrido ou em tópicos-chave.',
      quandoUsar: 'Para revisar um assunto rápido usando só o seu material',
    },
    {
      icone: 'questoes',
      nome: 'Questões',
      rota: '/questoes',
      resumo: 'Gere questões no estilo da banca, responda no chat, receba correção e veja seu desempenho.',
      quandoUsar: 'Para treinar e alimentar suas revisões espaçadas',
    },
  ];

const COMPARATIVO = [
  {
    tradicional: 'Cronograma fixo e genérico do curso',
    meuEdital: 'Plano dinâmico recalculado por conversa para a sua rotina',
  },
  {
    tradicional: 'Apenas concursos grandes com curso pronto',
    meuEdital: 'Qualquer edital em PDF — nada pré-definido',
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
              Os cursos tradicionais pedem que você siga o plano deles. Aqui você envia o seu edital
              e os seus PDFs, estuda por conversa com citações verificadas e revisa automaticamente
              o que errou.
            </p>
            <div className="hero-acoes">
              <Link to="/materiais" className="botao primario grande">
                <Icone nome="enviar" />
                <span>{edital ? 'Gerenciar meu edital' : 'Começar pelos materiais'}</span>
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
            Do PDF do edital até as revisões espaçadas — tudo conectado sem precisar montar planilhas.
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
          <p>Estudo guiado por conversa no seu ritmo, em vez de cursos prontos e estáticos.</p>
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
            Hoje o cronograma e as revisões já funcionam pelo chat em <strong>Plano</strong> e{' '}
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
              <span>Testar Plano no chat</span>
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
            <Link to="/duvidas" className="botao grande glass-btn">
              <Icone nome="mensagem" />
              <span>Ir para Dúvidas</span>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
