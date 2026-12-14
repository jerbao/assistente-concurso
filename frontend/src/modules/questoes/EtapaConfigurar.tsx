import { useState } from 'react';
import type { Disciplina } from '../../shared/api/tipos';
import { Botao, Segmentado } from '../../shared/components/UI';
import { DialogoTopicos, TAMANHO_MAXIMO_ASSUNTO } from './DialogoTopicos';
import { QUANTIDADE_MAXIMA, type ConfiguracaoProva, type Dificuldade, type TipoQuestao } from './prova';

const ATALHOS_QUANTIDADE = [5, 10, 20, 30];
const LINHAS_MINIMAS = 2;
const LINHAS_MAXIMAS = 8;

function linhasDoAssunto(assunto: string): string[] {
  return assunto
    .split('\n')
    .map((linha) => linha.trim())
    .filter(Boolean);
}

const DIFICULDADES: Record<string, Dificuldade> = { Fácil: 'facil', Médio: 'medio', Difícil: 'dificil' };
const TIPOS: Record<string, TipoQuestao> = { 'Múltipla escolha': 'multiplaEscolha', 'Certo ou errado': 'certoErrado' };

function rotuloDe<T>(mapa: Record<string, T>, valor: T): string {
  return Object.keys(mapa).find((k) => mapa[k] === valor) ?? '';
}

export function EtapaConfigurar({
  inicial,
  disciplinas = [],
  topicosMaterial = [],
  carregandoTopicos = false,
  aoVoltar,
  aoGerar,
  titulo = 'Novo caderno de questões',
  rotuloVoltar = 'Trocar base',
  verboGerar = 'Criar e gerar',
  ocupado = false,
}: {
  inicial: ConfiguracaoProva;
  /** Textos trocáveis: o mesmo formulário aparece dentro do Assistente, na confirmação do caderno. */
  titulo?: string;
  rotuloVoltar?: string;
  verboGerar?: string;
  ocupado?: boolean;
  /** Disciplinas do edital para escolher tópicos (o aluno ainda pode digitar qualquer assunto). */
  disciplinas?: Disciplina[];
  /** Tópicos de cada PDF marcado, um grupo por arquivo, no mesmo seletor. */
  topicosMaterial?: Disciplina[];
  /** Primeira leitura dos PDFs (o modelo agrupa os títulos): mostra o botão ocupado. */
  carregandoTopicos?: boolean;
  aoVoltar: () => void;
  aoGerar: (configuracao: ConfiguracaoProva) => void;
}) {
  const [assunto, setAssunto] = useState(inicial.assunto);
  const [quantidade, setQuantidade] = useState(inicial.quantidade);
  const [dificuldade, setDificuldade] = useState<Dificuldade>(inicial.dificuldade);
  const [tipo, setTipo] = useState<TipoQuestao>(inicial.tipo);
  const [nome, setNome] = useState(inicial.nome);
  const [escolhendo, setEscolhendo] = useState(false);

  const topicos = linhasDoAssunto(assunto);
  const assuntoLimpo = topicos.join('\n');
  const linhasVisiveis = Math.min(LINHAS_MAXIMAS, Math.max(LINHAS_MINIMAS, assunto.split('\n').length + 1));
  const temEdital = disciplinas.length > 0;
  const temMaterial = topicosMaterial.length > 0;
  const grupos = [...disciplinas, ...topicosMaterial];
  const origem = temEdital && temMaterial ? '' : temEdital ? ' do edital' : ' do material';

  return (
    <section className="cartao" aria-labelledby="tituloEtapaConfigurar">
      <h2 id="tituloEtapaConfigurar" className="titulo-etapa">
        {titulo}
      </h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (assuntoLimpo) aoGerar({ nome: nome.trim(), assunto: assuntoLimpo, quantidade, dificuldade, tipo });
        }}
      >
        <div className="grupo-campo">
          <div className="titulo-grupo">
            <label className="rotulo-campo" htmlFor="provaAssunto">
              Assunto {topicos.length > 1 && <span className="opcional">({topicos.length} tópicos)</span>}
            </label>
            {grupos.length > 0 && (
              <Botao variante="discreto pequeno" icone="livro" onClick={() => setEscolhendo(true)}>
                Escolher tópicos{origem}
              </Botao>
            )}
            {!temMaterial && carregandoTopicos && (
              <Botao variante="discreto pequeno" icone="livro" ocupado disabled>
                Lendo tópicos do material…
              </Botao>
            )}
          </div>
          <textarea
            id="provaAssunto"
            className="campo campo-assunto"
            placeholder={'Ex.: encoder, decoder e transformers\nPara vários tópicos, um por linha'}
            maxLength={TAMANHO_MAXIMO_ASSUNTO}
            rows={linhasVisiveis}
            value={assunto}
            onChange={(e) => setAssunto(e.target.value)}
          />
          <small className="nota">
            Um tópico por linha; as questões se dividem entre eles.
            {temEdital && !temMaterial && ' Ou escolha direto dos tópicos do edital.'}
            {temMaterial && ' Ou escolha os tópicos do material, até um PDF inteiro.'}
          </small>
        </div>

        <div className="grupo-campo">
          <label className="rotulo-campo" htmlFor="provaNome">
            Nome do caderno <span className="opcional">(opcional)</span>
          </label>
          <input
            id="provaNome"
            className="campo"
            placeholder={
              topicos.length > 1
                ? `${topicos[0]} e mais ${topicos.length - 1} tópico(s)`
                : assuntoLimpo || 'Igual ao assunto'
            }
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
            <div className="atalhos-quantidade" role="group" aria-label="Atalhos de quantidade">
              {ATALHOS_QUANTIDADE.map((n) => (
                <button
                  key={n}
                  type="button"
                  className={n === quantidade ? 'ativo' : undefined}
                  aria-pressed={n === quantidade}
                  onClick={() => setQuantidade(n)}
                >
                  {n}
                </button>
              ))}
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
          <Botao onClick={aoVoltar} disabled={ocupado}>
            {rotuloVoltar}
          </Botao>
          <Botao type="submit" variante="primario" icone="questoes" disabled={!assuntoLimpo} ocupado={ocupado}>
            {verboGerar} {quantidade} {quantidade === 1 ? 'questão' : 'questões'}
          </Botao>
        </div>
      </form>
      {/* Fora do <form>: o popup tem o próprio form, e form dentro de form envia os dois. */}
      {grupos.length > 0 && (
        <DialogoTopicos
          aberto={escolhendo}
          disciplinas={grupos}
          materiais={topicosMaterial.map((g) => g.nome)}
          titulo={`Tópicos${origem}`}
          selecionados={topicos}
          aoFechar={() => setEscolhendo(false)}
          aoConfirmar={(escolhidos) => {
            setAssunto(escolhidos.join('\n'));
            setEscolhendo(false);
          }}
        />
      )}
    </section>
  );
}
