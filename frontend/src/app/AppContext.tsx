import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';
import { Icone, type NomeIcone } from '../shared/components/Icone';
import { lerNome, lerUsuario, salvarNome } from '../shared/lib/usuario';

interface Aviso {
  id: number;
  texto: string;
  icone: NomeIcone;
}

interface AppContextValue {
  usuario: string;
  nome: string;
  trocarNome: (novo: string) => void;
  avisar: (texto: string, icone?: NomeIcone) => void;
  emBreve: (nome: string) => void;
}

const AppContext = createContext<AppContextValue | null>(null);
let contadorAviso = 1;

export function AppProvider({ children }: { children: ReactNode }) {
  const [usuario] = useState<string>(() => lerUsuario());
  const [nome, setNome] = useState<string>(() => lerNome());
  const [avisos, setAvisos] = useState<Aviso[]>([]);

  const trocarNome = useCallback((novo: string) => {
    setNome(salvarNome(novo));
  }, []);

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
    <AppContext.Provider value={{ usuario, nome, trocarNome, avisar, emBreve }}>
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
