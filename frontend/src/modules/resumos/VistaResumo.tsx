import { Link, useNavigate, useParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { useMateriais } from '../../shared/api/hooks';
import { FonteCitada } from '../../shared/components/FonteCitada';
import { Icone } from '../../shared/components/Icone';
import { TextoRico } from '../../shared/components/TextoRico';
import { Botao } from '../../shared/components/UI';
import { apagarResumo, lerResumos, resumoEmTexto, rotuloEstilo } from './resumos';

export function VistaResumo() {
  const { id = '' } = useParams();
  const { usuario, avisar } = useApp();
  const { data: materiais = [] } = useMateriais(usuario);
  const navegar = useNavigate();
  const resumo = lerResumos(usuario).find((r) => r.id === id);

  if (!resumo) {
    return (
      <section className="cartao">
        <p className="nota sem-topo">Esse resumo não está guardado neste navegador.</p>
        <Link to="/resumos">Ver meus resumos</Link>
      </section>
    );
  }

  async function copiar() {
    try {
      await navigator.clipboard.writeText(resumoEmTexto(resumo!));
      avisar('Resumo copiado.', 'copiar');
    } catch {
      avisar('Não consegui copiar o resumo.', 'alerta');
    }
  }

  function apagar() {
    if (!window.confirm(`Apagar o resumo "${resumo!.titulo}"?`)) return;
    apagarResumo(usuario, resumo!.id);
    navegar('/resumos', { replace: true });
  }

  return (
    <article className="vista-resumo" aria-labelledby="tituloResumo">
      <header className="cartao cabecalho-resumo">
        <Link to="/resumos" className="voltar-resumos">
          ← Meus resumos
        </Link>
        <span className="cartao-resumo-estilo">{rotuloEstilo(resumo.estilo)}</span>
        <h2 id="tituloResumo">{resumo.titulo}</h2>
        <p className="nota sem-topo">
          Sobre “{resumo.assunto}” · {new Date(resumo.criadoEm).toLocaleDateString('pt-BR')}
        </p>
        <div className="fila">
          <Botao icone="copiar" onClick={() => void copiar()}>
            Copiar
          </Botao>
          <Link className="botao" to="/resumos/novo">
            <Icone nome="mais" /> Novo resumo
          </Link>
          <Botao variante="discreto" icone="fechar" onClick={apagar}>
            Apagar
          </Botao>
        </div>
      </header>

      <ol className={`secoes-resumo estilo-${resumo.estilo}`}>
        {resumo.secoes.map((secao, i) => (
          <li key={`${i}-${secao.titulo}`} className="cartao secao-resumo">
            <h3>
              <span className="numero-secao" aria-hidden="true">
                {i + 1}
              </span>
              {secao.titulo}
            </h3>
            <div className="conteudo-secao">
              {/* Texto do modelo vem de PDF: sem imagens remotas (beacon) e links só como texto. */}
              <TextoRico semMidia>{secao.conteudo}</TextoRico>
            </div>
            <p className="fontes-secao">
              <Icone nome="documento" />
              <span className="sr-only">Fontes:</span>
              {secao.fontes.map((f) => (
                <span key={`${f.arquivo}-${f.pagina}`} className="fonte-chip" title={f.arquivo}>
                  <FonteCitada arquivo={f.arquivo} pagina={f.pagina} materiais={materiais} />
                </span>
              ))}
            </p>
          </li>
        ))}
      </ol>
    </article>
  );
}
