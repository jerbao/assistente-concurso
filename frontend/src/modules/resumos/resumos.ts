import type { Resumo } from '../../shared/api/tipos';
import { gravarGuardado, lerGuardado } from '../../shared/lib/guardados';

export type EstiloResumo = Resumo['estilo'];

export const ESTILOS: { valor: EstiloResumo; rotulo: string; descricao: string }[] = [
  { valor: 'esquematico', rotulo: 'Esquemático', descricao: 'Setas e palavras-chave, para revisar rápido.' },
  { valor: 'topicos', rotulo: 'Tópicos', descricao: 'Listas curtas, uma ideia por item.' },
  { valor: 'detalhado', rotulo: 'Detalhado', descricao: 'Parágrafos com definições e exemplos.' },
];

export const MAXIMO_GUARDADOS = 30;
const TIPO = 'resumos';

export function rotuloEstilo(estilo: EstiloResumo): string {
  return ESTILOS.find((e) => e.valor === estilo)?.rotulo ?? estilo;
}

function ehResumo(valor: unknown): valor is Resumo {
  const r = valor as Resumo;
  return (
    typeof r?.id === 'string' &&
    typeof r.titulo === 'string' &&
    Array.isArray(r.secoes) &&
    r.secoes.every((s) => typeof s?.titulo === 'string' && typeof s.conteudo === 'string' && Array.isArray(s.fontes))
  );
}

/** Só entradas com o formato certo: dado velho ou corrompido no navegador não quebra a tela. */
export function lerResumos(usuario: string): Resumo[] {
  const lista = lerGuardado<unknown>(TIPO, usuario, []);
  return Array.isArray(lista) ? lista.filter(ehResumo) : [];
}

/** Novo resumo no topo; os mais antigos saem quando passa do limite. */
export function guardarResumo(usuario: string, resumo: Resumo): boolean {
  const lista = [resumo, ...lerResumos(usuario).filter((r) => r.id !== resumo.id)].slice(0, MAXIMO_GUARDADOS);
  return gravarGuardado(TIPO, usuario, lista);
}

export function apagarResumo(usuario: string, id: string): boolean {
  return gravarGuardado(TIPO, usuario, lerResumos(usuario).filter((r) => r.id !== id));
}

/** Texto puro do resumo, para copiar ou colar em outro lugar. */
export function resumoEmTexto(resumo: Resumo): string {
  const secoes = resumo.secoes.map((s) => {
    const fontes = s.fontes.map((f) => `${f.arquivo}, p. ${f.pagina}`).join('; ');
    return `## ${s.titulo}\n\n${s.conteudo}\n\nFonte: ${fontes}`;
  });
  return [`# ${resumo.titulo}`, ...secoes].join('\n\n');
}
