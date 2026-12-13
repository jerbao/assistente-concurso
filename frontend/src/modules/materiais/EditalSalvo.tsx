import { useState } from 'react';
import { useApp } from '../../app/AppContext';
import { cabecalhoUsuario, clienteApi, extrairErro } from '../../shared/api/cliente';
import type { Edital } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import { formatarData } from '../../shared/lib/datas';
import { DialogoEdital, totalTopicos } from './DialogoEdital';

interface EditalSalvoProps {
  edital: Edital;
  /** Chamado depois de excluir, para recarregar o edital do aluno. */
  aoExcluir: () => void;
}

function plural(quantidade: number, singular: string, varios: string): string {
  return `${quantidade} ${quantidade === 1 ? singular : varios}`;
}

/** Card do edital cadastrado: resumo do cargo, botão de expandir (abre tudo) e de excluir. */
export function EditalSalvo({ edital, aoExcluir }: EditalSalvoProps) {
  const { avisar } = useApp();
  const [aberto, setAberto] = useState(false);
  const [excluindo, setExcluindo] = useState(false);

  const subtitulo = [edital.orgao, edital.banca].filter(Boolean).join(' · ');
  const numeros = [
    `Prova ${formatarData(edital.dataProva)}`,
    plural(edital.disciplinas.length, 'disciplina', 'disciplinas'),
    plural(totalTopicos(edital.disciplinas), 'tópico', 'tópicos'),
    edital.totalQuestoes != null ? plural(edital.totalQuestoes, 'questão', 'questões') : null,
  ].filter(Boolean);

  async function excluir() {
    const confirmou = window.confirm(
      `Excluir o edital "${edital.cargo}"? Disciplinas, tópicos e data da prova saem do app. Seu material de estudo continua.`,
    );
    if (!confirmou) return;
    setExcluindo(true);
    try {
      const { error, response } = await clienteApi.DELETE('/edital', { params: { header: cabecalhoUsuario() } });
      if (error) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      avisar('Edital excluído.', 'certo');
      aoExcluir();
    } catch {
      avisar('Não consegui excluir o edital agora. Tente de novo.', 'alerta');
    } finally {
      setExcluindo(false);
    }
  }

  return (
    <article className="edital-salvo" aria-labelledby="tituloEditalSalvo">
      <button type="button" className="edital-salvo-corpo" onClick={() => setAberto(true)}>
        <span className="edital-salvo-icone" aria-hidden="true">
          <Icone nome="livro" />
        </span>
        <span className="edital-salvo-texto">
          <strong id="tituloEditalSalvo">{edital.cargo}</strong>
          {subtitulo && <small>{subtitulo}</small>}
          <span className="edital-salvo-numeros">
            {numeros.map((n) => (
              <span key={n}>{n}</span>
            ))}
          </span>
        </span>
      </button>
      <div className="edital-salvo-acoes">
        <Botao variante="pequeno" icone="expandir" onClick={() => setAberto(true)}>
          Expandir
        </Botao>
        <Botao
          variante="discreto pequeno"
          className="excluir-edital"
          icone="lixeira"
          ocupado={excluindo}
          textoOcupado="Excluindo…"
          onClick={() => void excluir()}
        >
          Excluir
        </Botao>
      </div>
      <DialogoEdital aberto={aberto} edital={edital} aoFechar={() => setAberto(false)} />
    </article>
  );
}
