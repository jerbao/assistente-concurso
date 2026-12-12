import { useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { useEdital } from '../../shared/api/hooks';
import { SeletorTopico, textoAssunto } from '../../shared/components/SeletorTopico';
import { Botao, CabecalhoTela, Segmentado } from '../../shared/components/UI';
import { PainelChat, type PainelChatHandle } from '../chat/PainelChat';

export function TelaQuestoes() {
  const { usuario, emBreve } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const chatRef = useRef<PainelChatHandle>(null);
  const [temMensagens, setTemMensagens] = useState(false);
  const [aba, setAba] = useState<'questao' | 'simulado'>('questao');
  const [disciplina, setDisciplina] = useState('');
  const [topico, setTopico] = useState('');
  const [tipoQuestao, setTipoQuestao] = useState('Múltipla escolha');
  const [quantidade, setQuantidade] = useState(30);
  const [tempo, setTempo] = useState(90);

  function gerarQuestao() {
    const assunto = textoAssunto(edital, disciplina, topico);
    if (!assunto) return;
    const formato =
      tipoQuestao === 'Múltipla escolha' ? 'de múltipla escolha' : 'de certo ou errado';
    chatRef.current?.pedir(
      `Gere uma questão ${formato} no estilo da banca sobre ${assunto}, baseada no meu material e citando arquivo e página. Não mostre o gabarito antes da minha resposta.`,
    );
  }

  return (
    <div>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Questões e simulado"
        texto="Questões no estilo da banca, corrigidas e registradas no seu desempenho."
        acoes={
          temMensagens ? (
            <Botao icone="refazer" onClick={() => chatRef.current?.reiniciar()}>
              Nova conversa
            </Botao>
          ) : undefined
        }
      />
      <section className="cartao">
        <div className="abas" role="tablist" aria-label="Tipo de treino">
          <button
            type="button"
            role="tab"
            aria-selected={aba === 'questao'}
            onClick={() => setAba('questao')}
          >
            Questão avulsa
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={aba === 'simulado'}
            onClick={() => setAba('simulado')}
          >
            Simulado
          </button>
        </div>

        <div role="tabpanel">
          {aba === 'questao' ? (
            <div>
              <SeletorTopico
                edital={edital}
                prefixo="questoes"
                disciplina={disciplina}
                topico={topico}
                aoMudarDisciplina={setDisciplina}
                aoMudarTopico={setTopico}
              />
              <Segmentado
                rotulo="Tipo"
                opcoes={['Múltipla escolha', 'Certo ou errado']}
                valor={tipoQuestao}
                aoMudar={setTipoQuestao}
              />
              <div className="fila">
                <Botao icone="questoes" variante="primario" onClick={gerarQuestao}>
                  Gerar questão
                </Botao>
                <Botao
                  icone="grafico"
                  onClick={() => chatRef.current?.pedir('Mostre meu desempenho por tópico.')}
                >
                  Meu desempenho
                </Botao>
              </div>
              <p className="nota">
                Responda na caixa abaixo (ex.: &apos;Minha resposta é B&apos;) para corrigir e registrar.
              </p>
            </div>
          ) : (
            <div>
              <p>
                <span className="selo" data-sem-margem="true">
                  em breve
                </span>
              </p>
              <div className="duas-colunas">
                <div className="grupo-campo">
                  <label className="rotulo-campo" htmlFor="simuladoQtd">
                    Número de questões: <strong>{quantidade}</strong>
                  </label>
                  <input
                    id="simuladoQtd"
                    type="range"
                    min={10}
                    max={120}
                    step={10}
                    value={quantidade}
                    onChange={(e) => setQuantidade(Number(e.target.value))}
                  />
                </div>
                <div className="grupo-campo">
                  <label className="rotulo-campo" htmlFor="simuladoTempo">
                    Tempo (minutos): <strong>{tempo}</strong>
                  </label>
                  <input
                    id="simuladoTempo"
                    type="range"
                    min={30}
                    max={300}
                    step={30}
                    value={tempo}
                    onChange={(e) => setTempo(Number(e.target.value))}
                  />
                </div>
              </div>
              <p className="nota">
                Disciplinas:{' '}
                {(edital?.disciplinas ?? []).map((d) => d.nome).join(', ') || 'todas'}
              </p>
              <div className="fila espaco-topo">
                <Botao
                  icone="cronometro"
                  variante="primario"
                  onClick={() => emBreve('Simulado cronometrado')}
                >
                  Começar simulado
                </Botao>
              </div>
            </div>
          )}
        </div>
      </section>
      <PainelChat
        ref={chatRef}
        modo="questoes"
        placeholder="Sua resposta ou pedido..."
        aoMudarMensagens={setTemMensagens}
      />
    </div>
  );
}
