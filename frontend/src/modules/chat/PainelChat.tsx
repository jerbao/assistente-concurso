import { useEffect, useImperativeHandle, useRef, useState, forwardRef, type FormEvent } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import {
  cabecalhoUsuario,
  clienteApi,
  extrairErro,
  TIMEOUT_CHAT_MS,
} from '../../shared/api/cliente';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import { useApp } from '../../app/AppContext';
import { Botao } from '../../shared/components/UI';
import {
  encerrarAprovacao,
  gravarFio,
  lerFio,
  novoFio,
  type BaseConversa,
  type FioConversa,
  type ModoId,
} from '../../shared/lib/conversas';
import { DialogoBase } from './DialogoBase';
import { FormularioCaderno, type ConfiguracaoCadernoChat } from './FormularioCaderno';
import { ResumoAprovacao } from './ResumoAprovacao';
import { AtalhosCriar, type Atalho } from './AtalhosCriar';
import { BarraBase } from './BarraBase';
import { receberCriados } from './criados';
import { avisoFalhaAmbigua, falhaAmbigua, useTravaUnica } from './aprovacao';
import { BoasVindas, Digitando, MensagemChat, RespostasRapidas } from './MensagemChat';
import './chat.css';

export interface PainelChatHandle {
  pedir: (texto: string) => void;
  reiniciar: () => void;
  temMensagens: boolean;
}

export const PainelChat = forwardRef<
  PainelChatHandle,
  {
    modo: ModoId;
    placeholder: string;
    /** Primeira fala do assistente, mostrada com a conversa vazia. */
    boasVindas: string;
    /** Pílulas de resposta rápida abaixo da última fala do assistente. */
    respostasRapidas?: string[];
    aoMudarMensagens?: (tem: boolean) => void;
    /** Texto já escrito na caixa (ex.: pergunta sugerida pelo plano); o estudante revisa e envia. */
    textoInicial?: string;
  }
