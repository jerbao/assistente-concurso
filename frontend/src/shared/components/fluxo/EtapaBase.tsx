import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { Edital, ItemMaterial } from '../../api/tipos';
import type { BaseConversa } from '../../lib/conversas';
import { formatarData } from '../../lib/datas';
import { comWeb, separarMateriais } from '../../lib/fontesWeb';
import { Icone } from '../Icone';
import { PaginasWeb } from '../PaginasWeb';
import { Alerta, Botao } from '../UI';
import './fluxo.css';

/**
 * Escolha da base de uma geração (questões, resumo, plano): edital opcional e os PDFs marcados.
 * `textoEdital` nulo esconde o cartão do edital; `pdfObrigatorio` falso aceita só o edital.
 */
export function EtapaBase({
  titulo,
  descricao,
  textoEdital,
  avisoSemMaterial,
  pdfObrigatorio = true,
  mostrarPesquisa = false,
  edital,
  materiais,
  inicial,
  aoContinuar,
}: {
  titulo: string;
  descricao: string;
  textoEdital: string | null;
  avisoSemMaterial: string;
  pdfObrigatorio?: boolean;
  mostrarPesquisa?: boolean;
  edital: Edital | null;
  materiais: ItemMaterial[];
  inicial: BaseConversa | null;
  aoContinuar: (base: BaseConversa) => void;
}) {
  const comEdital = textoEdital !== null;
  const [usarEdital, setUsarEdital] = useState(inicial ? inicial.usarEdital : comEdital && Boolean(edital));
  const [selecionados, setSelecionados] = useState<string[]>(
    inicial ? inicial.materiais : materiais.map((m) => m.arquivo),
  );
  const escolhidos = selecionados.filter((s) => materiais.some((m) => m.arquivo === s));
  const { pdfs, web } = separarMateriais(materiais);
  const pdfsEscolhidos = pdfs.filter((p) => escolhidos.includes(p.arquivo));
  const webMarcadas = web.filter((p) => escolhidos.includes(p.arquivo)).length;
  const editalMarcado = comEdital && Boolean(edital) && usarEdital;
  const podeSeguir = pdfObrigatorio ? escolhidos.length > 0 : escolhidos.length > 0 || editalMarcado;
  const colunas = [comEdital, true, mostrarPesquisa].filter(Boolean).length;

  function alternar(arquivo: string) {
    setSelecionados((lista) => (lista.includes(arquivo) ? lista.filter((x) => x !== arquivo) : [...lista, arquivo]));
  }

  return (
    <section className="cartao" aria-labelledby="tituloEtapaBase">
      <h2 id="tituloEtapaBase" className="titulo-etapa">
        {titulo}
      </h2>
      <p className="nota sem-topo">{descricao}</p>

      <div className={`bases${colunas === 2 ? ' duas' : ''}${colunas === 1 ? ' uma' : ''}`}>
        {comEdital && (
          <label className={`cartao-base${edital ? '' : ' desligado'}`}>
            <input
              type="checkbox"
              checked={Boolean(edital) && usarEdital}
              disabled={!edital}
              onChange={(e) => setUsarEdital(e.target.checked)}
            />
            <span className="cartao-base-corpo">
              <span className="cartao-base-titulo">
                <Icone nome="livro" /> Edital <span className="opcional">(opcional)</span>
              </span>
              {edital ? (
                <small>
                  {edital.banca} · {edital.cargo}
                  {edital.dataProva ? ` · prova ${formatarData(edital.dataProva)}` : ''}
                  <br />
                  {textoEdital}
                </small>
              ) : (
                <small>Nenhum edital cadastrado. Só é preciso para concurso.</small>
              )}
            </span>
          </label>
        )}

        <fieldset className={`cartao-base pdfs${escolhidos.length ? ' marcado' : ''}`}>
          <legend className="cartao-base-titulo">
            <Icone nome="documento" /> Meus PDFs{' '}
            <span className="contagem">
              {pdfsEscolhidos.length} de {pdfs.length}
            </span>
          </legend>
          {pdfs.length > 1 && (
            <div className="fila">
              <Botao
                variante="discreto pequeno"
                onClick={() =>
                  setSelecionados(
                    comWeb(
                      pdfs.map((m) => m.arquivo),
                      web,
                      webMarcadas > 0,
                    ),
                  )
                }
              >
                Todos
              </Botao>
              <Botao variante="discreto pequeno" onClick={() => setSelecionados(comWeb([], web, webMarcadas > 0))}>
                Nenhum
              </Botao>
            </div>
          )}
          <div className="lista-pdfs">
            {pdfs.map((item) => (
              <label key={item.arquivo} className="pdf-item">
                <input
                  type="checkbox"
                  checked={selecionados.includes(item.arquivo)}
                  onChange={() => alternar(item.arquivo)}
                />
                <span title={item.arquivo}>{item.arquivo}</span>
              </label>
            ))}
            {!pdfs.length && <small>Nenhum PDF enviado ainda.</small>}
          </div>
          {web.length > 0 && (
            <>
              <label className="pdf-item item-fontes-web">
                <input
                  type="checkbox"
                  checked={webMarcadas === web.length}
                  ref={(el) => {
                    if (el) el.indeterminate = webMarcadas > 0 && webMarcadas < web.length;
                  }}
                  onChange={(e) => setSelecionados((lista) => comWeb(lista, web, e.target.checked))}
                />
                <span>
                  <Icone nome="globo" /> Fontes da web{' '}
                  <small>
                    ({webMarcadas} de {web.length})
                  </small>
                </span>
              </label>
              <PaginasWeb web={web} selecionados={selecionados} aoAlternar={alternar} classeItem="pdf-item" />
            </>
          )}
        </fieldset>

        {mostrarPesquisa && (
          <div className="cartao-base desligado" aria-disabled="true">
            <span className="cartao-base-corpo">
              <span className="cartao-base-titulo">
                <Icone nome="brilho" /> Pesquisa <span className="selo">em breve</span>
              </span>
              <small>Conhecimento geral, sem precisar de material.</small>
            </span>
          </div>
        )}
      </div>

      {!materiais.length && (!comEdital || !edital || pdfObrigatorio) && (
        <Alerta tipo="aviso">
          {avisoSemMaterial} <Link to="/materiais">Envie um PDF ou busque o conteúdo na web</Link> para começar.
        </Alerta>
      )}

      <div className="fila espaco-topo">
        <Botao
          variante="primario"
          icone="certo"
          disabled={!podeSeguir}
          onClick={() => aoContinuar({ usarEdital: editalMarcado, materiais: escolhidos })}
        >
          Continuar
        </Botao>
        {materiais.length > 0 && !podeSeguir && (
          <span className="nota sem-topo">
            {pdfObrigatorio || !comEdital ? 'Marque ao menos um PDF.' : 'Marque ao menos um PDF ou o edital.'}
          </span>
        )}
      </div>
    </section>
  );
}
