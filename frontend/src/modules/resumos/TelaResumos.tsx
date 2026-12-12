import { Route, Routes } from 'react-router-dom';
import { CabecalhoTela } from '../../shared/components/UI';
import { ListaResumos } from './ListaResumos';
import { NovoResumo } from './NovoResumo';
import { VistaResumo } from './VistaResumo';
import './resumos.css';

/** Resumos guardados; cada um nasce de um fluxo base -> configurar -> gerando. */
export function TelaResumos() {
  return (
    <div className="tela-resumos">
      <CabecalhoTela
        sobre="Estudar"
        titulo="Resumos"
        texto="Resumo de um assunto a partir dos seus PDFs, com a página de onde saiu cada parte."
      />
      <Routes>
        <Route index element={<ListaResumos />} />
        <Route path="novo" element={<NovoResumo />} />
        <Route path=":id" element={<VistaResumo />} />
      </Routes>
    </div>
  );
}
