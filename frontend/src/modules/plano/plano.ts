import type { ItemPlano, Plano } from '../../shared/api/tipos';
import { gravarGuardado, lerGuardado } from '../../shared/lib/guardados';

const TIPO = 'plano';

/** O plano atual e os itens já feitos (chave "data|índice"). */
export interface PlanoGuardado {
  plano: Plano;
  feitos: string[];
}

export const NOMES_ATIVIDADE: Record<ItemPlano['atividade'], string> = {
  estudo: 'Estudo',
  revisao: 'Revisão',
  questoes: 'Questões',
};

const DIAS_SEMANA = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];

function ehPlano(valor: unknown): valor is Plano {
  const p = valor as Plano;
  return (
    Array.isArray(p?.semanas) &&
    Array.isArray(p.revisoes) &&
    Array.isArray(p.dicas) &&
    p.semanas.every(
      (s) =>
        Array.isArray(s?.dias) &&
        s.dias.every((d) => typeof d?.data === 'string' && Array.isArray(d.itens)),
    )
  );
}

/** Plano com formato conferido: dado velho ou corrompido no navegador vira "sem plano". */
export function lerPlano(usuario: string): PlanoGuardado | null {
  const guardado = lerGuardado<Partial<PlanoGuardado> | null>(TIPO, usuario, null);
  if (!guardado || !ehPlano(guardado.plano)) return null;
  const feitos = Array.isArray(guardado.feitos) ? guardado.feitos.filter((f) => typeof f === 'string') : [];
  return { plano: guardado.plano, feitos };
}

export function gravarPlano(usuario: string, guardado: PlanoGuardado): boolean {
  return gravarGuardado(TIPO, usuario, guardado);
}

export function chaveItem(data: string, indice: number): string {
  return `${data}|${indice}`;
}

export function alternarFeito(guardado: PlanoGuardado, chave: string): PlanoGuardado {
  const feitos = guardado.feitos.includes(chave)
    ? guardado.feitos.filter((f) => f !== chave)
    : [...guardado.feitos, chave];
  return { ...guardado, feitos };
}

export function totalItens(plano: Plano): number {
  return plano.semanas.reduce((soma, s) => soma + s.dias.reduce((t, d) => t + d.itens.length, 0), 0);
}

export function formatarMinutos(minutos: number): string {
  const horas = Math.floor(minutos / 60);
  const resto = minutos % 60;
  if (!horas) return `${resto} min`;
  return resto ? `${horas}h${String(resto).padStart(2, '0')}` : `${horas}h`;
}

/** "qua, 03/03" a partir de "2027-03-03", sem passar por fuso horário. */
export function rotuloDia(iso: string): { semana: string; data: string } {
  const [ano, mes, dia] = iso.split('-').map(Number);
  const semana = DIAS_SEMANA[new Date(Date.UTC(ano, mes - 1, dia)).getUTCDay()];
  return { semana, data: `${String(dia).padStart(2, '0')}/${String(mes).padStart(2, '0')}` };
}

export function hojeIso(agora = new Date()): string {
  return `${agora.getFullYear()}-${String(agora.getMonth() + 1).padStart(2, '0')}-${String(agora.getDate()).padStart(2, '0')}`;
}
