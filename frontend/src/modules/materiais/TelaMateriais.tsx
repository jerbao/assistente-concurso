import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { clienteApi, enviarPdf, extrairErro, TIMEOUT_CONSULTA_MS } from '../../shared/api/cliente';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import type { ItemMaterial } from '../../shared/api/tipos';
import { useApp } from '../../app/AppContext';
import { Icone } from '../../shared/components/Icone';
import { Botao, CabecalhoTela, SeletorArquivos, TopoCartao } from '../../shared/components/UI';
import { CartaoEdital } from './CartaoEdital';

export function TelaMateriais() {
  const { usuario, avisar } = useApp();
  const queryClient = useQueryClient();
  const { data: edital = null } = useEdital(usuario);
  const { data: materiais = [], error: erroMateriais } = useMateriais(usuario);

  const [pdfsConteudo, setPdfsConteudo] = useState<File[]>([]);
  const [erroConteudo, setErroConteudo] = useState('');
  const [progressoUpload, setProgressoUpload] = useState('');
  const [removendo, setRemovendo] = useState<string | null>(null);

  const [pdfsQuestoes, setPdfsQuestoes] = useState<File[]>([]);
  const [erroQuestoes, setErroQuestoes] = useState('');

  async function enviarConteudo() {
    if (!pdfsConteudo.length) {
      setErroConteudo('Escolha ao menos um PDF.');
      return;
    }
    setErroConteudo('');
    for (const [indice, arquivo] of pdfsConteudo.entries()) {
      setProgressoUpload(`Indexando ${indice + 1} de ${pdfsConteudo.length}...`);
      const resultado = await enviarPdf(arquivo, 'material');
      if (resultado.ok) {
        avisar(`${arquivo.name}: ${resultado.dados.trechosIndexados} trechos indexados.`, 'certo');
      } else {
        avisar(`${arquivo.name}: ${resultado.erro}`, 'alerta');
      }
    }
    setProgressoUpload('');
    setPdfsConteudo([]);
    queryClient.invalidateQueries({ queryKey: ['materiais', usuario] });
  }

  async function removerConteudo(arquivo: string) {
    if (!window.confirm(`Remover “${arquivo}”? Os trechos desse PDF serão apagados da sua base de estudo.`)) return;

    setRemovendo(arquivo);
    try {
      const { error, response } = await clienteApi.DELETE('/material', {
        params: { query: { arquivo }, header: { 'X-Usuario': usuario } },
        signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
      });
      if (!response.ok) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      const chave = ['materiais', usuario];
      queryClient.setQueryData<ItemMaterial[]>(chave, (lista) => lista?.filter((item) => item.arquivo !== arquivo));
      await queryClient.invalidateQueries({ queryKey: chave });
      avisar(`“${arquivo}” removido.`, 'certo');
    } catch {
      avisar('Falha ao confirmar a remoção. Confira a lista e tente novamente.', 'alerta');
    } finally {
      setRemovendo(null);
    }
  }

  function enviarQuestoes() {
    if (!pdfsQuestoes.length) {
      setErroQuestoes('Escolha ao menos um PDF.');
      return;
    }
    avisar('Banco de questões: em breve. Os arquivos não foram guardados.', 'relogio');
    setPdfsQuestoes([]);
    setErroQuestoes('');
  }

  return (
    <div>
      <CabecalhoTela
        sobre="Começar"
        titulo="Materiais"
        texto="Suba o que você vai estudar. Os modos de estudo usam só o que estiver aqui."
      />
      <div className="grade-materiais">
        <section className="cartao">
          <TopoCartao
            passo={1}
            titulo="Edital"
            texto="O PDF do edital vira disciplinas, tópicos e data da prova. Você confere antes de salvar."
            feito={Boolean(edital)}
          />
          <CartaoEdital
            edital={edital}
            aoSalvar={() => queryClient.invalidateQueries({ queryKey: ['edital', usuario] })}
          />
        </section>

        <div>
          <section className="cartao">
            <TopoCartao
              passo={2}
              titulo="Conteúdo de estudo"
              texto="Leis, apostilas e resumos em PDF. As respostas citam arquivo e página."
              feito={materiais.length > 0}
            />
            <SeletorArquivos
              id="pdfConteudo"
              rotulo="PDFs de conteúdo"
              arquivos={pdfsConteudo}
              aoMudar={(lista) => {
                setPdfsConteudo(lista);
                setErroConteudo('');
              }}
              erro={erroConteudo}
            />
            <div className="espaco-topo">
              <Botao
                icone="enviar"
                variante="primario cheio"
                ocupado={Boolean(progressoUpload)}
                disabled={removendo !== null}
                textoOcupado={progressoUpload}
                onClick={enviarConteudo}
              >
                Enviar conteúdo
              </Botao>
            </div>
            {materiais.length > 0 ? (
              <ul className="lista-arquivos" aria-label="Material enviado">
                {materiais.map((item) => (
                  <li key={item.arquivo}>
                    <span className="arquivo-nome">
                      <Icone nome="documento" />
                      {item.arquivo}
                    </span>
                    <span className="arquivo-trechos">{item.trechos} trechos</span>
                    <button
                      type="button"
                      className="botao discreto arquivo-remover"
                      aria-label={`Remover ${item.arquivo}`}
                      aria-busy={removendo === item.arquivo || undefined}
                      disabled={removendo !== null || Boolean(progressoUpload)}
                      onClick={() => removerConteudo(item.arquivo)}
                    >
                      <Icone nome="fechar" />
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="nota">
                {erroMateriais ? erroMateriais.message : 'Nenhum material enviado ainda.'}
              </p>
            )}
          </section>

          <section className="cartao">
            <TopoCartao
              passo={3}
              titulo="Questões de exemplo"
              texto="Provas anteriores da banca para o banco de questões e para imitar o estilo."
              simulado
            />
            <SeletorArquivos
              id="pdfQuestoes"
              rotulo="PDFs de provas"
              arquivos={pdfsQuestoes}
              aoMudar={(lista) => {
                setPdfsQuestoes(lista);
                setErroQuestoes('');
              }}
              erro={erroQuestoes}
            />
            <div className="espaco-topo">
              <Botao icone="enviar" variante="cheio" onClick={enviarQuestoes}>
                Enviar questões
              </Botao>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
