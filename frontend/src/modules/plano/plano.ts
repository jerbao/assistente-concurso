import type { AcaoBloco, BlocoPlano, DiaPlano, Plano } from '../../shared/api/tipos';
import type { NomeIcone } from '../../shared/components/Icone';

export type TipoBloco = BlocoPlano['tipo'];
export type Objetivo = Plano['objetivo'];
export type Avaliacao = NonNullable<BlocoPlano['avaliacao']>;

export const TIPOS: Record<TipoBloco, { nome: string; icone: NomeIcone }> = {
  teoria: { nome: 'Teoria', icone: 'livro' },
  questoes: { nome: 'Questões', icone: 'questoes' },
  revisao: { nome: 'Revisão', icone: 'repetir' },
  resumo: { nome: 'Resumo', icone: 'documento' },
  simulado: { nome: 'Simulado', icone: 'cronometro' },
  flashcards: { nome: 'Flashcards', icone: 'cartoes' },
  pausa: { nome: 'Pausa', icone: 'relogio' },
};

export const OBJETIVOS: { valor: Objetivo; nome: string; texto: string }[] = [
  { valor: 'prova', nome: 'Prova', texto: 'Data marcada: mais questões e simulado no fim da semana.' },
  { valor: 'concurso', nome: 'Concurso', texto: 'Edital e banca: questões no estilo e simulados.' },
  { valor: 'faculdade', nome: 'Faculdade', texto: 'Matérias do semestre: teoria, resumo e revisão.' },
  { valor: 'aprender', nome: 'Aprender', texto: 'Sem prova: entender bem, com resumos e revisões.' },
];

export const AVALIACOES: { valor: Avaliacao; nome: string }[] = [
  { valor: 'facil', nome: 'Fácil' },
  { valor: 'ok', nome: 'Ok' },
  { valor: 'dificil', nome: 'Difícil' },
];

export const NOMES_PRIORIDADE = { alta: 'Alta', media: 'Média', baixa: 'Baixa' } as const;

const DIAS_SEMANA = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];
const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
];

export function formatarMinutos(minutos: number): string {
  const horas = Math.floor(minutos / 60);
  const resto = minutos % 60;
  if (!horas) return `${resto} min`;
  return resto ? `${horas}h${String(resto).padStart(2, '0')}` : `${horas}h`;
}

/** "0:45" ou "14:05": relógio a partir de minutos corridos. */
export function relogio(minutos: number): string {
  const dia = ((minutos % 1440) + 1440) % 1440;
  return `${Math.floor(dia / 60)}:${String(dia % 60).padStart(2, '0')}`;
}

function partes(data: string): [number, number, number] {
  const [ano, mes, dia] = data.split('-').map(Number);
  return [ano, mes, dia];
}

function diaDaSemana(data: string): number {
  const [ano, mes, dia] = partes(data);
  return new Date(Date.UTC(ano, mes - 1, dia)).getUTCDay();
}

/** "quarta", "03/03" a partir de "2027-03-03", sem passar por fuso horário. */
export function rotuloDia(data: string): { semana: string; data: string } {
  const [, mes, dia] = partes(data);
  return {
    semana: DIAS_SEMANA[diaDaSemana(data)],
    data: `${String(dia).padStart(2, '0')}/${String(mes).padStart(2, '0')}`,
  };
}

export function hojeIso(agora = new Date()): string {
  return `${agora.getFullYear()}-${String(agora.getMonth() + 1).padStart(2, '0')}-${String(agora.getDate()).padStart(2, '0')}`;
}

function montarIso(ano: number, mes: number, dia: number): string {
  const data = new Date(Date.UTC(ano, mes - 1, dia));
  return `${data.getUTCFullYear()}-${String(data.getUTCMonth() + 1).padStart(2, '0')}-${String(data.getUTCDate()).padStart(2, '0')}`;
}

/** Mês "2027-03" de uma data ISO. */
export function mesDe(data: string): string {
  return data.slice(0, 7);
}

export function somarMeses(mes: string, quantos: number): string {
  const [ano, m] = mes.split('-').map(Number);
  return montarIso(ano, m + quantos, 1).slice(0, 7);
}

export function nomeDoMes(mes: string): string {
  const [ano, m] = mes.split('-').map(Number);
  return `${MESES[m - 1]} de ${ano}`;
}

/** Semanas do mês, de domingo a sábado; `null` nas casas fora do mês. */
export function semanasDoMes(mes: string): (string | null)[][] {
  const [ano, m] = mes.split('-').map(Number);
  const primeiro = montarIso(ano, m, 1);
  const ultimoDia = Number(montarIso(ano, m + 1, 0).slice(8));
  const casas: (string | null)[] = Array.from({ length: diaDaSemana(primeiro) }, () => null);
  for (let dia = 1; dia <= ultimoDia; dia += 1) casas.push(montarIso(ano, m, dia));
  while (casas.length % 7) casas.push(null);
  return Array.from({ length: casas.length / 7 }, (_, i) => casas.slice(i * 7, i * 7 + 7));
}

export type SituacaoDia = 'folga' | 'feito' | 'parcial' | 'pendente' | 'vazio';

export function blocosDeEstudo(dia: DiaPlano | undefined): BlocoPlano[] {
  return (dia?.blocos ?? []).filter((b) => b.tipo !== 'pausa');
}

export function situacaoDoDia(dia: DiaPlano | undefined): SituacaoDia {
  if (!dia) return 'vazio';
  if (dia.folga) return 'folga';
  const blocos = blocosDeEstudo(dia);
  if (!blocos.length) return 'vazio';
  const feitos = blocos.filter((b) => b.feito).length;
  if (feitos === blocos.length) return 'feito';
  return feitos ? 'parcial' : 'pendente';
}

export interface LinhaTempo {
  bloco: BlocoPlano;
  inicio: number;
  fim: number;
}

/** Horário de cada bloco a partir de `inicio` (minutos do dia; 0 = tempo relativo). */
export function linhaDoTempo(blocos: BlocoPlano[], inicio = 0): LinhaTempo[] {
  const linhas: LinhaTempo[] = [];
  let corrido = inicio;
  for (const bloco of blocos) {
    linhas.push({ bloco, inicio: corrido, fim: corrido + bloco.minutos });
    corrido += bloco.minutos;
  }
  return linhas;
}

/** Link da ação do bloco, com assunto e PDFs já preenchidos na tela de destino. */
export function linkDaAcao(acao: AcaoBloco, arquivos: string[]): { para: string; rotulo: string } | null {
  const busca = new URLSearchParams({ assunto: acao.assunto });
  arquivos.forEach((a) => busca.append('arquivo', a));
  if (acao.tipo === 'questoes' || acao.tipo === 'simulado') {
    if (acao.quantidade) busca.set('quantidade', String(acao.quantidade));
    if (acao.dificuldade) busca.set('dificuldade', acao.dificuldade);
    return { para: `/questoes/novo?${busca}`, rotulo: acao.tipo === 'simulado' ? 'Montar simulado' : 'Gerar questões' };
  }
  if (acao.tipo === 'resumo') return { para: `/resumos/novo?${busca}`, rotulo: 'Gerar resumo' };
  if (acao.tipo === 'duvida') {
    const pergunta = `Me explique ${acao.assunto} com um exemplo, citando o material.`;
    return { para: `/assistente?${new URLSearchParams({ pergunta })}`, rotulo: 'Estudar com o assistente' };
  }
  return null;
}

/** Minutos do relógio agora (para "Começar o dia"). */
export function minutosAgora(agora = new Date()): number {
  return agora.getHours() * 60 + agora.getMinutes();
}
