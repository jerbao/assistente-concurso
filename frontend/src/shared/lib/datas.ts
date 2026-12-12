export function diasAte(iso: string): number {
  const [ano, mes, dia] = iso.split('-').map(Number);
  const hoje = new Date();
  const inicioHoje = Date.UTC(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
  return Math.round((Date.UTC(ano, mes - 1, dia) - inicioHoje) / 86_400_000);
}

export function formatarData(iso: string | null | undefined): string {
  if (!iso) return 'sem data';
  const [ano, mes, dia] = iso.split('-');
  return `${dia}/${mes}/${ano}`;
}
