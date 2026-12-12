import { useEffect, useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { useEdital } from '../shared/api/hooks';
import { Icone } from '../shared/components/Icone';
import { Alerta } from '../shared/components/UI';
const MODOS_NAV = [
  { id: 'duvidas', icone: 'mensagem', nome: 'Dúvidas' },
  { id: 'plano', icone: 'calendario', nome: 'Plano de estudos' },
  { id: 'resumos', icone: 'documento', nome: 'Resumos' },
  { id: 'questoes', icone: 'questoes', nome: 'Questões e simulado' },
] as const;
import { diasAte } from '../shared/lib/datas';
import { useApp } from './AppContext';

export function Layout({ children }: { children: ReactNode }) {
  const { usuario, trocarUsuario } = useApp();
  const { data: edital = null, error: erroEdital } = useEdital(usuario);
  const [menuAberto, setMenuAberto] = useState(false);
  const [campoUsuario, setCampoUsuario] = useState(usuario);
  const location = useLocation();

  useEffect(() => {
    setCampoUsuario(usuario);
  }, [usuario]);

  useEffect(() => {
    setMenuAberto(false);
  }, [location.pathname]);

  useEffect(() => {
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuAberto(false);
    };
    document.addEventListener('keydown', aoTeclar);
    return () => document.removeEventListener('keydown', aoTeclar);
  }, []);

  return (
    <>
      <a className="pular" href="#conteudo">
        Pular para o conteúdo
      </a>

      <header className="barra-topo">
        <button
          className="botao icone-so"
          type="button"
          aria-controls="lateral"
          aria-expanded={menuAberto}
          aria-label="Abrir menu"
          onClick={() => setMenuAberto((v) => !v)}
        >
          <Icone nome="menu" />
        </button>
        <span className="marca">
          <span className="marca-selo" aria-hidden="true">
            ME
          </span>
          Meu Edital
        </span>
      </header>

      <aside className={`lateral${menuAberto ? ' aberta' : ''}`} id="lateral" aria-label="Menu principal">
        <div className="marca">
          <span className="marca-selo" aria-hidden="true">
            ME
          </span>
          Meu Edital
        </div>

        <div className={`status-edital${edital ? '' : ' vazio'}`} aria-live="polite">
          {erroEdital ? (
            <Alerta tipo="erro">{erroEdital.message}</Alerta>
          ) : !edital ? (
            <>
              Nenhum edital ainda. Comece em <Link to="/materiais">Materiais</Link>.
            </>
          ) : (
            <>
              <div className="cargo">{edital.cargo}</div>
              <div className="banca">{edital.banca}</div>
              <div className="prazo">
                {edital.dataProva ? (
                  <>
                    <b>{diasAte(edital.dataProva)}</b>
                    <span>dias para a prova</span>
                  </>
                ) : (
                  <span>sem data da prova</span>
                )}
              </div>
            </>
          )}
        </div>

        <nav aria-label="Telas">
          <ul className="nav">
            <li>
              <NavLink to="/materiais" aria-current={location.pathname === '/materiais' ? 'page' : undefined}>
                <Icone nome="pasta" />
                <span>Materiais</span>
              </NavLink>
            </li>
            <li className="grupo" aria-hidden="true">
              Estudar
            </li>
            {MODOS_NAV.map((modo) => (
              <li key={modo.id}>
                <NavLink
                  to={`/${modo.id}`}
                  aria-current={location.pathname === `/${modo.id}` ? 'page' : undefined}
                >
                  <Icone nome={modo.icone} />
                  <span>{modo.nome}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="lateral-pe">
          <label className="rotulo-campo" htmlFor="usuarioId">
            Usuário de teste
          </label>
          <input
            id="usuarioId"
            className="campo"
            type="text"
            autoComplete="off"
            spellCheck={false}
            maxLength={64}
            value={campoUsuario}
            onChange={(e) => setCampoUsuario(e.target.value)}
            onBlur={() => trocarUsuario(campoUsuario)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') trocarUsuario(campoUsuario);
            }}
          />
          <p className="dica">Cada usuário tem seu edital, material e conversas.</p>
        </div>
      </aside>

      <div className="veu" hidden={!menuAberto} onClick={() => setMenuAberto(false)} />

      <main id="conteudo" className="conteudo" tabIndex={-1}>
        {children}
      </main>
    </>
  );
}
