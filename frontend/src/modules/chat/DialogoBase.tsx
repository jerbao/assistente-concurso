import { useEffect, useRef, useState } from 'react';
import type { Edital, ItemMaterial } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Alerta, Botao } from '../../shared/components/UI';
import type { BaseConversa } from '../../shared/lib/conversas';
import { formatarData } from '../../shared/lib/datas';
import { PaginasWeb } from '../../shared/components/PaginasWeb';
import { comWeb, separarMateriais } from '../../shared/lib/fontesWeb';

export function DialogoBase({
  aberto,
  atual,
  edital,
  materiais,
  acao = 'Usar esta base',
  aoConfirmar,
  aoCancelar,
}: {
  aberto: boolean;
  atual: BaseConversa | null;
  edital: Edital | null;
  materiais: ItemMaterial[];
  acao?: string;
  aoConfirmar: (base: BaseConversa) => void;
  aoCancelar: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [usarLeis, setUsarLeis] = useState(false);
  const [usarEdital, setUsarEdital] = useState(true);
  const [selecionados, setSelecionados] = useState<string[]>([]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (aberto) {
      setUsarLeis(atual?.usarLeis ?? false);
      setUsarEdital(edital ? (atual ? atual.usarEdital : true) : false);
      setSelecionados(atual ? atual.materiais : materiais.map((m) => m.arquivo));
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [aberto, atual, edital, materiais]);

  const semNada = !edital && materiais.length === 0;
  const { pdfs, web } = separarMateriais(materiais);
  const webMarcadas = web.filter((p) => selecionados.includes(p.arquivo)).length;

  function alternarMaterial(arquivo: string) {
    setSelecionados((lista) => (lista.includes(arquivo) ? lista.filter((x) => x !== arquivo) : [...lista, arquivo]));
  }

  return (
    <dialog
      ref={dialogRef}
      className="dialogo-base"
      aria-labelledby="tituloBase"
      onCancel={(e) => {
        e.preventDefault();
        aoCancelar();
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          aoConfirmar({ usarLeis, usarEdital: Boolean(edital && usarEdital), materiais: selecionados });
        }}
      >
        <header>
          <h2 id="tituloBase">
            <Icone nome="pasta" /> Base desta conversa
          </h2>
          <p>O assistente só consulta o que estiver marcado.</p>
        </header>

        {semNada && (
          <Alerta tipo="aviso">
            Você pode escolher as leis base, enviar seus PDFs em Materiais ou continuar com respostas gerais.
          </Alerta>
        )}

        <label className="opcao-base">
          <input type="checkbox" checked={usarLeis} onChange={(e) => setUsarLeis(e.target.checked)} />
          <span className="opcao-texto">
            <strong>Leis base</strong>
            <small>Constituição Federal, Lei 8.112 e Lei 9.784</small>
          </span>
        </label>

        <h3>Edital</h3>
        <div className="grupo-base">
          {edital ? (
            <label className="opcao-base">
              <input type="checkbox" checked={usarEdital} onChange={(e) => setUsarEdital(e.target.checked)} />
              <span className="opcao-texto">
                <strong>Edital · {edital.cargo}</strong>
                <small>
                  {edital.banca}
                  {edital.dataProva ? ` · prova ${formatarData(edital.dataProva)}` : ''} · {edital.disciplinas.length}{' '}
                  disciplinas
                </small>
              </span>
            </label>
          ) : (
            <p className="vazio-base">Nenhum edital cadastrado.</p>
          )}
        </div>

        <div className="titulo-grupo">
          <h3>Materiais de estudo</h3>
          {materiais.length > 1 && (
            <div className="fila">
              <Botao variante="discreto" onClick={() => setSelecionados(materiais.map((m) => m.arquivo))}>
                Todos
              </Botao>
              <Botao variante="discreto" onClick={() => setSelecionados([])}>
                Nenhum
              </Botao>
            </div>
          )}
        </div>

        <div className="grupo-base">
          {pdfs.map((item) => (
            <label key={item.arquivo} className="opcao-base">
              <input
                type="checkbox"
                checked={selecionados.includes(item.arquivo)}
                onChange={() => alternarMaterial(item.arquivo)}
              />
              <span className="opcao-texto">
                <strong>{item.arquivo}</strong>
                <small>{item.trechos} trechos</small>
              </span>
            </label>
          ))}
          {web.length > 0 && (
            <>
              <label className="opcao-base">
                <input
                  type="checkbox"
                  checked={webMarcadas === web.length}
                  ref={(el) => {
                    if (el) el.indeterminate = webMarcadas > 0 && webMarcadas < web.length;
                  }}
                  onChange={(e) => setSelecionados((lista) => comWeb(lista, web, e.target.checked))}
                />
                <span className="opcao-texto">
                  <strong>
                    <Icone nome="globo" /> Fontes da web
                  </strong>
                  <small>
                    {webMarcadas} de {web.length} {web.length === 1 ? 'página buscada' : 'páginas buscadas'} na web
                  </small>
                </span>
              </label>
              <PaginasWeb
                web={web}
                selecionados={selecionados}
                aoAlternar={alternarMaterial}
                classeItem="opcao-base"
              />
            </>
          )}
          {!materiais.length && <p className="vazio-base">Nenhum material enviado.</p>}
        </div>

        <footer className="fila">
          <Botao onClick={aoCancelar}>Cancelar</Botao>
          <Botao type="submit" variante="primario" icone="certo">
            {acao}
          </Botao>
        </footer>
      </form>
    </dialog>
  );
}
