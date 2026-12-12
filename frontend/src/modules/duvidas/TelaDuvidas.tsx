import { useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Botao, CabecalhoTela } from '../../shared/components/UI';
import { PainelChat, type PainelChatHandle } from '../chat/PainelChat';

export function TelaDuvidas() {
  const chatRef = useRef<PainelChatHandle>(null);
  const [temMensagens, setTemMensagens] = useState(false);
  const [busca] = useSearchParams();
  const [pergunta] = useState(() => (busca.get('pergunta') ?? '').trim().slice(0, 300));

  return (
    <div>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Dúvidas"
        texto="Pergunte sobre qualquer ponto do seu material. As respostas citam arquivo e página."
        acoes={
          temMensagens ? (
            <Botao icone="refazer" onClick={() => chatRef.current?.reiniciar()}>
              Nova conversa
            </Botao>
          ) : undefined
        }
      />
      <PainelChat
        ref={chatRef}
        modo="duvidas"
        placeholder="Pergunte sobre o seu material ou o edital..."
        boasVindas="Oi! Pergunte qualquer ponto do seu material ou do edital. Eu respondo citando arquivo e página."
        respostasRapidas={['Explique com um exemplo', 'Resuma em tópicos', 'Onde isso cai na prova?']}
        aoMudarMensagens={setTemMensagens}
        textoInicial={pergunta}
      />
    </div>
  );
}
