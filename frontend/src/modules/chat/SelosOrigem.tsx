import { Icone } from '../../shared/components/Icone';
import type { FonteResposta } from '../../shared/api/tipos';
import { linkSeguro, siteDe } from '../../shared/lib/fontesWeb';

export const AVISO_SEM_FONTE = 'Sem fonte verificada: confira antes de usar.';

const ROTULOS = { lei: 'Lei oficial', material: 'Seu material', web: 'Web' } as const;

function Detalhe({ fonte }: { fonte: FonteResposta }) {
  if (linkSeguro(fonte.url)) {
    return (
      <a href={fonte.url} target="_blank" rel="noopener noreferrer" title={fonte.url}>
        {siteDe(fonte.url) ?? fonte.url}
      </a>
    );
  }
  if (!fonte.arquivo) return null;
  const artigo = fonte.artigo ? ` · art. ${fonte.artigo}` : '';
  return <span>{`${fonte.arquivo}, p. ${fonte.pagina}${artigo}`}</span>;
}

/** Um selo por fonte citada na resposta; sem nenhuma, o aviso (menos quando a resposta só criou um caderno). */
export function SelosOrigem({ fontes, criouCartao }: { fontes?: FonteResposta[]; criouCartao?: boolean }) {
  if (!fontes?.length) return null;
  const citadas = fontes.flatMap((f) => (f.origem === 'semFonte' ? [] : [{ ...f, origem: f.origem }]));
  if (!citadas.length) {
    if (criouCartao) return null;
    return (
      <p className="aviso-sem-fonte">
        <Icone nome="alerta" /> {AVISO_SEM_FONTE}
      </p>
    );
  }
  return (
    <ul className="selos-origem" aria-label="Fontes da resposta">
      {citadas.map((f) => (
        <li key={`${f.origem}-${f.arquivo}-${f.pagina}-${f.url}`} className="selo-origem">
          <strong>{ROTULOS[f.origem]}</strong>
          <Detalhe fonte={f} />
        </li>
      ))}
    </ul>
  );
}
