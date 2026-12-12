import { useRef, useState, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { Icone, type NomeIcone } from './Icone';

interface BotaoProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  icone?: NomeIcone;
  variante?: string;
  ocupado?: boolean;
  textoOcupado?: string;
}

export function Botao({
  children,
  icone,
  variante = '',
  ocupado = false,
  textoOcupado,
  disabled,
  className = '',
  type = 'button',
  ...resto
}: BotaoProps) {
  return (
    <button
      type={type}
      className={`botao ${variante} ${className}`.trim()}
      disabled={disabled || ocupado}
      aria-busy={ocupado || undefined}
      {...resto}
    >
      {icone && <Icone nome={icone} />}
      <span>{ocupado && textoOcupado ? textoOcupado : children}</span>
    </button>
  );
}

export function Alerta({ tipo, children }: { tipo: 'aviso' | 'erro' | 'ok'; children: ReactNode }) {
  const iconeNome: NomeIcone = tipo === 'ok' ? 'certo' : 'alerta';
  return (
    <div className={`alerta ${tipo}`} role={tipo === 'erro' ? 'alert' : undefined}>
      <Icone nome={iconeNome} />
      <div>{children}</div>
    </div>
  );
}

export function CabecalhoTela({
  sobre,
  titulo,
  texto,
  acoes,
}: {
  sobre: string;
  titulo: string;
  texto: string;
  acoes?: ReactNode;
}) {
  return (
    <header className="cabecalho">
      <div>
        <div className="sobre">{sobre}</div>
        <h1 id="tituloTela" tabIndex={-1}>
          {titulo}
        </h1>
        <p>{texto}</p>
      </div>
      {acoes && <div className="fila">{acoes}</div>}
    </header>
  );
}

export function TopoCartao({
  passo,
  titulo,
  texto,
  feito = false,
  simulado = false,
}: {
  passo: number;
  titulo: string;
  texto: string;
  feito?: boolean;
  simulado?: boolean;
}) {
  return (
    <div className="cartao-topo">
      <span className={`passo${feito ? ' feito' : ''}`} role="img" aria-label={`Passo ${passo}${feito ? ', concluído' : ''}`}>
        {feito ? <Icone nome="certo" /> : String(passo)}
      </span>
      <div>
        <h2>
          {titulo}
          {simulado && <span className="selo">em breve</span>}
        </h2>
        <p>{texto}</p>
      </div>
    </div>
  );
}

export function Segmentado({
  rotulo,
  opcoes,
  valor,
  aoMudar,
}: {
  rotulo: string;
  opcoes: string[];
  valor: string;
  aoMudar: (novo: string) => void;
}) {
  return (
    <div className="grupo-campo">
      <span className="rotulo-campo">{rotulo}</span>
      <div className="segmentado" role="radiogroup" aria-label={rotulo}>
        {opcoes.map((opcao) => (
          <label key={opcao}>
            <input
              type="radio"
              name={rotulo}
              value={opcao}
              checked={valor === opcao}
              onChange={() => aoMudar(opcao)}
            />
            <span>{opcao}</span>
          </label>
        ))}
      </div>
    </div>
  );
}

export function SeletorArquivos({
  id,
  rotulo,
  multiplo = true,
  arquivos,
  aoMudar,
  erro,
}: {
  id: string;
  rotulo: string;
  multiplo?: boolean;
  arquivos: File[];
  aoMudar: (arquivos: File[]) => void;
  erro?: string;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [arrastando, setArrastando] = useState(false);

  const aceitar = (lista: FileList | null) => {
    const validos = Array.from(lista ?? []).filter((f) => f.name.toLowerCase().endsWith('.pdf'));
    aoMudar(multiplo ? validos : validos.slice(0, 1));
  };

  return (
    <div className="grupo-campo">
      <label
        htmlFor={id}
        className={`soltar${arrastando ? ' arrastando' : ''}`}
        onDragOver={(e) => {
          e.preventDefault();
          setArrastando(true);
        }}
        onDragLeave={() => setArrastando(false)}
        onDrop={(e) => {
          e.preventDefault();
          setArrastando(false);
          aceitar(e.dataTransfer.files);
        }}
      >
        <input
          ref={inputRef}
          id={id}
          type="file"
          accept=".pdf,application/pdf"
          multiple={multiplo}
          onChange={(e) => aceitar(e.target.files)}
        />
        <Icone nome="enviar" />
        <strong>{rotulo}</strong>
        <span>
          {multiplo ? 'Arraste PDFs ou clique para escolher' : 'Arraste um PDF ou clique para escolher'}
        </span>
      </label>
      {arquivos.length > 0 && (
        <ul className="escolhidos">
          {arquivos.map((a) => (
            <li key={a.name}>
              <Icone nome="documento" />
              <span>{a.name}</span>
            </li>
          ))}
        </ul>
      )}
      {erro && <p className="nota erro-texto">{erro}</p>}
    </div>
  );
}
