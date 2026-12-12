import { Link } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { Icone } from '../../shared/components/Icone';
import { lerResumos, rotuloEstilo } from './resumos';

export function ListaResumos() {
  const { usuario } = useApp();
  const resumos = lerResumos(usuario);

  if (!resumos.length) {
    return (
      <section className="cartao vazio-resumos">
        <h2 className="titulo-etapa">Nenhum resumo ainda</h2>
        <p className="nota sem-topo">
          Escolha os PDFs, diga o assunto e o estilo. O resumo sai em seções, cada uma com arquivo e página.
        </p>
        <Link className="botao primario" to="novo">
          <Icone nome="brilho" /> Novo resumo
        </Link>
      </section>
    );
  }

  return (
    <>
      <div className="fila espaco-baixo">
        <Link className="botao primario" to="novo">
          <Icone nome="mais" /> Novo resumo
        </Link>
      </div>
      <ul className="lista-resumos">
        {resumos.map((r) => (
          <li key={r.id}>
            <Link to={r.id} className="cartao-resumo">
              <span className="cartao-resumo-estilo">{rotuloEstilo(r.estilo)}</span>
              <strong>{r.titulo}</strong>
              <small>
                {r.secoes.length} {r.secoes.length === 1 ? 'seção' : 'seções'} ·{' '}
                {new Date(r.criadoEm).toLocaleDateString('pt-BR')}
              </small>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
