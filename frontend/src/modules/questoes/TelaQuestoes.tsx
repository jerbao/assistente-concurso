import { Link, Route, Routes, useParams } from 'react-router-dom';
import { useApp } from '../../app/AppContext';
import { Icone } from '../../shared/components/Icone';
import { CabecalhoTela } from '../../shared/components/UI';
import { useCadernos } from './api';
import { ListaCadernos } from './ListaCadernos';
import { NovoCaderno } from './NovoCaderno';
import { TelaCaderno } from './TelaCaderno';
import './questoes.css';

function Inicio() {
  const { usuario } = useApp();
  const { data = [], isPending, error } = useCadernos(usuario);
  return (
    <>
      <CabecalhoTela
        sobre="Estudar"
        titulo="Questões"
        texto="Seus cadernos de questões: cada um guarda um assunto, as questões que você já fez e o seu desempenho."
        acoes={
          data.length > 0 ? (
            <Link to="/questoes/novo" className="botao primario">
              <Icone nome="mais" />
              <span>Novo caderno</span>
            </Link>
          ) : undefined
        }
      />
      <ListaCadernos cadernos={data} carregando={isPending} erro={error ? error.message : null} />
    </>
  );
}

function Novo() {
  return (
    <>
      <CabecalhoTela
        sobre="Questões"
        titulo="Novo caderno"
        texto="Escolha a base, o assunto e o formato. As questões saem do seu material, com arquivo e página."
        acoes={
          <Link to="/questoes" className="botao discreto">
            Cancelar
          </Link>
        }
      />
      <NovoCaderno />
    </>
  );
}

function Caderno() {
  const { id = '' } = useParams();
  return <TelaCaderno key={id} id={id} />;
}

export function TelaQuestoes() {
  return (
    <div className="tela-questoes">
      <Routes>
        <Route index element={<Inicio />} />
        <Route path="novo" element={<Novo />} />
        <Route path=":id" element={<Caderno />} />
      </Routes>
    </div>
  );
}
