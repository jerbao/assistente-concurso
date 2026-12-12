import { EtapaGerando } from '../../shared/components/fluxo/EtapaGerando';

/** Progresso da geração de questões: o tempo cresce com a quantidade. */
export function GerandoQuestoes({
  quantidade,
  banca,
  aoCancelar,
}: {
  quantidade: number;
  banca: string | null;
  aoCancelar: () => void;
}) {
  return (
    <EtapaGerando
      titulo="Montando sua prova…"
      etapas={[
        'Buscando no seu material',
        `Escrevendo ${quantidade} ${quantidade === 1 ? 'questão' : 'questões'}${banca ? ` no estilo ${banca}` : ''}`,
        'Conferindo gabarito e fontes',
      ]}
      estimadoSegundos={8 + 4 * quantidade}
      nota="Dica e resolução já vêm prontas, sem nova espera."
      aoCancelar={aoCancelar}
    />
  );
}
