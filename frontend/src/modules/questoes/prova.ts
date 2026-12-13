import type { Caderno, Correcao, QuestaoCaderno, ResumoCaderno } from '../../shared/api/tipos';

export type Dificuldade = 'facil' | 'medio' | 'dificil';
export type TipoQuestao = 'multiplaEscolha' | 'certoErrado';
export type Filtro = 'todas' | 'emBranco' | 'erradas' | 'certas';

export const QUANTIDADE_MAXIMA = 30;
export const LETRAS = ['A', 'B', 'C', 'D', 'E', 'F'];

export const NOMES_DIFICULDADE: Record<Dificuldade, string> = { facil: 'Fácil', medio: 'Médio', dificil: 'Difícil' };
export const NOMES_TIPO: Record<TipoQuestao, string> = {
  multiplaEscolha: 'Múltipla escolha',
  certoErrado: 'Certo ou errado',
};

export interface ConfiguracaoProva {
  nome: string;
  assunto: string;
  quantidade: number;
  dificuldade: Dificuldade;
  tipo: TipoQuestao;
}

export interface Placar {
  acertos: number;
  respondidas: number;
  total: number;
}

export function questoesDe(caderno: Caderno): QuestaoCaderno[] {
  return caderno.questoes ?? [];
}

export function respondida(q: QuestaoCaderno): boolean {
  return q.resposta !== null && q.resposta !== undefined;
}

export function situacao(q: QuestaoCaderno): 'certa' | 'errada' | 'emBranco' {
  if (!respondida(q)) return 'emBranco';
  return q.resposta === q.gabarito ? 'certa' : 'errada';
}

export function placar(resumo: Pick<ResumoCaderno, 'acertos' | 'respondidas' | 'total'>): Placar {
  return { acertos: resumo.acertos, respondidas: resumo.respondidas, total: resumo.total };
}

export function percentual(acertos: number, respondidas: number): number | null {
  return respondidas ? Math.round((acertos / respondidas) * 100) : null;
}

/** Aplica a correção que veio do servidor, sem mutar o caderno em cache. */
export function aplicarCorrecao(caderno: Caderno, correcao: Correcao): Caderno {
  const questoes = questoesDe(caderno);
  const alvo = questoes.find((q) => q.id === correcao.questaoId);
  if (!alvo || respondida(alvo)) return caderno;
  return {
    ...caderno,
    respondidas: caderno.respondidas + 1,
    acertos: caderno.acertos + (correcao.acertou ? 1 : 0),
    questoes: questoes.map((q) =>
      q.id === correcao.questaoId
        ? {
            ...q,
            gabarito: correcao.gabarito,
            resposta: correcao.resposta,
            acertou: correcao.acertou,
            respondidaEm: new Date().toISOString(),
          }
        : q,
    ),
  };
}

export function filtrar(questoes: QuestaoCaderno[], filtro: Filtro): { questao: QuestaoCaderno; indice: number }[] {
  const comIndice = questoes.map((questao, indice) => ({ questao, indice }));
  if (filtro === 'todas') return comIndice;
  const alvo = filtro === 'emBranco' ? 'emBranco' : filtro === 'erradas' ? 'errada' : 'certa';
  return comIndice.filter(({ questao }) => situacao(questao) === alvo);
}

/** Onde retomar: a primeira em branco; se tudo foi respondido, a última. */
export function indiceParaRetomar(questoes: QuestaoCaderno[]): number {
  const emBranco = questoes.findIndex((q) => !respondida(q));
  return emBranco >= 0 ? emBranco : Math.max(questoes.length - 1, 0);
}

export function limitarIndice(indice: number, total: number): number {
  return Math.min(Math.max(indice, 0), Math.max(total - 1, 0));
}

export function letra(tipo: string, indice: number, texto: string): string {
  if (tipo === 'certoErrado') return texto.charAt(0).toUpperCase();
  return LETRAS[indice] ?? String(indice + 1);
}

export function resumoBase(materiais: string[] | null | undefined, usarEdital: boolean): string {
  const partes: string[] = [];
  if (usarEdital) partes.push('edital');
  if (materiais === null || materiais === undefined) partes.push('todo o material');
  else partes.push(materiais.length === 1 ? tituloDoArquivo(materiais[0] ?? '') : `${materiais.length} PDFs`);
  return partes.join(' + ');
}

// ---------- nomes de arquivo ----------

/** "deeplearning-09_-_Encoder-Decoder_and_Transformers.pdf" -> "Encoder-Decoder and Transformers". */
export function tituloDoArquivo(arquivo: string): string {
  const semExtensao = arquivo
    .replace(/\.pdf$/i, '')
    .replace(/_/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  const partes = semExtensao.split(/\s+-\s+/).filter(Boolean);
  return partes[partes.length - 1] ?? semExtensao;
}

/** Assunto com vários tópicos (um por linha) vira "primeiro tópico e mais N", como o nome padrão do caderno. */
export function resumoAssunto(assunto: string): string {
  const topicos = assunto
    .split('\n')
    .map((linha) => linha.trim())
    .filter(Boolean);
  return topicos.length > 1 ? `${topicos[0]} e mais ${topicos.length - 1} tópico(s)` : (topicos[0] ?? '');
}
