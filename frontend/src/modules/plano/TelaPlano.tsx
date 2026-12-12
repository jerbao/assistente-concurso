import { useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { Botao, CabecalhoTela } from '../../shared/components/UI';
import { PainelChat, type PainelChatHandle } from '../chat/PainelChat';

export function TelaPlano() {
  const { emBreve } = useApp();
  const chatRef = useRef<PainelChatHandle>(null);
  const [temMensagens, setTemMensagens] = useState(false);
  const [horasSemana, setHorasSemana] = useState(12);
  const [dificuldade, setDificuldade] = useState('');

  function montarPlano() {
    const extra = dificuldade.trim() ? ` Tenho mais dificuldade em: ${dificuldade.trim()}.` : '';
    chatRef.current?.pedir(
      `Monte um plano de estudos semanal com ${horasSemana} horas por semana até a prova, priorizando as disciplinas do edital e minhas revisões pendentes.${extra}`,
    );
  }

  return (
    <div>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Plano de estudos"
        texto="Um cronograma até a prova, pesando as disciplinas do edital."
        acoes={
          temMensagens ? (
            <Botao icone="refazer" onClick={() => chatRef.current?.reiniciar()}>
              Nova conversa
            </Botao>
          ) : undefined
        }
      />
      <section className="cartao">
        <div className="duas-colunas">
          <div className="grupo-campo">
            <label className="rotulo-campo" htmlFor="horasSemana">
              Horas por semana: <strong>{horasSemana}h</strong>
            </label>
            <input
              id="horasSemana"
              type="range"
              min={2}
              max={40}
              step={1}
              value={horasSemana}
              onChange={(e) => setHorasSemana(Number(e.target.value))}
            />
          </div>
          <div className="grupo-campo">
            <label className="rotulo-campo" htmlFor="dificuldadePlano">
              Maior dificuldade (opcional)
            </label>
            <input
              id="dificuldadePlano"
              className="campo"
              placeholder="Ex.: Direito Administrativo"
              value={dificuldade}
              onChange={(e) => setDificuldade(e.target.value)}
            />
          </div>
        </div>
        <div className="fila">
          <Botao icone="brilho" variante="primario" onClick={montarPlano}>
            Montar plano
          </Botao>
          <Botao
            icone="repetir"
            onClick={() => chatRef.current?.pedir('Quais revisões eu tenho para hoje?')}
          >
            Revisões de hoje
          </Botao>
          <Botao icone="calendario" onClick={() => emBreve('Exportar para agenda')}>
            Exportar agenda
          </Botao>
        </div>
      </section>
      <PainelChat
        ref={chatRef}
        modo="plano"
        placeholder="Ajustar horas, priorizar uma disciplina..."
        aoMudarMensagens={setTemMensagens}
      />
    </div>
  );
}
