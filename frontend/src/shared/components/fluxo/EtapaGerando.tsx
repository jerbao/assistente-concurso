import { useEffect, useState } from 'react';
import { Icone } from '../Icone';
import { Botao } from '../UI';
import './fluxo.css';

const SEGUNDOS_BUSCA = 3;

/**
 * Cada geração é uma chamada só, então o progresso é por etapas e por tempo estimado:
 * a barra anda até 90% no tempo esperado e só fecha quando a resposta chega.
 * `etapas` tem três textos: busca, escrita e conferência.
 */
export function EtapaGerando({
  titulo,
  etapas,
  estimadoSegundos,
  nota,
  aoCancelar,
}: {
  titulo: string;
  etapas: [string, string, string];
  estimadoSegundos: number;
  nota?: string;
  aoCancelar: () => void;
}) {
  const [segundos, setSegundos] = useState(0);

  useEffect(() => {
    const relogio = setInterval(() => setSegundos((s) => s + 1), 1000);
    return () => clearInterval(relogio);
  }, []);

  const fracao = Math.min(0.9, segundos / Math.max(1, estimadoSegundos));
  const etapa = segundos < SEGUNDOS_BUSCA ? 0 : segundos < estimadoSegundos ? 1 : 2;

  return (
    <section className="cartao gerando" aria-labelledby="tituloGerando" aria-busy="true">
      <h2 id="tituloGerando" className="titulo-etapa">
        {titulo}
      </h2>
      <div
        className="barra-progresso"
        role="progressbar"
        aria-label="Progresso da geração"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(fracao * 100)}
      >
        <div style={{ transform: `scaleX(${fracao})` }} />
      </div>
      <ol className="etapas-geracao">
        {etapas.map((texto, i) => (
          <li key={texto} data-estado={i < etapa ? 'feito' : i === etapa ? 'atual' : 'depois'}>
            <span className="marca" aria-hidden="true">
              {i < etapa ? <Icone nome="certo" /> : null}
            </span>
            {texto}
            {i === etapa && <span className="sr-only"> (em andamento)</span>}
          </li>
        ))}
      </ol>
      <p className="sr-only" role="status" aria-live="polite">
        {etapas[etapa]}
      </p>
      <p className="nota">
        Costuma levar uns {estimadoSegundos} segundos.{nota ? ` ${nota}` : ''}
      </p>
      <div className="fila espaco-topo">
        <Botao variante="discreto" icone="fechar" onClick={aoCancelar}>
          Cancelar
        </Botao>
      </div>
    </section>
  );
}

/** Trilha "1 Base · 2 Configurar · 3 Gerando…" no topo dos fluxos. */
export function Passos<T extends string>({ passos, atual }: { passos: { etapa: T; rotulo: string }[]; atual: T }) {
  const indice = passos.findIndex((p) => p.etapa === atual);
  return (
    <ol className="passos-prova" aria-label="Etapas">
      {passos.map((p, i) => (
        <li
          key={p.etapa}
          data-estado={i < indice ? 'feito' : i === indice ? 'atual' : 'depois'}
          aria-current={i === indice ? 'step' : undefined}
        >
          <span aria-hidden="true">{i < indice ? '✓' : i + 1}</span> {p.rotulo}
        </li>
      ))}
    </ol>
  );
}
