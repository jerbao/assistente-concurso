import { useEffect, useState, type FormEvent } from 'react';
import {
  aguardarTarefa,
  cabecalhoUsuario,
  clienteApi,
  enviarPdf,
  extrairErro,
  TIMEOUT_CONSULTA_MS,
} from '../../shared/api/cliente';
import type {
  Disciplina,
  Edital,
  RespostaUploadEdital,
  ResultadoExtracao,
  ResumoEdital,
} from '../../shared/api/tipos';
import { useApp } from '../../app/AppContext';
import { Icone } from '../../shared/components/Icone';
import { Alerta, Botao, SeletorArquivos } from '../../shared/components/UI';
import { formatarData } from '../../shared/lib/datas';
import { EditalSalvo } from './EditalSalvo';

function disciplinasEmTexto(disciplinas: Disciplina[] = []): string {
  return disciplinas
    .map((d) => {
      const questoes = d.questoes != null ? ` (${d.questoes})` : '';
      const topicos = (d.topicos ?? []).join('; ');
      return topicos ? `${d.nome}${questoes}: ${topicos}` : `${d.nome}${questoes}`;
    })
    .join('\n');
}

export function CartaoEdital({
  edital,
  aoSalvar,
}: {
  edital: Edital | null;
  aoSalvar: () => void;
}) {
  const { avisar } = useApp();
  const [arquivosPdf, setArquivosPdf] = useState<File[]>([]);
  const [erroPdf, setErroPdf] = useState('');
  const [resumo, setResumo] = useState<ResumoEdital | null>(null);
  const [cargoSelecionado, setCargoSelecionado] = useState('');
  const [rascunho, setRascunho] = useState<ResultadoExtracao | null>(null);

  const [lendo, setLendo] = useState(false);
  const [naFila, setNaFila] = useState(false);
  const marcarFila = (status: 'fila' | 'rodando') => setNaFila(status === 'fila');
  const [extraindo, setExtraindo] = useState(false);
  const [salvando, setSalvando] = useState(false);

  const baseManual = rascunho?.edital ?? edital;
  const [banca, setBanca] = useState(baseManual?.banca ?? '');
  const [cargo, setCargo] = useState(baseManual?.cargo ?? '');
  const [dataProva, setDataProva] = useState(baseManual?.dataProva ?? '');
  const [disciplinasTexto, setDisciplinasTexto] = useState(
    disciplinasEmTexto(baseManual?.disciplinas),
  );

  useEffect(() => {
    const origem = rascunho?.edital ?? edital;
    setBanca(origem?.banca ?? '');
    setCargo(origem?.cargo ?? '');
    setDataProva(origem?.dataProva ?? '');
    setDisciplinasTexto(disciplinasEmTexto(origem?.disciplinas));
  }, [edital, rascunho]);

  function concluirSalvamento() {
    setResumo(null);
    setRascunho(null);
    setArquivosPdf([]);
    avisar('Edital salvo.', 'certo');
    aoSalvar();
  }

  async function lerEdital() {
    const [arquivo] = arquivosPdf;
    if (!arquivo) {
      setErroPdf('Escolha o PDF do edital primeiro.');
      return;
    }
    setErroPdf('');
    setLendo(true);
    const envio = await enviarPdf(arquivo, 'edital');
    const resultado = envio.ok
      ? await aguardarTarefa<RespostaUploadEdital>(envio.dados.tarefa, undefined, undefined, marcarFila)
      : envio;
    setLendo(false);
    setNaFila(false);
    if (!resultado.ok) {
      avisar(resultado.erro, 'alerta');
      return;
    }
    setResumo(resultado.dados.resumo);
    setCargoSelecionado(resultado.dados.resumo.cargos[0] ?? '');
    setRascunho(null);
  }

  async function extrairDisciplinas() {
    if (!cargoSelecionado) return;
    setExtraindo(true);
    try {
      const { data, error, response } = await clienteApi.POST('/edital/extrair', {
        params: { header: cabecalhoUsuario() },
        body: { cargo: cargoSelecionado },
        signal: AbortSignal.timeout(TIMEOUT_CONSULTA_MS),
      });
      if (error || !data) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      const resultado = await aguardarTarefa<ResultadoExtracao>(data.tarefa, undefined, undefined, marcarFila);
      if (!resultado.ok) {
        avisar(resultado.erro, 'alerta');
        return;
      }
      setRascunho(resultado.dados);
    } catch {
      avisar('Não consegui falar com a API. Ela está rodando?', 'alerta');
    } finally {
      setExtraindo(false);
      setNaFila(false);
    }
  }

  async function confirmarEdital() {
    if (!rascunho) return;
    setSalvando(true);
    try {
      const { error, response } = await clienteApi.POST('/edital/confirmar', {
        params: { header: cabecalhoUsuario() },
        body: rascunho.edital,
      });
      if (error) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      concluirSalvamento();
    } finally {
      setSalvando(false);
    }
  }

  async function salvarManual(evento: FormEvent) {
    evento.preventDefault();
    setSalvando(true);
    try {
      const { error, response } = await clienteApi.POST('/edital/manual', {
        params: { header: cabecalhoUsuario() },
        body: {
          banca: banca.trim(),
          cargo: cargo.trim(),
          dataProva: dataProva || null,
          disciplinas: disciplinasTexto,
        },
      });
      if (error) {
        avisar(extrairErro(error, response.status), 'alerta');
        return;
      }
      concluirSalvamento();
    } finally {
      setSalvando(false);
    }
  }

  return (
    <div>
      {edital ? (
        <EditalSalvo edital={edital} aoExcluir={aoSalvar} />
      ) : (
        <p className="nota">Nenhum edital cadastrado ainda.</p>
      )}

      <div>
        <SeletorArquivos
          id="pdfEdital"
          rotulo="PDF do edital"
          multiplo={false}
          arquivos={arquivosPdf}
          aoMudar={(lista) => {
            setArquivosPdf(lista);
            setErroPdf('');
          }}
          erro={erroPdf}
        />
        <div className="fila espaco-topo">
          <Botao
            icone="ler"
            variante="primario"
            ocupado={lendo}
            textoOcupado={naFila ? 'Na fila, já começo...' : 'Lendo o edital...'}
            onClick={lerEdital}
          >
            Ler edital
          </Botao>
        </div>
      </div>

      {resumo && (
        <div className="cartao suave espaco-topo">
          <p className="linha-info">
            Banca: {resumo.banca ?? '?'} · Prova: {formatarData(resumo.dataProva)}
          </p>
          {resumo.cargos.length > 0 ? (
            <>
              <div className="grupo-campo">
                <label className="rotulo-campo" htmlFor="cargoEdital">
                  Cargo
                </label>
                <select
                  id="cargoEdital"
                  className="campo"
                  value={cargoSelecionado}
                  onChange={(e) => setCargoSelecionado(e.target.value)}
                >
                  {resumo.cargos.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div className="fila">
                <Botao
                  icone="brilho"
                  variante="primario"
                  ocupado={extraindo}
                  textoOcupado={naFila ? 'Na fila, já começo...' : 'Extraindo...'}
                  onClick={extrairDisciplinas}
                >
                  Extrair disciplinas
                </Botao>
              </div>
            </>
          ) : (
            <Alerta tipo="aviso">Não encontrei cargos no PDF. Use o cadastro à mão abaixo.</Alerta>
          )}
        </div>
      )}

      {rascunho && (
        <div className="espaco-topo">
          <h2>
            {rascunho.edital.cargo} · {rascunho.edital.banca}
          </h2>
          <p className="nota">Prova: {formatarData(rascunho.edital.dataProva)}</p>
          {(rascunho.avisos ?? []).map((texto, i) => (
            <Alerta key={i} tipo="aviso">
              {texto}
            </Alerta>
          ))}
          <ul className="disciplinas">
            {rascunho.edital.disciplinas.map((d) => (
              <li key={d.nome}>
                <span>{d.nome}</span>
                <span>
                  {d.questoes ? `${d.questoes} questões · ` : ''}
                  {(d.topicos ?? []).length} tópicos
                </span>
              </li>
            ))}
          </ul>
          <div className="fila">
            <Botao
              icone="certo"
              variante="primario"
              ocupado={salvando}
              textoOcupado="Salvando..."
              onClick={confirmarEdital}
            >
              Confirmar e salvar
            </Botao>
          </div>
          <p className="nota">Algo errado? Corrija em &quot;Cadastrar ou corrigir à mão&quot;.</p>
        </div>
      )}

      <details className="recolhido">
        <summary>
          <Icone nome="editar" /> Cadastrar ou corrigir à mão
        </summary>
        <form onSubmit={salvarManual}>
          <div className="duas-colunas">
            <div className="grupo-campo">
              <label className="rotulo-campo" htmlFor="manualBanca">
                Banca
              </label>
              <input
                id="manualBanca"
                className="campo"
                required
                maxLength={200}
                value={banca}
                onChange={(e) => setBanca(e.target.value)}
              />
            </div>
            <div className="grupo-campo">
              <label className="rotulo-campo" htmlFor="manualCargo">
                Cargo
              </label>
              <input
                id="manualCargo"
                className="campo"
                required
                maxLength={300}
                value={cargo}
                onChange={(e) => setCargo(e.target.value)}
              />
            </div>
          </div>
          <div className="grupo-campo">
            <label className="rotulo-campo" htmlFor="manualData">
              Data da prova
            </label>
            <input
              id="manualData"
              className="campo"
              type="date"
              value={dataProva}
              onChange={(e) => setDataProva(e.target.value)}
            />
          </div>
          <div className="grupo-campo">
            <label className="rotulo-campo" htmlFor="manualDisciplinas">
              Disciplinas
            </label>
            <textarea
              id="manualDisciplinas"
              className="campo"
              rows={7}
              required
              maxLength={50_000}
              value={disciplinasTexto}
              onChange={(e) => setDisciplinasTexto(e.target.value)}
            />
            <p className="dica">Uma por linha: Nome (questões): tópico 1; tópico 2</p>
          </div>
          <Botao
            icone="certo"
            variante="primario"
            type="submit"
            ocupado={salvando}
            textoOcupado="Salvando..."
          >
            Salvar edital
          </Botao>
        </form>
      </details>
    </div>
  );
}
