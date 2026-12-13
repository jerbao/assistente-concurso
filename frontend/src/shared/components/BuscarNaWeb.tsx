import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useId, useRef, useState } from 'react';
import { useApp } from '../../app/AppContext';
import { adicionarMaterialDaWeb, adicionarTopicosDaWeb } from '../api/materialWeb';
import type { ItemMaterial } from '../api/tipos';
import { Alerta, Botao } from './UI';

interface BuscarNaWebProps {
  /** Assunto já decidido (ex.: o da questão que falhou); sem ele, o aluno digita. */
  assuntoFixo?: string;
  aoAdicionar?: (materiais: ItemMaterial[]) => void;
}

const TEXTO_OCUPADO = 'Buscando e lendo páginas… (pode levar até 1 min)';

/** Busca o assunto na web e guarda as páginas lidas como material do aluno, com o link de origem. */
export function BuscarNaWeb({ assuntoFixo, aoAdicionar }: BuscarNaWebProps) {
  const { usuario, avisar } = useApp();
  const cliente = useQueryClient();
  const idCampo = useId();
  const [assunto, setAssunto] = useState('');
  const [buscando, setBuscando] = useState(false);
  const [erro, setErro] = useState('');
  const cancelarRef = useRef<AbortController | null>(null);
  const alvo = (assuntoFixo ?? assunto).trim();

  useEffect(() => () => cancelarRef.current?.abort(), []);

  async function buscar() {
    if (!alvo || buscando) return;
    setErro('');
    setBuscando(true);
    const controle = new AbortController();
    cancelarRef.current = controle;
    // Vários tópicos (um por linha) viram uma busca por tópico.
    const buscar = alvo.includes('\n') ? adicionarTopicosDaWeb : adicionarMaterialDaWeb;
    const resultado = await buscar(alvo, controle.signal);
    if (controle.signal.aborted) return;
    cancelarRef.current = null;
    setBuscando(false);
    if (!resultado.ok) {
      setErro(resultado.erro);
      return;
    }
    void cliente.invalidateQueries({ queryKey: ['materiais', usuario] });
    const total = resultado.dados.length;
    avisar(`${total} ${total === 1 ? 'página adicionada' : 'páginas adicionadas'} ao seu material.`, 'certo');
    setAssunto('');
    aoAdicionar?.(resultado.dados);
  }

  return (
    <div className="buscar-web" aria-busy={buscando}>
      {assuntoFixo === undefined && (
        <div className="grupo-campo">
          <label className="rotulo-campo" htmlFor={idCampo}>
            Assunto
          </label>
          <input
            id={idCampo}
            className="campo"
            maxLength={300}
            placeholder="Ex.: atos administrativos, crase, juros compostos"
            value={assunto}
            disabled={buscando}
            onChange={(e) => setAssunto(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                void buscar();
              }
            }}
          />
        </div>
      )}
      <Botao
        icone="globo"
        variante={assuntoFixo === undefined ? 'cheio' : 'primario'}
        ocupado={buscando}
        textoOcupado={TEXTO_OCUPADO}
        disabled={!alvo}
        onClick={() => void buscar()}
      >
        {assuntoFixo === undefined
          ? 'Buscar conteúdo na web'
          : `Buscar "${assuntoFixo.split('\n')[0]}"${assuntoFixo.includes('\n') ? ' e os outros tópicos' : ''} na web e tentar de novo`}
      </Botao>
      <p className="nota">
        Leio até 3 páginas sobre o assunto e guardo em Fontes da web, com o link. Confira na fonte; você pode remover a
        página em Materiais.
      </p>
      <p className="sr-only" role="status" aria-live="polite">
        {buscando ? TEXTO_OCUPADO : ''}
      </p>
      {erro && <Alerta tipo="erro">{erro}</Alerta>}
    </div>
  );
}
