import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Icone, type NomeIcone } from '../shared/components/Icone';
import { lerUsuario, salvarUsuario } from '../shared/lib/usuario';

interface Aviso {
  id: number;
  texto: string;
  icone: NomeIcone;
}

interface AppContextValue {
  usuario: string;
  trocarUsuario: (novo: string) => void;
  avisar: (texto: string, icone?: NomeIcone) => void;
  emBreve: (nome: string) => void;
}

const AppContext = createContext<AppContextValue | null>(null);
let contadorAviso = 1;

export function AppProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [usuario, setUsuario] = useState<string>(() => lerUsuario());
  const [avisos, setAvisos] = useState<Aviso[]>([]);

  const trocarUsuario = useCallback(
    (novo: string) => {
      const limpo = salvarUsuario(novo);
      setUsuario(limpo);
      queryClient.invalidateQueries();
    },
    [queryClient],
  );

  const avisar = useCallback((texto: string, icone: NomeIcone = 'info') => {
    const id = contadorAviso++;
    setAvisos((atual) => [...atual, { id, texto, icone }]);
    setTimeout(() => {
      setAvisos((atual) => atual.filter((a) => a.id !== id));
    }, 3500);
  }, []);

  const emBreve = useCallback(
    (nome: string) => {
      avisar(`${nome}: em breve.`, 'relogio');
    },
    [avisar],
  );

  return (
    <AppContext.Provider value={{ usuario, trocarUsuario, avisar, emBreve }}>
      {children}
      <div className="avisos" id="avisos" role="status" aria-live="polite">
        {avisos.map((aviso) => (
          <div key={aviso.id} className="aviso-flutuante">
            <Icone nome={aviso.icone} />
            <span>{aviso.texto}</span>
          </div>
        ))}
      </div>
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp deve ser usado dentro de AppProvider');
  return ctx;
}
