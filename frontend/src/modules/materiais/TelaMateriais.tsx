import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { enviarPdf, removerMaterial } from '../../shared/api/cliente';
import { useEdital, useMateriais } from '../../shared/api/hooks';
import { useApp } from '../../app/AppContext';
import { BuscarNaWeb } from '../../shared/components/BuscarNaWeb';
import { Icone } from '../../shared/components/Icone';
import { Botao, CabecalhoTela, SeletorArquivos, TopoCartao } from '../../shared/components/UI';
import { separarMateriais, tituloDaPagina } from '../../shared/lib/fontesWeb';
import { CartaoEdital } from './CartaoEdital';
import { FontesWeb } from './FontesWeb';

export function TelaMateriais() {
  const { usuario, avisar } = useApp();
  const queryClient = useQueryClient();
  const { data: edital = null } = useEdital(usuario);
  const { data: materiais = [], error: erroMateriais } = useMateriais(usuario);

  const [pdfsConteudo, setPdfsConteudo] = useState<File[]>([]);
  const [erroConteudo, setErroConteudo] = useState('');
  const [progressoUpload, setProgressoUpload] = useState('');

  const [removendo, setRemovendo] = useState('');
  const { pdfs, web } = separarMateriais(materiais);

  async function remover(arquivo: string) {
    const pagina = web.find((p) => p.arquivo === arquivo);
    const nome = pagina ? tituloDaPagina(pagina) : arquivo;
    const confirmou = window.confirm(
      `Remover "${nome}" do seu material? As respostas e questões deixam de usar esse conteúdo. Para usá-lo de novo, envie ou busque outra vez.`,
    );
    if (!confirmou) return;
    setRemovendo(arquivo);
    const resultado = await removerMaterial(arquivo);
    setRemovendo('');
    if (resultado.ok) avisar(`${nome} removido.`, 'certo');
    else avisar(`${nome}: ${resultado.erro}`, 'alerta');
    queryClient.invalidateQueries({ queryKey: ['materiais', usuario] });
  }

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
        texto="Suba o que você vai estudar: aulas, apostilas, livros ou o edital do concurso. Os modos de estudo usam só o que estiver aqui."
      />
      <div className="grade-materiais">
        <section className="cartao">
          <TopoCartao
            passo={1}
            titulo="Edital (opcional)"
            texto="Só para concurso: o PDF do edital vira disciplinas, tópicos e data da prova. Você confere antes de salvar."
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
              texto="Aulas, apostilas, livros, leis e resumos em PDF. As respostas citam arquivo e página."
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
                textoOcupado={progressoUpload}
                onClick={enviarConteudo}
              >
                Enviar conteúdo
              </Botao>
            </div>
            {pdfs.length > 0 ? (
              <ul className="lista-arquivos" aria-label="PDFs enviados">
                {pdfs.map((item) => (
                  <li key={item.arquivo}>
                    <span>
                      <Icone nome="documento" />
                      {item.arquivo}
                    </span>
                    <span className="acoes-arquivo">
                      <span>{item.trechos} trechos</span>
                      <button
                        type="button"
                        className="remover-arquivo"
                        aria-label={`Remover ${item.arquivo}`}
                        title="Remover"
                        disabled={removendo === item.arquivo}
                        onClick={() => void remover(item.arquivo)}
                      >
                        <Icone nome="fechar" />
                      </button>
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="nota">{erroMateriais ? erroMateriais.message : 'Nenhum PDF enviado ainda.'}</p>
            )}
            <h3 className="subtitulo-cartao">Sem PDF? Busque na web</h3>
            <p className="nota sem-topo">
              Tem só os tópicos do edital? Digite um assunto e eu guardo o conteúdo de páginas da web como material.
            </p>
            <BuscarNaWeb />
            <FontesWeb paginas={web} removendo={removendo} aoRemover={(arquivo) => void remover(arquivo)} />
          </section>

          <section className="cartao">
            <TopoCartao
              passo={3}
              titulo="Questões de exemplo"
              texto="Provas anteriores (da banca ou do professor) para o banco de questões e para imitar o estilo."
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
