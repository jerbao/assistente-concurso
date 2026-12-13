import type { ItemMaterial } from '../api/tipos';
import { Icone } from './Icone';
import { exibirFonte } from '../lib/fontesWeb';

interface FonteCitadaProps {
  arquivo: string;
  pagina: number;
  materiais?: ItemMaterial[];
}

/** Uma fonte citada: "aula.pdf, p. 12" ou, para página da web, "Título da página · site.com.br" com link. */
export function FonteCitada({ arquivo, pagina, materiais }: FonteCitadaProps) {
  const fonte = exibirFonte(arquivo, pagina, materiais);
  if (!fonte.url) return <>{fonte.texto}</>;
  return (
    <a className="fonte-web" href={fonte.url} target="_blank" rel="noopener noreferrer" title={fonte.url}>
      {fonte.texto}
      {fonte.site && <span className="fonte-site"> · {fonte.site}</span>}
    </a>
  );
}

const MAXIMO_SELOS = 2;

interface SelosFonteProps {
  fontes: { arquivo: string; pagina: number }[];
  materiais?: ItemMaterial[];
}

/** Selos curtos com o ícone da origem (PDF ou web) de onde a questão saiu; o título completo fica no tooltip. */
export function SelosFonte({ fontes, materiais }: SelosFonteProps) {
  if (!fontes.length) return null;
  const visiveis = fontes.slice(0, MAXIMO_SELOS);
  const resto = fontes.length - visiveis.length;
  return (
    <span className="selos-fonte" role="group" aria-label="Baseada em">
      {visiveis.map((f) => {
        const fonte = exibirFonte(f.arquivo, f.pagina, materiais);
        const web = Boolean(fonte.site) || /\.html?$/i.test(f.arquivo);
        const rotulo = fonte.site ?? fonte.texto;
        const titulo = web ? `Página da web: ${fonte.texto}` : `PDF: ${fonte.texto}`;
        const conteudo = (
          <>
            <Icone nome={web ? 'globo' : 'documento'} />
            <span className="selo-fonte-texto">{rotulo}</span>
          </>
        );
        return fonte.url ? (
          <a
            key={`${f.arquivo}-${f.pagina}`}
            className="selo-fonte"
            href={fonte.url}
            target="_blank"
            rel="noopener noreferrer"
            title={titulo}
            aria-label={titulo}
          >
            {conteudo}
          </a>
        ) : (
          <span key={`${f.arquivo}-${f.pagina}`} className="selo-fonte" title={titulo} aria-label={titulo}>
            {conteudo}
          </span>
        );
      })}
      {resto > 0 && (
        <span className="selo-fonte mais" title={`Mais ${resto} fonte(s) na resolução`}>
          +{resto}
        </span>
      )}
    </span>
  );
}
