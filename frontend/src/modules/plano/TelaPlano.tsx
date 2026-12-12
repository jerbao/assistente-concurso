import { useState } from 'react';
import { useApp } from '../../app/AppContext';
import { CabecalhoTela } from '../../shared/components/UI';
import { NovoPlano } from './NovoPlano';
import { alternarFeito, gravarPlano, lerPlano, type PlanoGuardado } from './plano';
import { VistaPlano } from './VistaPlano';
import './plano.css';

/** Mostra o plano guardado; sem plano (ou ao refazer), abre o fluxo base -> configurar -> gerando. */
export function TelaPlano() {
  const { usuario, avisar } = useApp();
  const [guardado, setGuardado] = useState<PlanoGuardado | null>(() => lerPlano(usuario));
  const [refazendo, setRefazendo] = useState(false);

  function guardar(novo: PlanoGuardado) {
    setGuardado(novo);
    if (!gravarPlano(usuario, novo)) avisar('Não consegui guardar o plano neste navegador.', 'alerta');
  }

  return (
    <div className="tela-plano">
      <CabecalhoTela
        sobre="Estudar"
        titulo="Plano de estudos"
        texto="Um cronograma por semana e dia, a partir do edital ou dos seus PDFs."
      />
      {guardado && !refazendo ? (
        <VistaPlano
          guardado={guardado}
          aoAlternar={(chave) => guardar(alternarFeito(guardado, chave))}
          aoRefazer={() => setRefazendo(true)}
        />
      ) : (
        <NovoPlano
          aoCancelar={guardado ? () => setRefazendo(false) : undefined}
          aoGerado={(plano) => {
            guardar({ plano, feitos: [] });
            setRefazendo(false);
            window.scrollTo({ top: 0 });
          }}
        />
      )}
    </div>
  );
}
