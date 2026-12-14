import type { ItemMaterial } from '../api/tipos';
import { siteDe, tituloDaPagina } from '../lib/fontesWeb';

/** Cada página buscada na web com a própria caixa, logo abaixo de "Fontes da web" (que marca todas). */
export function PaginasWeb({
  web,
  selecionados,
  aoAlternar,
  classeItem,
}: {
  web: ItemMaterial[];
  selecionados: string[];
  aoAlternar: (arquivo: string) => void;
  /** Mesma linha dos PDFs ao lado: `pdf-item` nas etapas, `opcao-base` no diálogo do chat. */
  classeItem: string;
}) {
  return (
    <div className="paginas-web" role="group" aria-label="Páginas da web">
      {web.map((pagina) => {
        const titulo = tituloDaPagina(pagina);
        const site = siteDe(pagina.url);
        return (
          <label key={pagina.arquivo} className={`${classeItem} pagina-web-base`}>
            <input
              type="checkbox"
              checked={selecionados.includes(pagina.arquivo)}
              onChange={() => aoAlternar(pagina.arquivo)}
            />
            <span title={pagina.url ?? pagina.arquivo}>
              {titulo}
              {site && <small className="site-pagina-web"> · {site}</small>}
            </span>
          </label>
        );
      })}
    </div>
  );
}
