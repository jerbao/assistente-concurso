import { useEffect, useImperativeHandle, useRef, useState, forwardRef, type FormEvent } from 'react';
import Markdown from 'react-markdown';
import {
  cabecalhoUsuario,
  clienteApi,
  extrairErro,
  TIMEOUT_CHAT_MS,
} from '../../shared/api/cliente';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import type { ItemMaterial } from '../../shared/api/tipos';
import { useApp } from '../../app/AppContext';
import { Icone } from '../../shared/components/Icone';
import { Alerta, Botao } from '../../shared/components/UI';
import {
  gravarFio,
  lerFio,
  novoFio,
  resumoBase,
  type BaseConversa,
  type FioConversa,
  type ModoId,
} from '../../shared/lib/conversas';
import { DialogoBase } from './DialogoBase';

const SEM_MATERIAIS: ItemMaterial[] = [];

export interface PainelChatHandle {
  pedir: (texto: string) => void;
  reiniciar: () => void;
  temMensagens: boolean;
}

export const PainelChat = forwardRef<
  PainelChatHandle,
  { modo: ModoId; placeholder: string; aoMudarMensagens?: (tem: boolean) => void }
>(function PainelChat({ modo, placeholder, aoMudarMensagens }, ref) {
  const { usuario, avisar } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const consultaMateriais = useMateriais(usuario);
  const materiais = consultaMateriais.data ?? SEM_MATERIAIS;

  const [fio, setFio] = useState<FioConversa>(() => lerFio(usuario, modo));
  const [textoEntrada, setTextoEntrada] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [dialogoAberto, setDialogoAberto] = useState(false);
  const [pedidoPendente, setPedidoPendente] = useState<string | null>(null);
  const listaRef = useRef<HTMLDivElement>(null);
  const removidos = fio.base && consultaMateriais.data
    ? fio.base.materiais.filter((nome) => !materiais.some((item) => item.arquivo === nome))
    : [];
  const avisoBase = removidos.length
    ? `PDFs removidos da base desta conversa: ${removidos.join(', ')}. Revise a base para continuar.`
    : '';

  useEffect(() => {
    const carregado = lerFio(usuario, modo);
    setFio(carregado);
    aoMudarMensagens?.(carregado.mensagens.length > 0);
  }, [usuario, modo, aoMudarMensagens]);

  useEffect(() => {
    if (listaRef.current) {
      listaRef.current.scrollTop = listaRef.current.scrollHeight;
    }
  }, [fio.mensagens, enviando]);

  function atualizarFio(proximo: FioConversa) {
    setFio(proximo);
    if (!gravarFio(usuario, modo, proximo)) {
      avisar('Não consegui guardar a conversa neste navegador.', 'alerta');
    }
    aoMudarMensagens?.(proximo.mensagens.length > 0);
  }

  async function enviarComBase(texto: string, base: BaseConversa, fioAtual: FioConversa) {
    const fioComUsuario: FioConversa = {
      ...fioAtual,
      base,
      mensagens: [...fioAtual.mensagens, { papel: 'usuario', texto }],
    };
    atualizarFio(fioComUsuario);
    setEnviando(true);
    try {
      const { data, error, response } = await clienteApi.POST('/chat', {
        params: { header: cabecalhoUsuario() },
        body: {
          conversaId: fioComUsuario.id,
          mensagem: texto,
          materiais: base.materiais,
          usarEdital: base.usarEdital,
        },
        signal: AbortSignal.timeout(TIMEOUT_CHAT_MS),
      });
      if (error || !data) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      atualizarFio({
        ...fioComUsuario,
        aprovacao: data.aprovacaoPendente ?? null,
        mensagens: [
          ...fioComUsuario.mensagens,
          {
            papel: 'assistente',
            texto: data.texto,
            ferramentas: data.ferramentas,
            agentes: data.agentes,
            bloqueio: data.bloqueio,
          },
        ],
      });
    } catch (erro) {
      const demorou = erro instanceof Error && erro.name === 'TimeoutError';
      avisar(
        demorou
          ? 'A API demorou demais para responder. Tente de novo.'
          : 'Não consegui falar com a API. Ela está rodando?',
        'alerta',
      );
    } finally {
      setEnviando(false);
    }
  }

  function iniciarPedido(texto: string) {
    const limpo = texto.trim();
    if (!limpo || enviando) return;
    if (!fio.base || avisoBase) {
      setPedidoPendente(limpo);
      setDialogoAberto(true);
      return;
    }
    void enviarComBase(limpo, fio.base, fio);
  }

  async function responderAprovacao(aprovado: boolean) {
    if (!fio.base || enviando) return;
    setEnviando(true);
    try {
      const { data, error, response } = await clienteApi.POST('/aprovar', {
        params: { header: cabecalhoUsuario() },
        body: {
          conversaId: fio.id,
          aprovado,
          materiais: fio.base.materiais,
          usarEdital: fio.base.usarEdital,
        },
        signal: AbortSignal.timeout(TIMEOUT_CHAT_MS),
      });
      if (error || !data) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      atualizarFio({
        ...fio,
        aprovacao: data.aprovacaoPendente ?? null,
        mensagens: [
          ...fio.mensagens,
          {
            papel: 'assistente',
            texto: data.texto,
            ferramentas: data.ferramentas,
            agentes: data.agentes,
            bloqueio: data.bloqueio,
          },
        ],
      });
    } catch {
      avisar('Não consegui falar com a API. Ela está rodando?', 'alerta');
    } finally {
      setEnviando(false);
    }
  }

  useImperativeHandle(
    ref,
    () => ({
      pedir: iniciarPedido,
      reiniciar: () => atualizarFio(novoFio()),
      temMensagens: fio.mensagens.length > 0,
    }),
    [fio, enviando, avisoBase],
  );

  function aoEnviarFormulario(evento: FormEvent) {
    evento.preventDefault();
    const texto = textoEntrada.trim();
    if (!texto) return;
    setTextoEntrada('');
    iniciarPedido(texto);
  }

  async function copiar(texto: string) {
    try {
      await navigator.clipboard.writeText(texto);
      avisar('Copiado.', 'certo');
    } catch {
      avisar('Não consegui copiar.', 'alerta');
    }
  }

  return (
    <section className="conversa" aria-label="Conversa">
      <div className="barra-base">
        <span>
          <Icone nome="pasta" />{' '}
          {fio.base ? `Base: ${resumoBase(fio.base)}` : 'Base: ainda não escolhida'}
        </span>
        <Botao
          variante="discreto"
          icone="editar"
          onClick={() => {
            setPedidoPendente(null);
            setDialogoAberto(true);
          }}
        >
          {fio.base ? 'Trocar base' : 'Escolher base'}
        </Botao>
      </div>

      {avisoBase && !dialogoAberto && <Alerta tipo="aviso">{avisoBase}</Alerta>}

      <div ref={listaRef} className="mensagens" aria-live="polite">
        {fio.mensagens.map((msg, indice) => (
          <article key={indice} className={`mensagem ${msg.papel}`}>
            <div className="cabecalho-msg">
              <Icone nome={msg.papel === 'usuario' ? 'pessoa' : 'brilho'} />
              <span>{msg.papel === 'usuario' ? 'Você' : 'Assistente'}</span>
            </div>
            <div className="corpo-msg">
              {msg.papel === 'assistente' ? <Markdown>{msg.texto}</Markdown> : <p>{msg.texto}</p>}
            </div>
            {msg.papel === 'assistente' &&
              ((msg.ferramentas?.length ?? 0) > 0 ||
                (msg.agentes?.length ?? 0) > 0 ||
                Boolean(msg.bloqueio)) && (
                <div className="etiquetas">
                  {(msg.ferramentas ?? []).map((nome) => (
                    <span key={`f-${nome}`} className="etiqueta">
                      Ferramenta · {nome}
                    </span>
                  ))}
                  {(msg.agentes ?? []).map((nome) => (
                    <span key={`a-${nome}`} className="etiqueta">
                      Agente · {nome}
                    </span>
                  ))}
                  {msg.bloqueio && (
                    <span className="etiqueta bloqueio">Bloqueado · {msg.bloqueio}</span>
                  )}
                </div>
              )}
            {msg.papel === 'assistente' && (
              <div className="acoes-msg">
                <Botao variante="discreto" icone="copiar" onClick={() => copiar(msg.texto)}>
                  Copiar
                </Botao>
              </div>
            )}
          </article>
        ))}

        {enviando && (
          <div className="mensagem assistente pensando">
            <Icone nome="brilho" /> Pensando...
          </div>
        )}
      </div>

      {fio.aprovacao && (
        <div className="aprovacao-caixa">
          <Alerta tipo="aviso">
            Ação pendente de aprovação: <strong>{fio.aprovacao.ferramenta}</strong>. Deseja autorizar?
          </Alerta>
          <div className="fila espaco-topo">
            <Botao
              variante="primario"
              icone="certo"
              ocupado={enviando}
              disabled={Boolean(avisoBase)}
              onClick={() => responderAprovacao(true)}
            >
              Aprovar
            </Botao>
            <Botao icone="fechar" ocupado={enviando} onClick={() => responderAprovacao(false)}>
              Recusar
            </Botao>
          </div>
        </div>
      )}

      <form className="entrada-chat" onSubmit={aoEnviarFormulario}>
        <textarea
          className="campo"
          rows={2}
          placeholder={placeholder}
          value={textoEntrada}
          disabled={enviando || Boolean(fio.aprovacao)}
          onChange={(e) => setTextoEntrada(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              aoEnviarFormulario(e);
            }
          }}
        />
        <Botao
          type="submit"
          variante="primario"
          icone="subir"
          ocupado={enviando}
          disabled={Boolean(fio.aprovacao)}
        >
          Enviar
        </Botao>
      </form>

      <DialogoBase
        aberto={dialogoAberto}
        atual={fio.base}
        edital={edital}
        materiais={materiais}
        aviso={avisoBase}
        acao={pedidoPendente ? 'Começar conversa' : 'Usar esta base'}
        aoCancelar={() => {
          setDialogoAberto(false);
          setPedidoPendente(null);
        }}
        aoConfirmar={(base) => {
          setDialogoAberto(false);
          if (pedidoPendente) {
            const p = pedidoPendente;
            setPedidoPendente(null);
            void enviarComBase(p, base, fio);
          } else {
            atualizarFio({ ...fio, base });
          }
        }}
      />
    </section>
  );
});
