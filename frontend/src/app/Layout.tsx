import { useEffect, useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { useEdital } from '../shared/api/hooks';
import { Icone } from '../shared/components/Icone';
import { diasAte } from '../shared/lib/datas';
import logo from '../assets/logo.png';
import nomeEstudia from '../assets/estudia.png';
import { useApp } from './AppContext';

const LINKS_NAV = [
  { to: '/', rotulo: 'Início', end: true },
  { to: '/materiais', rotulo: 'Materiais' },
  { to: '/assistente', rotulo: 'Assistente' },
  { to: '/plano', rotulo: 'Plano' },
  { to: '/resumos', rotulo: 'Resumos' },
  { to: '/questoes', rotulo: 'Questões' },
] as const;

export function Layout({ children }: { children: ReactNode }) {
  const { usuario, nome, trocarNome } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const [menuAberto, setMenuAberto] = useState(false);
  const [editandoUsuario, setEditandoUsuario] = useState(false);
  const [campoUsuario, setCampoUsuario] = useState(nome);
  const location = useLocation();
  const naHome = location.pathname === '/';

  useEffect(() => {
    setCampoUsuario(nome);
  }, [nome]);

  useEffect(() => {
    setMenuAberto(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [location.pathname]);

  useEffect(() => {
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setMenuAberto(false);
        setEditandoUsuario(false);
      }
    };
    document.addEventListener('keydown', aoTeclar);
    return () => document.removeEventListener('keydown', aoTeclar);
  }, []);

  function confirmarUsuario() {
    trocarNome(campoUsuario);
    setEditandoUsuario(false);
  }

  return (
    <div className="shell">
      <a className="pular" href="#conteudo">
        Pular para o conteúdo
      </a>

      <header className="navbar">
        <div className="navbar-inner">
          <Link to="/" className="marca">
            <img className="marca-logo" src={logo} alt="" width={40} height={32} />
            <img className="marca-nome" src={nomeEstudia} alt="EstudIA" width={98} height={22} />
            <span className="marca-beta">Beta</span>
          </Link>

          <nav className="navbar-links" aria-label="Navegação principal">
            {LINKS_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={'end' in item ? item.end : false}
                className={({ isActive }) => `nav-link${isActive ? ' ativo' : ''}`}
              >
                {item.rotulo}
              </NavLink>
            ))}
          </nav>

          <div className="navbar-acoes">
            {editandoUsuario ? (
              <form
                className="usuario-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  confirmarUsuario();
                }}
              >
                <input
                  aria-label="Seu nome"
                  className="usuario-input"
                  type="text"
                  autoFocus
                  maxLength={64}
                  value={campoUsuario}
                  onChange={(e) => setCampoUsuario(e.target.value)}
                  onBlur={confirmarUsuario}
                />
              </form>
            ) : (
              <button
                type="button"
                className="usuario-pill"
                title="Editar seu nome (só aparece aqui; seus dados ficam ligados a este navegador)"
                onClick={() => setEditandoUsuario(true)}
              >
                <span className="usuario-avatar" aria-hidden="true">
                  <Icone nome="pessoa" />
                </span>
                <span>{nome}</span>
              </button>
            )}

            <button
              type="button"
              className="botao icone-so nav-hamburguer"
              aria-label="Abrir menu"
              aria-expanded={menuAberto}
              onClick={() => setMenuAberto((v) => !v)}
            >
              <Icone nome={menuAberto ? 'fechar' : 'menu'} />
            </button>
          </div>
        </div>

        {menuAberto && (
          <nav className="navbar-mobile" aria-label="Menu móvel">
            {LINKS_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={'end' in item ? item.end : false}
                className={({ isActive }) => `nav-mobile-link${isActive ? ' ativo' : ''}`}
              >
                {item.rotulo}
              </NavLink>
            ))}
          </nav>
        )}
      </header>

      {!naHome && (
        <div className="faixa-contexto">
          <div className="faixa-contexto-inner">
            {edital ? (
              <>
                <span className="faixa-item">
                  <strong>{edital.cargo}</strong> · {edital.banca}
                </span>
                {edital.dataProva && (
                  <span className="faixa-prazo">
                    <strong>{diasAte(edital.dataProva)}</strong> dias para a prova
                  </span>
                )}
              </>
            ) : (
              <span className="faixa-item suave">
                Estudando para concurso? <Link to="/materiais">Cadastre o edital em Materiais →</Link>
              </span>
            )}
          </div>
        </div>
      )}

      <main
        key={location.pathname}
        id="conteudo"
        className={`${naHome ? 'conteudo-home' : 'conteudo-app'} page-enter`}
        tabIndex={-1}
      >
        {children}
      </main>

      <footer className="rodape">
        <div className="rodape-inner">
          <div className="rodape-marca">
            <img className="marca-logo pequeno" src={logo} alt="" width={30} height={24} />
            <span>
              <strong>EstudIA</strong> · Projeto Final de IA Agêntica (2026.2)
            </span>
          </div>
          <div className="rodape-links">
            <Link to="/materiais">Materiais</Link>
            <Link to="/assistente">Assistente</Link>
            <Link to="/plano">Plano</Link>
            <Link to="/resumos">Resumos</Link>
            <Link to="/questoes">Questões</Link>
            <a href="/api/docs" target="_blank" rel="noreferrer">
              API Docs
            </a>
            <a href="https://github.com/jerbao/assistente-concurso" target="_blank" rel="noreferrer">
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
