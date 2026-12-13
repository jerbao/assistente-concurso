import type { ItemMaterial } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { agruparPorAssunto, linkSeguro, siteDe, tituloDaPagina } from '../../shared/lib/fontesWeb';

interface FontesWebProps {
  paginas: ItemMaterial[];
  removendo: string;
  aoRemover: (arquivo: string) => void;
}

/** Páginas buscadas na web, agrupadas pelo assunto da busca; ficam recolhidas para não parecer PDF. */
export function FontesWeb({ paginas, removendo, aoRemover }: FontesWebProps) {
  if (!paginas.length) return null;
  const grupos = agruparPorAssunto(paginas);
  return (
    <details className="fontes-web-lista">
      <summary>
        <Icone nome="globo" />
        <span className="fontes-web-titulo">Fontes da web</span>
        <span className="fontes-web-resumo">
          {paginas.length} {paginas.length === 1 ? 'página' : 'páginas'} · {grupos.length}{' '}
          {grupos.length === 1 ? 'assunto' : 'assuntos'}
        </span>
      </summary>
      <p className="nota sem-topo">
        Entram como fonte em questões, resumos e dúvidas, citadas pelo título e pelo site. Remova as que não ajudarem.
      </p>
      {grupos.map((grupo) => (
        <section key={grupo.assunto} className="grupo-fontes-web" aria-label={`Páginas sobre ${grupo.assunto}`}>
          <h4 title={grupo.assunto}>{grupo.assunto}</h4>
          <ul>
            {grupo.paginas.map((pagina) => {
              const titulo = tituloDaPagina(pagina);
              const site = siteDe(pagina.url);
              return (
                <li key={pagina.arquivo}>
                  <span className="pagina-web">
                    {linkSeguro(pagina.url) ? (
                      <a href={pagina.url} target="_blank" rel="noopener noreferrer" title={pagina.url}>
                        {titulo}
                      </a>
                    ) : (
                      <span>{titulo}</span>
                    )}
                    {site && <small>{site}</small>}
                  </span>
                  <button
                    type="button"
                    className="remover-arquivo"
                    aria-label={`Remover ${titulo}`}
                    title="Remover"
                    disabled={removendo === pagina.arquivo}
                    onClick={() => aoRemover(pagina.arquivo)}
                  >
                    <Icone nome="fechar" />
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </details>
  );
}
