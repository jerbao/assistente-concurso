import type { ItemMaterial } from '../api/tipos';

/** Páginas buscadas na web ficam separadas dos PDFs: listadas por assunto e citadas pelo título e site. */

export interface GrupoWeb {
  assunto: string;
  paginas: ItemMaterial[];
}

export interface FonteExibida {
  texto: string;
  /** Só para página da web com link http(s). */
  url: string | null;
  site: string | null;
}

const SEM_ASSUNTO = 'Outras páginas';

export function ehDaWeb(item: ItemMaterial): boolean {
  return Boolean(item.url);
}

export function separarMateriais(materiais: ItemMaterial[]): { pdfs: ItemMaterial[]; web: ItemMaterial[] } {
  return { pdfs: materiais.filter((m) => !ehDaWeb(m)), web: materiais.filter(ehDaWeb) };
}

/** Só links http(s) viram âncora; qualquer outro esquema fica como texto. */
export function linkSeguro(url: string | null | undefined): url is string {
  return Boolean(url && /^https?:\/\//i.test(url));
}

export function siteDe(url: string | null | undefined): string | null {
  if (!linkSeguro(url)) return null;
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return null;
  }
}

/** Título guardado na busca; páginas antigas, sem título, usam o nome do arquivo ("atos-administrativos.html"). */
export function tituloDaPagina(item: ItemMaterial): string {
  if (item.titulo?.trim()) return item.titulo.trim();
  const base = item.arquivo
    .replace(/\.html?$/i, '')
    .replace(/[-_]+/g, ' ')
    .trim();
  return base ? base.charAt(0).toUpperCase() + base.slice(1) : item.arquivo;
}

export function agruparPorAssunto(web: ItemMaterial[]): GrupoWeb[] {
  const grupos = new Map<string, ItemMaterial[]>();
  for (const pagina of web) {
    const assunto = pagina.assunto?.trim() || SEM_ASSUNTO;
    grupos.set(assunto, [...(grupos.get(assunto) ?? []), pagina]);
  }
  return [...grupos.entries()].map(([assunto, paginas]) => ({ assunto, paginas }));
}

/** Como a citação aparece: PDF por arquivo e página; página da web pelo título, com o site e o link. */
export function exibirFonte(arquivo: string, pagina: number, materiais: ItemMaterial[] = []): FonteExibida {
  const item = materiais.find((m) => m.arquivo === arquivo);
  if (item && ehDaWeb(item)) {
    return { texto: tituloDaPagina(item), url: linkSeguro(item.url) ? item.url : null, site: siteDe(item.url) };
  }
  return { texto: `${arquivo}, p. ${pagina}`, url: null, site: null };
}

/** Marca ou desmarca todas as páginas da web de uma vez, sem mexer nos PDFs escolhidos. */
export function comWeb(selecionados: string[], web: ItemMaterial[], marcar: boolean): string[] {
  const nomes = web.map((p) => p.arquivo);
  const semWeb = selecionados.filter((s) => !nomes.includes(s));
  return marcar ? [...semWeb, ...nomes] : semWeb;
}
