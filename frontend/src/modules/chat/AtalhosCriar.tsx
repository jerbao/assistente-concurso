import { Icone, type NomeIcone } from '../../shared/components/Icone';

export interface Atalho {
  id: 'caderno' | 'resumo' | 'plano';
  icone: NomeIcone;
  titulo: string;
  descricao: string;
  /** Começo do pedido que vai para a caixa de mensagem; o estudante completa e envia. */
  pedido: string;
}

export const ATALHOS: Atalho[] = [
  {
    id: 'caderno',
    icone: 'questoes',
    titulo: 'Caderno de questões',
    descricao: 'Você confere quantidade e dificuldade antes de gerar',
    pedido: 'Gere um caderno de 10 questões sobre ',
  },
  {
    id: 'resumo',
    icone: 'documento',
    titulo: 'Resumo',
    descricao: 'De um assunto ou do PDF inteiro, com a página de cada parte',
    pedido: 'Faça um resumo em tópicos sobre ',
  },
  {
    id: 'plano',
    icone: 'calendario',
    titulo: 'Plano de estudos',
    descricao: 'Dias e blocos até a prova; você confirma antes de trocar o atual',
    pedido: 'Monte meu plano de estudos com 10 horas por semana',
  },
];

/** Cards acima da caixa de mensagem: cada um escreve o começo do pedido para o estudante completar. */
export function AtalhosCriar({
  temBase,
  desativado,
  aoEscolher,
}: {
  temBase: boolean;
  desativado: boolean;
  aoEscolher: (atalho: Atalho) => void;
}) {
  return (
    <div className="atalhos-criar" role="group" aria-label="Criar caderno, resumo ou plano">
      <span className="atalhos-criar-rotulo">{temBase ? 'Criar com esta base' : 'Criar'}</span>
      <div className="atalhos-criar-lista">
        {ATALHOS.map((atalho) => (
          <button
            key={atalho.id}
            type="button"
            className={`atalho-criar atalho-${atalho.id}`}
            disabled={desativado}
            onClick={() => aoEscolher(atalho)}
          >
            <span className="atalho-criar-icone" aria-hidden="true">
              <Icone nome={atalho.icone} />
            </span>
            <span className="atalho-criar-texto">
              <strong>{atalho.titulo}</strong>
              <small>{atalho.descricao}</small>
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
