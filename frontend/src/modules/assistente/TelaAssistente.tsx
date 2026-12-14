import { useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Botao, CabecalhoTela } from '../../shared/components/UI';
import { PainelChat, type PainelChatHandle } from '../chat/PainelChat';

/** Chat geral da plataforma: tira dúvidas com fonte e cria cadernos de questões, resumos e o plano. */
export function TelaAssistente() {
  const chatRef = useRef<PainelChatHandle>(null);
  const [temMensagens, setTemMensagens] = useState(false);
  const [busca] = useSearchParams();
  const [pergunta] = useState(() => (busca.get('pergunta') ?? '').trim().slice(0, 300));

  return (
    <div>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Assistente"
        texto="Tire dúvidas sobre o seu material, com arquivo e página, ou peça um caderno de questões, um resumo ou o seu plano de estudos direto por aqui."
        acoes={
          temMensagens ? (
            <Botao icone="refazer" onClick={() => chatRef.current?.reiniciar()}>
              Nova conversa
            </Botao>
          ) : undefined
        }
      />
      {/* O modo continua "duvidas": é a chave das conversas já guardadas neste navegador. */}
      <PainelChat
        ref={chatRef}
        modo="duvidas"
        placeholder="Pergunte sobre o material ou peça um caderno, um resumo ou o seu plano..."
        boasVindas="Oi! Posso explicar qualquer ponto do seu material, citando arquivo e página, montar um caderno de questões, fazer um resumo ou o seu plano de estudos. É só pedir ou usar os atalhos abaixo."
        respostasRapidas={['Explique com um exemplo', 'Resuma em tópicos', 'Gere um caderno de questões sobre isso']}
        aoMudarMensagens={setTemMensagens}
        textoInicial={pergunta}
      />
    </div>
  );
}
