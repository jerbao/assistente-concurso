import { useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { useEdital } from '../../shared/api/hooks';
import { SeletorTopico, textoAssunto } from '../../shared/components/SeletorTopico';
import { Botao, CabecalhoTela, Segmentado } from '../../shared/components/UI';
import { PainelChat, type PainelChatHandle } from '../chat/PainelChat';

export function TelaResumos() {
  const { usuario, emBreve } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const chatRef = useRef<PainelChatHandle>(null);
  const [temMensagens, setTemMensagens] = useState(false);
  const [disciplina, setDisciplina] = useState('');
  const [topico, setTopico] = useState('');
  const [formato, setFormato] = useState('Resumo corrido');

  function gerarResumo() {
    const assunto = textoAssunto(edital, disciplina, topico);
    if (!assunto) return;
    if (formato === 'Mapa mental') {
      emBreve('Mapa mental');
      return;
    }
    const estilo = formato === 'Tópicos-chave' ? 'em tópicos curtos' : 'em texto corrido';
    chatRef.current?.pedir(
      `Faça um resumo ${estilo} sobre ${assunto} usando só o meu material, citando arquivo e página. Se o material não tiver o conteúdo, diga isso.`,
    );
  }

  return (
    <div>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Resumos"
        texto="Resumo de um tópico do edital a partir do seu material."
        acoes={
          temMensagens ? (
            <Botao icone="refazer" onClick={() => chatRef.current?.reiniciar()}>
              Nova conversa
            </Botao>
          ) : undefined
        }
      />
      <section className="cartao">
        <SeletorTopico
          edital={edital}
          prefixo="resumos"
          disciplina={disciplina}
          topico={topico}
          aoMudarDisciplina={setDisciplina}
          aoMudarTopico={setTopico}
        />
        <Segmentado
          rotulo="Formato"
          opcoes={['Resumo corrido', 'Tópicos-chave', 'Mapa mental']}
          valor={formato}
          aoMudar={setFormato}
        />
        <div className="fila">
          <Botao icone="brilho" variante="primario" onClick={gerarResumo}>
            Gerar resumo
          </Botao>
          <Botao icone="cartoes" onClick={() => emBreve('Flashcards')}>
            Virar flashcards
          </Botao>
          <Botao icone="baixar" onClick={() => emBreve('Baixar resumo em PDF')}>
            Baixar PDF
          </Botao>
        </div>
      </section>
      <PainelChat
        ref={chatRef}
        modo="resumos"
        placeholder="Aprofundar ou simplificar..."
        aoMudarMensagens={setTemMensagens}
      />
    </div>
  );
}