>(function PainelChat({ modo, placeholder, boasVindas, respostasRapidas = [], aoMudarMensagens, textoInicial = '' }, ref) {
  const { usuario, avisar } = useApp();
  const { data: edital = null } = useEdital(usuario);
  const { data: materiais = [] } = useMateriais(usuario);
  const queryClient = useQueryClient();

  const [fio, setFio] = useState<FioConversa>(() => lerFio(usuario, modo));
  const [textoEntrada, setTextoEntrada] = useState(textoInicial);
  const [enviando, setEnviando] = useState(false);
  const travarAprovacao = useTravaUnica();
  const [dialogoAberto, setDialogoAberto] = useState(false);
  const [pedidoPendente, setPedidoPendente] = useState<string | null>(null);
  const listaRef = useRef<HTMLDivElement>(null);
  const entradaRef = useRef<HTMLTextAreaElement>(null);
  const focarEntradaRef = useRef(false);
  const formularioRef = useRef<HTMLDivElement>(null);
  const pedeCaderno = fio.aprovacao?.ferramenta === 'criarCaderno';

  useEffect(() => {
    const carregado = lerFio(usuario, modo);
    setFio(carregado);
    aoMudarMensagens?.(carregado.mensagens.length > 0);
  }, [usuario, modo, aoMudarMensagens]);

  useEffect(() => {
    // Com o formulário do caderno aberto, quem rola é o efeito abaixo (até o topo do formulário).
    if (listaRef.current && !pedeCaderno) {
      listaRef.current.scrollTop = listaRef.current.scrollHeight;
    }
  }, [fio.mensagens, enviando, pedeCaderno]);

  // O formulário do caderno é alto: mostra o começo dele, não o fim da conversa.
  useEffect(() => {
    const lista = listaRef.current;
    const formulario = formularioRef.current;
    if (!pedeCaderno || !lista || !formulario) return;
    // Rola só a lista (não a página), deixando o título do formulário no topo.
    lista.scrollTop += formulario.getBoundingClientRect().top - lista.getBoundingClientRect().top - 12;
  }, [pedeCaderno]);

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
          usarLeis: base.usarLeis ?? false,
        },
        signal: AbortSignal.timeout(TIMEOUT_CHAT_MS),
      });
      if (error || !data) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      const criados = receberCriados(usuario, data.cartoes, queryClient);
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
            cartoes: criados,
            fontes: data.fontes,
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

  function iniciarPedido(pedido: string) {
    const texto = pedido.trim();
    if (enviando || !texto) return;
    if (!fio.base) {
      setPedidoPendente(texto);
      setDialogoAberto(true);
      return;
    }
    void enviarComBase(texto, fio.base, fio);
  }

  function responderAprovacao(aprovado: boolean, argumentos?: ConfiguracaoCadernoChat) {
    return travarAprovacao(() => enviarAprovacao(aprovado, argumentos));
  }

  /** A ação pode ter rodado no servidor: tira o formulário para não criar de novo e manda conferir. */
  function encerrarAprovacaoIncerta() {
    atualizarFio(encerrarAprovacao(fio));
    void queryClient.invalidateQueries({ queryKey: ['cadernos'] });
    avisar(avisoFalhaAmbigua(fio.aprovacao?.ferramenta), 'alerta');
  }

  async function enviarAprovacao(aprovado: boolean, argumentos?: ConfiguracaoCadernoChat) {
    if (!fio.base) return;
    setEnviando(true);
    try {
      const { data, error, response } = await clienteApi.POST('/aprovar', {
        params: { header: cabecalhoUsuario() },
        body: {
          conversaId: fio.id,
          aprovado,
          ...(argumentos ? { argumentos: { ...argumentos } } : {}),
          materiais: fio.base.materiais,
          usarEdital: fio.base.usarEdital,
          usarLeis: fio.base.usarLeis ?? false,
        },
        signal: AbortSignal.timeout(TIMEOUT_CHAT_MS),
      });
      if (error || !data) {
        if (aprovado && falhaAmbigua({ status: response.status })) encerrarAprovacaoIncerta();
        else avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      const criados = receberCriados(usuario, data.cartoes, queryClient);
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
            cartoes: criados,
            fontes: data.fontes,
          },
        ],
      });
    } catch (erro) {
      if (aprovado && falhaAmbigua({ erro })) encerrarAprovacaoIncerta();
      else avisar('Não consegui falar com a API. Ela está rodando?', 'alerta');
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
    [fio, enviando],
  );

  function aoEnviarFormulario(evento: FormEvent) {
    evento.preventDefault();
    const texto = textoEntrada.trim();
    if (!texto) return;
    setTextoEntrada('');
    iniciarPedido(texto);
  }

  /** O card escreve o começo do pedido; o cursor fica no fim para o estudante completar o assunto. */
  function escreverAtalho(atalho: Atalho) {
    focarEntradaRef.current = true;
    setTextoEntrada(atalho.pedido);
  }

  useEffect(() => {
    const caixa = entradaRef.current;
    if (!focarEntradaRef.current || !caixa) return;
    focarEntradaRef.current = false;
    caixa.focus();
    caixa.setSelectionRange(caixa.value.length, caixa.value.length);
  }, [textoEntrada]);

  async function copiar(texto: string) {
    try {
      await navigator.clipboard.writeText(texto);
      avisar('Copiado.', 'certo');
    } catch {
      avisar('Não consegui copiar.', 'alerta');
    }
  }

  const ultima = fio.mensagens[fio.mensagens.length - 1];
  const ultimaEhDoAssistente = ultima?.papel === 'assistente';

  return (
    <section className="conversa" aria-label="Conversa">
      <BarraBase
        base={fio.base}
        materiais={materiais}
        aoTrocar={() => {
          setPedidoPendente(null);
          setDialogoAberto(true);
        }}
      />

      <div ref={listaRef} className="mensagens" role="log" aria-label="Mensagens">
        {fio.mensagens.length === 0 && <BoasVindas texto={boasVindas} />}
        {fio.mensagens.map((msg, indice) => (
          <MensagemChat key={indice} msg={msg} aoCopiar={(texto) => void copiar(texto)} />
        ))}
        {pedeCaderno && fio.aprovacao && (
          <div ref={formularioRef} className="formulario-caderno-chat">
            <FormularioCaderno
              argumentos={fio.aprovacao.argumentos ?? {}}
              disciplinas={fio.base?.usarEdital ? (edital?.disciplinas ?? []) : []}
              ocupado={enviando}
              aoGerar={(configuracao) => void responderAprovacao(true, configuracao)}
              aoCancelar={() => void responderAprovacao(false)}
            />
          </div>
        )}
        {enviando ? (
          <Digitando />
        ) : (
          !fio.aprovacao &&
          ultimaEhDoAssistente && (
            <RespostasRapidas opcoes={respostasRapidas} desativado={enviando} aoEscolher={iniciarPedido} />
          )
        )}
      </div>

      {fio.aprovacao && !pedeCaderno && (
        <div className="aprovacao-caixa">
          <ResumoAprovacao aprovacao={fio.aprovacao} />
          <div className="fila espaco-topo">
            <Botao variante="primario" icone="certo" ocupado={enviando} onClick={() => responderAprovacao(true)}>
              Aprovar
            </Botao>
            <Botao icone="fechar" ocupado={enviando} onClick={() => responderAprovacao(false)}>
              Recusar
            </Botao>
          </div>
        </div>
      )}

      {!fio.aprovacao && !textoEntrada.trim() && (
        <AtalhosCriar temBase={Boolean(fio.base)} desativado={enviando} aoEscolher={escreverAtalho} />
      )}

      <form className="entrada-chat" onSubmit={aoEnviarFormulario}>
        <label className="sr-only" htmlFor={`entrada-${modo}`}>
          Mensagem
        </label>
        <textarea
          ref={entradaRef}
          id={`entrada-${modo}`}
          rows={1}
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
        <button
          type="submit"
          className="enviar-chat"
          aria-label="Enviar mensagem"
          disabled={enviando || Boolean(fio.aprovacao) || !textoEntrada.trim()}
        >
          {/* Avião de papel: o ícone "enviar" do app é o de upload. */}
          <svg viewBox="0 0 24 24" className="ic" aria-hidden="true">
            <path d="M22 2 11 13M22 2l-7 20-4-9-9-4z" />
          </svg>
        </button>
      </form>
      <p className="dica-entrada">Enter envia · Shift+Enter quebra a linha</p>

      <DialogoBase
        aberto={dialogoAberto}
        atual={fio.base}
        edital={edital}
        materiais={materiais}
        acao={pedidoPendente ? 'Começar conversa' : 'Usar esta base'}
        aoCancelar={() => {
          setDialogoAberto(false);
          setPedidoPendente(null);
        }}
        aoConfirmar={(base) => {
          setDialogoAberto(false);
          if (pedidoPendente) {
            const texto = pedidoPendente;
            setPedidoPendente(null);
            void enviarComBase(texto, base, fio);
          } else {
            atualizarFio({ ...fio, base });
          }
        }}
      />
    </section>
  );
});
