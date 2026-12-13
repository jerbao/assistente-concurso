import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { Caderno, QuestaoCaderno } from '../src/shared/api/tipos';
import { ListaQuestoes } from '../src/modules/questoes/ListaQuestoes';
import {
  aplicarCorrecao,
  filtrar,
  indiceParaRetomar,
  letra,
  limitarIndice,
  percentual,
  resumoBase,
  situacao,
  tituloDoArquivo,
} from '../src/modules/questoes/prova';
import { VistaProva } from '../src/modules/questoes/VistaProva';

function questao(n: number, gabarito: number, resposta: number | null = null): QuestaoCaderno {
  return {
    id: `q${n}`,
    enunciado: `Enunciado ${n}`,
    alternativas: ['um', 'dois', 'três', 'quatro', 'cinco'],
    gabarito,
    dica: `Dica ${n}`,
    resolucao: `Resolução ${n}`,
    fontes: [{ arquivo: 'dl.pdf', pagina: 77 }],
    resposta,
    acertou: resposta === null ? null : resposta === gabarito,
    reportada: false,
  };
}

const QUESTOES = [questao(1, 3, 3), questao(2, 0, 4), questao(3, 1)];

function caderno(questoes = QUESTOES): Caderno {
  const respondidas = questoes.filter((q) => q.resposta !== null).length;
  return {
    id: 'c1',
    nome: 'Transformers',
    configuracao: {
      assunto: 'Transformers',
      dificuldade: 'medio',
      tipo: 'multiplaEscolha',
      materiais: ['dl.pdf'],
      usarEdital: false,
    },
    criadoEm: '2026-12-12T00:00:00Z',
    atualizadoEm: '2026-12-12T00:00:00Z',
    total: questoes.length,
    respondidas,
    acertos: questoes.filter((q) => q.acertou).length,
    questoes,
  };
}

describe('caderno: lógica', () => {
  it('classifica e filtra questões mantendo o índice original', () => {
    expect(QUESTOES.map(situacao)).toEqual(['certa', 'errada', 'emBranco']);
    expect(filtrar(QUESTOES, 'erradas').map((x) => x.indice)).toEqual([1]);
    expect(filtrar(QUESTOES, 'emBranco').map((x) => x.indice)).toEqual([2]);
    expect(filtrar(QUESTOES, 'todas')).toHaveLength(3);
  });

  it('retoma na primeira em branco, ou na última se tudo foi feito', () => {
    expect(indiceParaRetomar(QUESTOES)).toBe(2);
    expect(indiceParaRetomar([questao(1, 0, 0), questao(2, 0, 1)])).toBe(1);
    expect(indiceParaRetomar([])).toBe(0);
    expect(limitarIndice(9, 3)).toBe(2);
    expect(limitarIndice(-1, 3)).toBe(0);
  });

  it('aplica a correção do servidor sem mutar o caderno e sem contar duas vezes', () => {
    const original = caderno();
    const corrigido = aplicarCorrecao(original, { questaoId: 'q3', resposta: 1, gabarito: 1, acertou: true });
    expect(original.respondidas).toBe(2);
    expect(corrigido.respondidas).toBe(3);
    expect(corrigido.acertos).toBe(2);
    expect(corrigido.questoes?.[2]?.resposta).toBe(1);
    expect(aplicarCorrecao(corrigido, { questaoId: 'q3', resposta: 0, gabarito: 1, acertou: false })).toBe(corrigido);
  });

  it('a correção preenche o gabarito de uma questão que chegou sem ele', () => {
    const oculta = caderno([{ ...questao(3, 1), gabarito: null }]);
    const corrigido = aplicarCorrecao(oculta, { questaoId: 'q3', resposta: 2, gabarito: 1, acertou: false });
    expect(oculta.questoes?.[0]?.gabarito).toBeNull();
    expect(corrigido.questoes?.[0]?.gabarito).toBe(1);
  });

  it('percentual só existe com respostas', () => {
    expect(percentual(0, 0)).toBeNull();
    expect(percentual(2, 3)).toBe(67);
  });

  it('letras: A-E na múltipla escolha, C/E no certo ou errado', () => {
    expect(letra('multiplaEscolha', 2, 'x')).toBe('C');
    expect(letra('certoErrado', 1, 'Errado')).toBe('E');
  });

  it('resume a base do caderno', () => {
    expect(resumoBase(['dl_-_Transformers.pdf'], true)).toBe('edital + Transformers');
    expect(resumoBase(['a.pdf', 'b.pdf'], false)).toBe('2 PDFs');
    expect(resumoBase(null, false)).toBe('todo o material');
  });
});

