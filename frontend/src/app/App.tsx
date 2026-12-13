import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { TelaAssistente } from '../modules/assistente/TelaAssistente';
import { TelaInicio } from '../modules/inicio/TelaInicio';
import { TelaMateriais } from '../modules/materiais/TelaMateriais';
import { TelaPlano } from '../modules/plano/TelaPlano';
import { TelaQuestoes } from '../modules/questoes/TelaQuestoes';
import { TelaResumos } from '../modules/resumos/TelaResumos';
import { AppProvider } from './AppContext';
import { Layout } from './Layout';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false,
    },
  },
});

/** Dúvidas virou o Assistente; links antigos (ex.: ?pergunta= do plano) continuam funcionando. */
function RedirecionarDuvidas() {
  const { search } = useLocation();
  return <Navigate to={`/assistente${search}`} replace />;
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppProvider>
          <Layout>
            <Routes>
              <Route path="/" element={<TelaInicio />} />
              <Route path="/materiais" element={<TelaMateriais />} />
              <Route path="/assistente" element={<TelaAssistente />} />
              <Route path="/duvidas" element={<RedirecionarDuvidas />} />
              <Route path="/plano" element={<TelaPlano />} />
              <Route path="/resumos/*" element={<TelaResumos />} />
              <Route path="/questoes/*" element={<TelaQuestoes />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Layout>
        </AppProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
