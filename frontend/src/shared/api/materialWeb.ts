import { cabecalhoUsuario, clienteApi, type Resultado } from './cliente';
import { chamar, sinal } from './requisicao';
import type { ItemMaterial } from './tipos';

/** Busca + leitura de até 3 páginas + indexação: pode passar de 1 minuto quando cai nas reservas. */
export const TIMEOUT_MATERIAL_WEB_MS = 120_000;

/** Começo da mensagem do backend quando o assunto não está no material (questões e resumos). */
const PREFIXO_SEM_MATERIAL = 'Não achei nada sobre';

export function faltouMaterial(erro: string): boolean {
  return erro.startsWith(PREFIXO_SEM_MATERIAL);
}

/** Pede ao backend para buscar o assunto na web e guardar as páginas lidas como material do aluno. */
export async function adicionarMaterialDaWeb(
  assunto: string,
  cancelar?: AbortSignal,
): Promise<Resultado<ItemMaterial[]>> {
  const resultado = await chamar(
    () =>
      clienteApi.POST('/material/web', {
        params: { header: cabecalhoUsuario() },
        body: { assunto },
        signal: sinal(cancelar, TIMEOUT_MATERIAL_WEB_MS),
      }),
    cancelar,
  );
  return resultado.ok ? { ok: true, dados: resultado.dados.materiais } : resultado;
}

/** Cada busca conta no limite diário de 10: um assunto grande vira no máximo estas buscas. */
export const LIMITE_TOPICOS_WEB = 5;
const TAMANHO_MAXIMO_BUSCA = 300;
const TAMANHO_MAXIMO_PREFIXO = 80;
const SEPARADOR_SUBTOPICOS = /(?<=;)\s+|(?<=\.)\s+(?=[A-ZÀ-Ú])/;

interface Subtopico {
  prefixo: string;
  item: string;
}

/** "Aprendizado supervisionado: Regressão. SVM." vira um item por subtópico, com o título guardado à parte. */
function subtopicos(topico: string): Subtopico[] {
  const doisPontos = topico.indexOf(':');
  const temPrefixo = doisPontos > 0 && doisPontos <= TAMANHO_MAXIMO_PREFIXO;
  const prefixo = temPrefixo ? topico.slice(0, doisPontos).trim() : '';
  const resto = temPrefixo ? topico.slice(doisPontos + 1) : topico;
  const itens = resto
    .split(SEPARADOR_SUBTOPICOS)
    .map((item) => item.trim().replace(/^[.;\s]+|[.;\s]+$/g, ''))
    .filter(Boolean);
  if (itens.length <= 1) return [{ prefixo: '', item: topico.trim() }];
  return itens.map((item) => ({ prefixo, item }));
}

/**
 * Buscas para o assunto (um tópico por linha): uma por subtópico quando cabem no limite;
 * senão, subtópicos vizinhos dividem a mesma busca ("Título: item 1, item 2").
 */
export function consultasDaWeb(assunto: string, limite = LIMITE_TOPICOS_WEB): string[] {
  const todos = assunto
    .split('\n')
    .map((linha) => linha.trim())
    .filter(Boolean)
    .flatMap(subtopicos);
  const porBusca = Math.max(1, Math.ceil(todos.length / limite));
  const consultas: string[] = [];
  for (let i = 0; i < todos.length; i += porBusca) {
    const grupo = todos.slice(i, i + porBusca);
    const prefixo = grupo[0]!.prefixo;
    const mesmoTitulo = grupo.every((s) => s.prefixo === prefixo);
    const texto = mesmoTitulo
      ? `${prefixo ? `${prefixo}: ` : ''}${grupo.map((s) => s.item).join(', ')}`
      : grupo.map((s) => s.item).join(', ');
    consultas.push(texto.slice(0, TAMANHO_MAXIMO_BUSCA));
  }
  return consultas;
}

/**
 * Busca na web cada parte do assunto em paralelo (veja `consultasDaWeb`).
 * Basta uma dar certo; se todas falharem, devolve o erro da primeira.
 */
export async function adicionarTopicosDaWeb(
  assunto: string,
  cancelar?: AbortSignal,
): Promise<Resultado<ItemMaterial[]>> {
  const consultas = consultasDaWeb(assunto);
  const resultados = await Promise.all(consultas.map((consulta) => adicionarMaterialDaWeb(consulta, cancelar)));
  const materiais = resultados.flatMap((r) => (r.ok ? r.dados : []));
  if (materiais.length) return { ok: true, dados: materiais };
  const primeiroErro = resultados.find((r) => !r.ok);
  return primeiroErro ?? { ok: false, erro: 'Não achei páginas sobre esses tópicos.' };
}
