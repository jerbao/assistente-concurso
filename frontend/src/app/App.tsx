import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { TelaDuvidas } from '../modules/duvidas/TelaDuvidas';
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

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppProvider>
          <Layout>
            <Routes>
              <Route path="/" element={<TelaInicio />} />
              <Route path="/materiais" element={<TelaMateriais />} />
              <Route path="/duvidas" element={<TelaDuvidas />} />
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
