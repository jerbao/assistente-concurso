import { useEffect, useId, useMemo, useRef, useState } from 'react';
import type { Disciplina, Edital } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import { formatarData } from '../../shared/lib/datas';

interface DisciplinaVisivel {
  disciplina: Disciplina;
  topicos: string[];
}

function normalizar(texto: string): string {
  return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

/**
 * Disciplinas e tópicos que casam com o termo (sem acento nem maiúscula).
 * Se o nome da disciplina casa, mostra todos os tópicos dela; senão, só os tópicos que casam.
 */
export function filtrarDisciplinas(disciplinas: Disciplina[], termo: string): DisciplinaVisivel[] {
  const busca = normalizar(termo.trim());
  return disciplinas.flatMap((disciplina) => {
    const topicos = disciplina.topicos ?? [];
    if (!busca || normalizar(disciplina.nome).includes(busca)) return [{ disciplina, topicos }];
    const encontrados = topicos.filter((t) => normalizar(t).includes(busca));
    return encontrados.length ? [{ disciplina, topicos: encontrados }] : [];
  });
}

export function totalTopicos(disciplinas: Disciplina[]): number {
  return disciplinas.reduce((soma, d) => soma + (d.topicos?.length ?? 0), 0);
}

interface DialogoEditalProps {
  aberto: boolean;
  edital: Edital;
  aoFechar: () => void;
}

/** Tudo o que foi extraído do edital: cargo, banca, prova e o conteúdo programático com busca. */
export function DialogoEdital({ aberto, edital, aoFechar }: DialogoEditalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const idBusca = useId();
  const [termo, setTermo] = useState('');
  const [abertas, setAbertas] = useState<Set<string>>(new Set());

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (aberto && !dialog.open) {
      setTermo('');
      setAbertas(new Set());
      dialog.showModal();
    } else if (!aberto && dialog.open) {
      dialog.close();
    }
  }, [aberto]);

  const visiveis = useMemo(() => filtrarDisciplinas(edital.disciplinas, termo), [edital.disciplinas, termo]);
  const filtrando = termo.trim().length > 0;
  const topicosVisiveis = visiveis.reduce((soma, v) => soma + v.topicos.length, 0);
  const todasAbertas = visiveis.length > 0 && visiveis.every((v) => abertas.has(v.disciplina.nome));

  function alternar(nome: string, aberta: boolean) {
    setAbertas((atual) => {
      const nova = new Set(atual);
      if (aberta) nova.add(nome);
      else nova.delete(nome);
      return nova;
    });
  }

  const detalhes = [
    edital.orgao,
    `Banca ${edital.banca}`,
    `Prova ${formatarData(edital.dataProva)}`,
    edital.totalQuestoes != null ? `${edital.totalQuestoes} questões` : null,
    edital.formatoQuestoes,
  ].filter(Boolean);

  return (
    <dialog
      ref={dialogRef}
      className="dialogo-base dialogo-edital"
      aria-labelledby="tituloDialogoEdital"
      onCancel={(e) => {
        e.preventDefault();
        aoFechar();
      }}
      onClick={(e) => {
        // Clique no fundo escuro (fora do conteúdo) fecha.
        if (e.target === e.currentTarget) aoFechar();
      }}
    >
      <div className="dialogo-edital-corpo">
        <header>
          <p className="sobre-edital">Edital cadastrado</p>
          <h2 id="tituloDialogoEdital">
            <Icone nome="livro" /> {edital.cargo}
          </h2>
          <p>{detalhes.join(' · ')}</p>
          {edital.modulos && edital.modulos.length > 0 && (
            <ul className="modulos-edital" aria-label="Módulos da prova">
              {edital.modulos.map((m) => (
                <li key={m.nome}>
                  {m.nome}
                  {m.questoes != null && <small> · {m.questoes} questões</small>}
                </li>
              ))}
            </ul>
          )}
        </header>

        <div className="busca-edital">
          <label className="rotulo-campo" htmlFor={idBusca}>
            Buscar no conteúdo programático
          </label>
          <input
            id={idBusca}
            className="campo"
            type="search"
            placeholder="Ex.: crase, licitação, atos administrativos"
            value={termo}
            onChange={(e) => setTermo(e.target.value)}
          />
          <div className="fila resumo-busca-edital">
            <span className="nota sem-topo" aria-live="polite">
              {filtrando
                ? `${topicosVisiveis} ${topicosVisiveis === 1 ? 'tópico encontrado' : 'tópicos encontrados'} em ${visiveis.length} ${visiveis.length === 1 ? 'disciplina' : 'disciplinas'}`
                : `${edital.disciplinas.length} disciplinas · ${totalTopicos(edital.disciplinas)} tópicos`}
            </span>
            {!filtrando && visiveis.length > 0 && (
              <Botao
                variante="discreto pequeno"
                onClick={() => setAbertas(todasAbertas ? new Set() : new Set(visiveis.map((v) => v.disciplina.nome)))}
              >
                {todasAbertas ? 'Recolher tudo' : 'Expandir tudo'}
              </Botao>
            )}
          </div>
        </div>

        <div className="lista-disciplinas">
          {visiveis.map(({ disciplina, topicos }, posicao) => (
            <details
              key={`${posicao}-${disciplina.nome}`}
              className="disciplina-edital"
              open={filtrando || abertas.has(disciplina.nome)}
              onToggle={(e) => {
                if (!filtrando) alternar(disciplina.nome, e.currentTarget.open);
              }}
            >
              <summary>
                <span className="nome-disciplina">{disciplina.nome}</span>
                <span className="meta-disciplina">
                  {disciplina.questoes != null && <span>{disciplina.questoes} questões</span>}
                  <span>
                    {(disciplina.topicos ?? []).length} {(disciplina.topicos ?? []).length === 1 ? 'tópico' : 'tópicos'}
                  </span>
                </span>
              </summary>
              {disciplina.modulo && <p className="nota sem-topo">Módulo: {disciplina.modulo}</p>}
              {topicos.length > 0 ? (
                <ol className="topicos-edital">
                  {topicos.map((topico, indice) => (
                    <li key={`${indice}-${topico}`}>{topico}</li>
                  ))}
                </ol>
              ) : (
                <p className="nota sem-topo">O edital não lista tópicos para esta disciplina.</p>
              )}
            </details>
          ))}
          {visiveis.length === 0 && <p className="vazio-base">Nenhum tópico com “{termo.trim()}”.</p>}
        </div>

        <footer className="fila">
          <Botao variante="primario" onClick={aoFechar}>
            Fechar
          </Botao>
        </footer>
      </div>
    </dialog>
  );
}
