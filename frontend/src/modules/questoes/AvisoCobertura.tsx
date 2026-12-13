import { useEffect, useRef } from 'react';
import { consultasDaWeb } from '../../shared/api/materialWeb';
import { Icone } from '../../shared/components/Icone';
import { Botao } from '../../shared/components/UI';
import type { Cobertura } from './api';

interface AvisoCoberturaProps {
  cobertura: Cobertura;
  aoBuscarNaWeb: () => void;
  aoGerarSoCobertos: () => void;
  aoVoltar: () => void;
}

/**
 * Antes de gerar: tópicos que o material marcado não cobre. Sem isso o modelo inventava questão de outro
 * assunto citando uma fonte que não fala dele. O aluno escolhe buscar na web ou deixar esses tópicos de fora.
 */
export function AvisoCobertura({ cobertura, aoBuscarNaWeb, aoGerarSoCobertos, aoVoltar }: AvisoCoberturaProps) {
  const tituloRef = useRef<HTMLHeadingElement>(null);
  const { cobertos, semMaterial } = cobertura;
  const buscas = consultasDaWeb(semMaterial.join('\n')).length;

  useEffect(() => tituloRef.current?.focus(), []);

  return (
    <section className="cartao aviso-cobertura" aria-labelledby="tituloAvisoCobertura">
      <h2 id="tituloAvisoCobertura" ref={tituloRef} tabIndex={-1}>
        <Icone nome="alerta" />
        {semMaterial.length === 1
          ? '1 tópico não está no material marcado'
          : `${semMaterial.length} tópicos não estão no material marcado`}
      </h2>
      <p className="nota sem-topo">
        Sem fonte sobre eles, as questões sairiam de outro assunto. Busque na web ou gere só com o que o material cobre.
      </p>
      <ul className="topicos-sem-material">
        {semMaterial.map((topico) => (
          <li key={topico} title={topico}>
            {topico}
          </li>
        ))}
      </ul>
      <div className="fila espaco-topo">
        <Botao variante="primario" icone="globo" onClick={aoBuscarNaWeb}>
          Buscar na web e gerar
        </Botao>
        {cobertos.length > 0 && (
          <Botao onClick={aoGerarSoCobertos}>
            Gerar só com {cobertos.length === 1 ? '1 tópico coberto' : `${cobertos.length} tópicos cobertos`}
          </Botao>
        )}
        <Botao variante="discreto" onClick={aoVoltar}>
          Voltar
        </Botao>
      </div>
      <p className="nota">
        A busca usa {buscas} das 10 buscas na web do dia e leva até 1 minuto a mais. As páginas ficam em Fontes da web.
      </p>
    </section>
  );
}
