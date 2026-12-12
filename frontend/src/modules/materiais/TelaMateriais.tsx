import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { enviarPdf } from '../../shared/api/cliente';
import { useEdital, useMateriais } from '../../shared/api/hooks';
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
                    <span>
                      <Icone nome="documento" />
                      {item.arquivo}
                    </span>
                    <span>{item.trechos} trechos</span>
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
