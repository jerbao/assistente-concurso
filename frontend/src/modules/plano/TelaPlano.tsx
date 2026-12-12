import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useApp } from '../../app/AppContext';
import { Alerta, Botao, CabecalhoTela } from '../../shared/components/UI';
import { chavePerfil, chavePlano, usePlano } from './api';
import { NovoPlano } from './NovoPlano';
import { VistaPlano } from './VistaPlano';
import './plano.css';

/** Mostra o plano salvo no servidor; sem plano (ou ao refazer), abre base -> configurar -> gerando. */
export function TelaPlano() {
  const { usuario } = useApp();
  const cliente = useQueryClient();
  const { data: plano, isPending, error, refetch } = usePlano(usuario);
  const [refazendo, setRefazendo] = useState(false);

  return (
    <div className="tela-plano">
      <CabecalhoTela
        sobre="Estudar"
        titulo="Plano de estudos"
        texto="O que fazer em cada dia, em que ordem e por quê: teoria, questões, revisões e simulados."
      />
      {isPending ? (
        <section className="cartao" aria-busy="true">
          <p className="nota sem-topo">Carregando seu plano…</p>
        </section>
      ) : error ? (
        <Alerta tipo="erro">
          Não consegui abrir seu plano: {error.message}{' '}
          <Botao variante="discreto" onClick={() => void refetch()}>
            Tentar de novo
          </Botao>
        </Alerta>
      ) : plano && !refazendo ? (
        <VistaPlano plano={plano} aoRefazer={() => setRefazendo(true)} />
      ) : (
        <NovoPlano
          aoCancelar={plano ? () => setRefazendo(false) : undefined}
          aoGerado={(novo) => {
            cliente.setQueryData(chavePlano(usuario), novo);
            void cliente.invalidateQueries({ queryKey: chavePerfil(usuario) });
            setRefazendo(false);
            window.scrollTo({ top: 0 });
          }}
        />
      )}
    </div>
  );
}