describe('nome do arquivo', () => {
  it('tira o título legível do nome do PDF', () => {
    expect(tituloDoArquivo('deeplearning-09_-_Encoder-Decoder_and_Transformers.pdf')).toBe(
      'Encoder-Decoder and Transformers',
    );
    expect(tituloDoArquivo('lei 8112.pdf')).toBe('lei 8112');
  });
});

describe('vista de prova', () => {
  function renderizar(atual: number, extras: Partial<Parameters<typeof VistaProva>[0]> = {}) {
    const fn = { aoResponder: vi.fn(), aoIrPara: vi.fn(), aoDica: vi.fn(), aoResolucao: vi.fn(), aoVerLista: vi.fn() };
    render(
      <VistaProva
        questoes={QUESTOES}
        tipo="multiplaEscolha"
        atual={atual}
        dicas={new Set()}
        resolucoes={new Set()}
        respondendo={false}
        {...fn}
        {...extras}
      />,
    );
    return fn;
  }

  it('mostra o tópico da questão ou o do caderno', () => {
    renderizar(0, { questoes: [{ ...QUESTOES[0]!, topico: 'Crase' }], topicoPadrao: 'Outro' });
    expect(screen.getByText('Crase')).toBeInTheDocument();
  });

  it('sem tópico na questão usa o do caderno', () => {
    renderizar(0, { topicoPadrao: 'Transformers' });
    expect(screen.getByText('Transformers')).toBeInTheDocument();
  });

  it('mostra "Questão N de M" e responde ao clicar na alternativa', () => {
    const fn = renderizar(2);
    expect(screen.getByRole('heading', { name: /Questão 3 de 3/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /quatro/ }));
    expect(fn.aoResponder).toHaveBeenCalledWith(3);
  });

  it('questão respondida mostra o veredito e trava as alternativas', () => {
    renderizar(1);
    expect(screen.getByText(/Resposta errada. O gabarito é A/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /quatro/ })).toBeDisabled();
  });

  it('resolução aberta mostra a fonte com arquivo e página', () => {
    renderizar(0, { resolucoes: new Set(['q1']) });
    expect(screen.getByText('Resolução 1')).toBeInTheDocument();
    // Uma vez no selo acima do enunciado e outra na lista de fontes da resolução.
    expect(screen.getAllByText('dl.pdf, p. 77')).toHaveLength(2);
    expect(screen.getByLabelText('PDF: dl.pdf, p. 77')).toBeInTheDocument();
  });

  it('paginação leva à questão escolhida', () => {
    const fn = renderizar(0);
    fireEvent.click(screen.getByRole('button', { name: 'Questão 3, em branco' }));
    expect(fn.aoIrPara).toHaveBeenCalledWith(2);
  });
});

describe('lista de questões do caderno', () => {
  it('filtra e abre a questão pelo índice original', () => {
    const aoAbrir = vi.fn();
    render(<ListaQuestoes questoes={QUESTOES} aoAbrir={aoAbrir} />);
    fireEvent.click(screen.getByRole('radio', { name: /Erradas \(1\)/ }));
    expect(screen.queryByText('Enunciado 1')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Enunciado 2/ }));
    expect(aoAbrir).toHaveBeenCalledWith(1);
  });
});
