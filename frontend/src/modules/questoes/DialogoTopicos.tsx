import { useEffect, useId, useMemo, useRef, useState } from 'react';
import type { Disciplina } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Alerta, Botao } from '../../shared/components/UI';
import { filtrarDisciplinas } from '../materiais/DialogoEdital';

/** Mesmos limites do servidor (questoes.MAX_TOPICOS_ASSUNTO e TAMANHO_MAXIMO_ASSUNTO). */
export const MAX_TOPICOS = 40;
export const TAMANHO_MAXIMO_ASSUNTO = 2000;

interface DialogoTopicosProps {
  aberto: boolean;
  disciplinas: Disciplina[];
  selecionados: string[];
  /** Grupos que são PDFs (e não disciplinas do edital): mudam o rótulo de marcar tudo. */
  materiais?: string[];
  titulo?: string;
  aoConfirmar: (topicos: string[]) => void;
  aoFechar: () => void;
}

/** Escolha de tópicos do edital ou dos PDFs, com caixas de seleção, busca e "marcar a disciplina (ou o PDF) inteira". */
export function DialogoTopicos({
  aberto,
  disciplinas,
  selecionados,
  materiais = [],
  titulo = 'Tópicos do edital',
  aoConfirmar,
  aoFechar,
}: DialogoTopicosProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const idBusca = useId();
  const [termo, setTermo] = useState('');
  const [marcados, setMarcados] = useState<string[]>([]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (aberto && !dialog.open) {
      setTermo('');
      setMarcados(selecionados);
      dialog.showModal();
    } else if (!aberto && dialog.open) {
      dialog.close();
    }
  }, [aberto, selecionados]);

  const visiveis = useMemo(() => filtrarDisciplinas(disciplinas, termo), [disciplinas, termo]);
  const filtrando = termo.trim().length > 0;
  const tamanho = marcados.join('\n').length;
  const excedeu = marcados.length > MAX_TOPICOS || tamanho > TAMANHO_MAXIMO_ASSUNTO;

  function alternar(topico: string) {
    setMarcados((lista) => (lista.includes(topico) ? lista.filter((t) => t !== topico) : [...lista, topico]));
  }

  function alternarTodos(topicos: string[], marcar: boolean) {
    setMarcados((lista) =>
      marcar ? [...lista, ...topicos.filter((t) => !lista.includes(t))] : lista.filter((t) => !topicos.includes(t)),
    );
  }

  return (
    <dialog
      ref={dialogRef}
      className="dialogo-base dialogo-edital dialogo-topicos"
      aria-labelledby="tituloDialogoTopicos"
      onCancel={(e) => {
        e.preventDefault();
        aoFechar();
      }}
    >
      <form
        className="dialogo-edital-corpo"
        onSubmit={(e) => {
          e.preventDefault();
          if (!excedeu) aoConfirmar(marcados);
        }}
      >
        <header>
          <h2 id="tituloDialogoTopicos">
            <Icone nome="livro" /> {titulo}
          </h2>
          <p>Marque um ou vários. As questões se dividem entre os tópicos marcados.</p>
        </header>

        <div className="busca-edital">
          <label className="rotulo-campo" htmlFor={idBusca}>
            Buscar tópico
          </label>
          <input
            id={idBusca}
            className="campo"
            type="search"
            placeholder="Ex.: crase, regressão, SQL"
            value={termo}
            onChange={(e) => setTermo(e.target.value)}
          />
        </div>

        <div className="lista-disciplinas">
          {visiveis.map(({ disciplina, topicos }, posicao) => {
            const marcadosAqui = topicos.filter((t) => marcados.includes(t)).length;
            const todos = topicos.length > 0 && marcadosAqui === topicos.length;
            const ehPdf = materiais.includes(disciplina.nome);
            return (
              <details
                key={`${posicao}-${disciplina.nome}`}
                className="disciplina-edital"
                open={filtrando || undefined}
              >
                <summary>
                  <span className="nome-disciplina">{disciplina.nome}</span>
                  <span className="meta-disciplina">
                    {marcadosAqui > 0 && <span className="marcados-disciplina">{marcadosAqui} marcados</span>}
                    <span>
                      {topicos.length} {topicos.length === 1 ? 'tópico' : 'tópicos'}
                    </span>
                  </span>
                </summary>
                <label className="opcao-topico opcao-todos">
                  <input
                    type="checkbox"
                    checked={todos}
                    ref={(el) => {
                      if (el) el.indeterminate = marcadosAqui > 0 && !todos;
                    }}
                    onChange={(e) => alternarTodos(topicos, e.target.checked)}
                  />
                  <span>
                    {filtrando ? 'Marcar os encontrados' : ehPdf ? 'Marcar o PDF inteiro' : 'Marcar a disciplina inteira'}
                  </span>
                </label>
                {topicos.map((topico, indice) => (
                  <label key={`${indice}-${topico}`} className="opcao-topico">
                    <input type="checkbox" checked={marcados.includes(topico)} onChange={() => alternar(topico)} />
                    <span>{topico}</span>
                  </label>
                ))}
              </details>
            );
          })}
          {visiveis.length === 0 && <p className="vazio-base">Nenhum tópico com “{termo.trim()}”.</p>}
        </div>

        {excedeu && (
          <Alerta tipo="aviso">
            Marque no máximo {MAX_TOPICOS} tópicos (ou menos texto): o pedido fica grande demais para uma prova só.
          </Alerta>
        )}

        <footer className="fila rodape-topicos">
          <span className="nota sem-topo" aria-live="polite">
            {marcados.length} {marcados.length === 1 ? 'tópico marcado' : 'tópicos marcados'}
          </span>
          <span className="fila">
            {marcados.length > 0 && (
              <Botao variante="discreto" onClick={() => setMarcados([])}>
                Limpar
              </Botao>
            )}
            <Botao onClick={aoFechar}>Cancelar</Botao>
            <Botao type="submit" variante="primario" icone="certo" disabled={!marcados.length || excedeu}>
              Usar {marcados.length || ''} {marcados.length === 1 ? 'tópico' : 'tópicos'}
            </Botao>
          </span>
        </footer>
      </form>
    </dialog>
  );
}
