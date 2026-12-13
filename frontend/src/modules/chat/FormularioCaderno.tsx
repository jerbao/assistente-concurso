import type { Disciplina } from '../../shared/api/tipos';
import { EtapaConfigurar } from '../questoes/EtapaConfigurar';
import { QUANTIDADE_MAXIMA, type ConfiguracaoProva, type Dificuldade, type TipoQuestao } from '../questoes/prova';
import '../questoes/questoes.css';

export interface ConfiguracaoCadernoChat {
  assunto: string;
  quantidade: number;
  tipo: TipoQuestao;
  dificuldade: Dificuldade;
  nome: string;
}

const PADRAO_QUANTIDADE = 10;

function texto(valor: unknown): string {
  return typeof valor === 'string' ? valor : '';
}

/** O que o modelo preencheu vira o ponto de partida; o que faltar fica no padrão para o estudante ajustar. */
export function configuracaoInicial(argumentos: Record<string, unknown>): ConfiguracaoProva {
  const quantidade = Number(argumentos.quantidade);
  return {
    nome: texto(argumentos.nome),
    assunto: texto(argumentos.assunto),
    quantidade:
      Number.isInteger(quantidade) && quantidade >= 1 && quantidade <= QUANTIDADE_MAXIMA
        ? quantidade
        : PADRAO_QUANTIDADE,
    tipo: argumentos.tipo === 'certoErrado' ? 'certoErrado' : 'multiplaEscolha',
    dificuldade:
      argumentos.dificuldade === 'facil' || argumentos.dificuldade === 'dificil' ? argumentos.dificuldade : 'medio',
  };
}

/** Confirmação do caderno dentro do chat: o mesmo formulário da tela Questões, já preenchido. */
export function FormularioCaderno({
  argumentos,
  disciplinas,
  ocupado,
  aoGerar,
  aoCancelar,
}: {
  argumentos: Record<string, unknown>;
  disciplinas: Disciplina[];
  ocupado: boolean;
  aoGerar: (configuracao: ConfiguracaoCadernoChat) => void;
  aoCancelar: () => void;
}) {
  return (
    <EtapaConfigurar
      inicial={configuracaoInicial(argumentos)}
      disciplinas={disciplinas}
      titulo="Confira o caderno antes de gerar"
      rotuloVoltar="Cancelar"
      verboGerar="Gerar"
      ocupado={ocupado}
      aoVoltar={aoCancelar}
      aoGerar={({ assunto, quantidade, tipo, dificuldade, nome }) =>
        aoGerar({ assunto, quantidade, tipo, dificuldade, nome })
      }
    />
  );
}
