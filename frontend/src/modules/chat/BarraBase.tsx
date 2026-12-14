import type { ItemMaterial } from '../../shared/api/tipos';
import { Icone, type NomeIcone } from '../../shared/components/Icone';
import type { BaseConversa } from '../../shared/lib/conversas';
import { ehDaWeb } from '../../shared/lib/fontesWeb';

const PDFS_VISIVEIS = 2;

interface Etiqueta {
  icone: NomeIcone;
  texto: string;
  titulo?: string;
}

/** O que a base tem, em etiquetas: edital, leis, até dois PDFs pelo nome, o resto contado, e as páginas da web juntas. */
export function etiquetasDaBase(base: BaseConversa, materiais: ItemMaterial[]): Etiqueta[] {
  const web = new Set(materiais.filter(ehDaWeb).map((m) => m.arquivo));
  const pdfs = base.materiais.filter((m) => !web.has(m));
  const paginas = base.materiais.length - pdfs.length;
  const etiquetas: Etiqueta[] = [];
  if (base.usarEdital) etiquetas.push({ icone: 'livro', texto: 'Edital' });
  if (base.usarLeis) etiquetas.push({ icone: 'bandeira', texto: 'Leis base' });
  for (const pdf of pdfs.slice(0, PDFS_VISIVEIS)) {
    etiquetas.push({ icone: 'documento', texto: pdf.replace(/\.pdf$/i, ''), titulo: pdf });
  }
  const restantes = pdfs.slice(PDFS_VISIVEIS);
  if (restantes.length) {
    etiquetas.push({
      icone: 'documento',
      texto: `+${restantes.length} ${restantes.length === 1 ? 'PDF' : 'PDFs'}`,
      titulo: restantes.join('\n'),
    });
  }
  if (paginas) etiquetas.push({ icone: 'globo', texto: `${paginas} ${paginas === 1 ? 'página' : 'páginas'} da web` });
  return etiquetas;
}

/** Topo da conversa: de onde o assistente tira as respostas, com o botão para trocar. */
export function BarraBase({
  base,
  materiais,
  aoTrocar,
}: {
  base: BaseConversa | null;
  materiais: ItemMaterial[];
  aoTrocar: () => void;
}) {
  const etiquetas = base ? etiquetasDaBase(base, materiais) : [];
  return (
    <div className={`barra-base-chat${base ? '' : ' sem-base'}`}>
      <div className="barra-base-conteudo">
        <span className="barra-base-rotulo">
          <Icone nome="pasta" /> Base da conversa
        </span>
        {base ? (
          <ul className="etiquetas-base" aria-label="Materiais da base">
            {etiquetas.length ? (
              etiquetas.map((e) => (
                <li key={`${e.icone}-${e.texto}`} className="etiqueta-base" title={e.titulo ?? e.texto}>
                  <Icone nome={e.icone} />
                  <span>{e.texto}</span>
                </li>
              ))
            ) : (
              <li className="etiqueta-base vazia">Sem material: respostas gerais</li>
            )}
          </ul>
        ) : (
          <span className="barra-base-aviso">Escolha os PDFs que o assistente vai usar nas respostas.</span>
        )}
      </div>
      <button type="button" className={`trocar-base${base ? '' : ' principal'}`} onClick={aoTrocar}>
        <Icone nome={base ? 'editar' : 'mais'} />
        {base ? 'Trocar base' : 'Escolher base'}
      </button>
    </div>
  );
}
