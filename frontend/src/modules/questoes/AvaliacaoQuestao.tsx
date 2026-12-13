import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useId, useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import type { AvaliacaoQuestao as Avaliacao, Caderno, QuestaoCaderno, ReporteQuestao } from '../../shared/api/tipos';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import { avaliarQuestao, chaveCaderno, reportarQuestao } from './api';

type Motivo = ReporteQuestao['motivo'];

export const MOTIVOS: { valor: Motivo; rotulo: string }[] = [
  { valor: 'gabaritoErrado', rotulo: 'O gabarito está errado' },
  { valor: 'enunciadoConfuso', rotulo: 'Enunciado ou alternativas confusos' },
  { valor: 'foraDoTopico', rotulo: 'Não é sobre o tópico' },
  { valor: 'fonteNaoConfere', rotulo: 'A fonte não diz isso' },
  { valor: 'outro', rotulo: 'Outro problema' },
];
const TAMANHO_COMENTARIO = 1000;

interface AvaliacaoQuestaoProps {
  cadernoId: string;
  questao: QuestaoCaderno;
}

/** Gostei / não gostei e "reportar erro" de uma questão do caderno. */
export function AvaliacaoQuestao({ cadernoId, questao }: AvaliacaoQuestaoProps) {
  const { usuario, avisar } = useApp();
  const cliente = useQueryClient();
  const [reportando, setReportando] = useState(false);
  const avaliacao = questao.avaliacao ?? null;

  function mudarQuestao(mudanca: Partial<QuestaoCaderno>) {
    cliente.setQueryData<Caderno>(
      chaveCaderno(usuario, cadernoId),
      (atual) =>
        atual && {
          ...atual,
          questoes: (atual.questoes ?? []).map((q) => (q.id === questao.id ? { ...q, ...mudanca } : q)),
        },
    );
  }

  async function avaliar(nova: Avaliacao) {
    const escolhida = nova === avaliacao ? null : nova;
    mudarQuestao({ avaliacao: escolhida });
    const resultado = await avaliarQuestao(cadernoId, questao.id, escolhida);
    if (!resultado.ok) {
      mudarQuestao({ avaliacao });
      avisar(resultado.erro, 'alerta');
    }
  }

  return (
    <div className="avaliacao-questao">
      <span className="nota sem-topo" id={`rotuloAvaliacao-${questao.id}`}>
        Esta questão ficou boa?
      </span>
      <div className="fila" role="group" aria-labelledby={`rotuloAvaliacao-${questao.id}`}>
        <button
          type="button"
          className={`botao-avaliacao ${avaliacao === 'gostei' ? 'ativo gostei' : ''}`.trim()}
          aria-pressed={avaliacao === 'gostei'}
          aria-label="Gostei"
          title="Gostei"
          onClick={() => void avaliar('gostei')}
        >
          <Icone nome="util" />
        </button>
        <button
          type="button"
          className={`botao-avaliacao ${avaliacao === 'naoGostei' ? 'ativo nao-gostei' : ''}`.trim()}
          aria-pressed={avaliacao === 'naoGostei'}
          aria-label="Não gostei"
          title="Não gostei"
          onClick={() => void avaliar('naoGostei')}
        >
          <Icone nome="naoUtil" />
        </button>
        {questao.reportada ? (
          <span className="reportada">
            <Icone nome="bandeira" /> Erro reportado
          </span>
        ) : (
          <Botao variante="discreto pequeno" icone="bandeira" onClick={() => setReportando(true)}>
            Reportar erro
          </Botao>
        )}
      </div>
      <DialogoReporte
        aberto={reportando}
        cadernoId={cadernoId}
        questaoId={questao.id}
        aoFechar={() => setReportando(false)}
        aoReportar={() => {
          mudarQuestao({ reportada: true });
          setReportando(false);
          avisar('Obrigado! O erro foi registrado.', 'certo');
        }}
      />
    </div>
  );
}

interface DialogoReporteProps {
  aberto: boolean;
  cadernoId: string;
  questaoId: string;
  aoFechar: () => void;
  aoReportar: () => void;
}

function DialogoReporte({ aberto, cadernoId, questaoId, aoFechar, aoReportar }: DialogoReporteProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const idComentario = useId();
  const [motivo, setMotivo] = useState<Motivo | null>(null);
  const [comentario, setComentario] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState('');

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (aberto && !dialog.open) {
      setMotivo(null);
      setComentario('');
      setErro('');
      dialog.showModal();
    } else if (!aberto && dialog.open) {
      dialog.close();
    }
  }, [aberto]);

  async function enviar() {
    if (!motivo || enviando) return;
    setEnviando(true);
    setErro('');
    const resultado = await reportarQuestao(cadernoId, questaoId, { motivo, comentario: comentario.trim() });
    setEnviando(false);
    if (resultado.ok) aoReportar();
    else setErro(resultado.erro);
  }

  return (
    <dialog
      ref={dialogRef}
      className="dialogo-base dialogo-reporte"
      aria-labelledby={`tituloReporte-${questaoId}`}
      onCancel={(e) => {
        e.preventDefault();
        aoFechar();
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void enviar();
        }}
      >
        <h2 id={`tituloReporte-${questaoId}`}>
          <Icone nome="bandeira" /> Reportar erro na questão
        </h2>
        <fieldset className="motivos-reporte">
          <legend className="rotulo-campo">O que está errado?</legend>
          {MOTIVOS.map((m) => (
            <label key={m.valor} className="opcao-topico">
              <input
                type="radio"
                name={`motivo-${questaoId}`}
                value={m.valor}
                checked={motivo === m.valor}
                onChange={() => setMotivo(m.valor)}
              />
              <span>{m.rotulo}</span>
            </label>
          ))}
        </fieldset>
        <div className="grupo-campo">
          <label className="rotulo-campo" htmlFor={idComentario}>
            Detalhes <span className="opcional">(opcional)</span>
          </label>
          <textarea
            id={idComentario}
            className="campo"
            rows={3}
            maxLength={TAMANHO_COMENTARIO}
            placeholder="Ex.: a alternativa C também está certa, segundo a página 12."
            value={comentario}
            onChange={(e) => setComentario(e.target.value)}
          />
        </div>
        {erro && (
          <p className="erro-campo" role="alert">
            {erro}
          </p>
        )}
        <div className="fila rodape-topicos">
          <span />
          <span className="fila">
            <Botao onClick={aoFechar}>Cancelar</Botao>
            <Botao
              type="submit"
              variante="primario"
              icone="enviar"
              disabled={!motivo}
              ocupado={enviando}
              textoOcupado="Enviando…"
            >
              Enviar
            </Botao>
          </span>
        </div>
      </form>
    </dialog>
  );
}
