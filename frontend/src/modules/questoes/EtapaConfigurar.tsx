import { useState } from 'react';
import { Botao, Segmentado } from '../../shared/components/UI';
import { QUANTIDADE_MAXIMA, type ConfiguracaoProva, type Dificuldade, type TipoQuestao } from './prova';

const DIFICULDADES: Record<string, Dificuldade> = { Fácil: 'facil', Médio: 'medio', Difícil: 'dificil' };
const TIPOS: Record<string, TipoQuestao> = { 'Múltipla escolha': 'multiplaEscolha', 'Certo ou errado': 'certoErrado' };

function rotuloDe<T>(mapa: Record<string, T>, valor: T): string {
  return Object.keys(mapa).find((k) => mapa[k] === valor) ?? '';
}

export function EtapaConfigurar({
  inicial,
  aoVoltar,
  aoGerar,
}: {
  inicial: ConfiguracaoProva;
  aoVoltar: () => void;
  aoGerar: (configuracao: ConfiguracaoProva) => void;
}) {
  const [assunto, setAssunto] = useState(inicial.assunto);
  const [quantidade, setQuantidade] = useState(inicial.quantidade);
  const [dificuldade, setDificuldade] = useState<Dificuldade>(inicial.dificuldade);
  const [tipo, setTipo] = useState<TipoQuestao>(inicial.tipo);
  const [nome, setNome] = useState(inicial.nome);

  const assuntoLimpo = assunto.trim();

  return (
    <section className="cartao" aria-labelledby="tituloEtapaConfigurar">
      <h2 id="tituloEtapaConfigurar" className="titulo-etapa">
        Novo caderno de questões
      </h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (assuntoLimpo) aoGerar({ nome: nome.trim(), assunto: assuntoLimpo, quantidade, dificuldade, tipo });
        }}
      >
        <div className="grupo-campo">
          <label className="rotulo-campo" htmlFor="provaAssunto">
            Assunto
          </label>
          <input
            id="provaAssunto"
            className="campo"
            placeholder="Ex.: encoder, decoder e transformers"
            maxLength={300}
            autoComplete="off"
            value={assunto}
            onChange={(e) => setAssunto(e.target.value)}
          />
        </div>

        <div className="grupo-campo">
          <label className="rotulo-campo" htmlFor="provaNome">
            Nome do caderno <span className="opcional">(opcional)</span>
          </label>
          <input
            id="provaNome"
            className="campo"
            placeholder={assuntoLimpo || 'Igual ao assunto'}
            maxLength={120}
            autoComplete="off"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
          />
        </div>

        <p className="nota sem-topo">
          Assunto, base, dificuldade e tipo ficam fixos no caderno; depois é só gerar mais questões nele.
        </p>

        <div className="config-linha">
          <div className="grupo-campo">
            <span className="rotulo-campo" id="rotuloQuantidade">
              Quantidade
            </span>
            <div className="contador" role="group" aria-labelledby="rotuloQuantidade">
              <button
                type="button"
                aria-label="Menos uma questão"
                disabled={quantidade <= 1}
                onClick={() => setQuantidade((q) => Math.max(1, q - 1))}
              >
                −
              </button>
              <output aria-live="polite">{quantidade}</output>
              <button
                type="button"
                aria-label="Mais uma questão"
                disabled={quantidade >= QUANTIDADE_MAXIMA}
                onClick={() => setQuantidade((q) => Math.min(QUANTIDADE_MAXIMA, q + 1))}
              >
                +
              </button>
            </div>
            <small className="nota">até {QUANTIDADE_MAXIMA} por prova</small>
          </div>
          <Segmentado
            rotulo="Dificuldade"
            opcoes={Object.keys(DIFICULDADES)}
            valor={rotuloDe(DIFICULDADES, dificuldade)}
            aoMudar={(v) => setDificuldade(DIFICULDADES[v] ?? 'medio')}
          />
          <Segmentado
            rotulo="Tipo"
            opcoes={Object.keys(TIPOS)}
            valor={rotuloDe(TIPOS, tipo)}
            aoMudar={(v) => setTipo(TIPOS[v] ?? 'multiplaEscolha')}
          />
        </div>

        <div className="fila">
          <Botao onClick={aoVoltar}>Trocar base</Botao>
          <Botao type="submit" variante="primario" icone="questoes" disabled={!assuntoLimpo}>
            Criar e gerar {quantidade} {quantidade === 1 ? 'questão' : 'questões'}
          </Botao>
        </div>
      </form>
    </section>
  );
}
