export type NomeIcone =
  | 'pasta'
  | 'mensagem'
  | 'calendario'
  | 'documento'
  | 'questoes'
  | 'mais'
  | 'enviar'
  | 'baixar'
  | 'brilho'
  | 'certo'
  | 'fechar'
  | 'util'
  | 'naoUtil'
  | 'copiar'
  | 'refazer'
  | 'menu'
  | 'subir'
  | 'grafico'
  | 'relogio'
  | 'repetir'
  | 'cartoes'
  | 'alerta'
  | 'info'
  | 'pessoa'
  | 'livro'
  | 'editar'
  | 'ler'
  | 'cronometro'
  | 'globo'
  | 'lixeira'
  | 'expandir'
  | 'bandeira';

const CAMINHOS: Record<NomeIcone, string> = {
  pasta: 'M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z',
  mensagem: 'M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z',
  calendario: 'M16 2v4M8 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z',
  documento: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6M16 13H8M16 17H8M10 9H8',
  questoes: 'm3 17 2 2 4-4M3 7l2 2 4-4M13 6h8M13 12h8M13 18h8',
  mais: 'M12 5v14M5 12h14',
  enviar: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12',
  baixar: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3',
  brilho: 'M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z M19 3v4M17 5h4',
  certo: 'M20 6 9 17l-5-5',
  fechar: 'M18 6 6 18M6 6l12 12',
  util: 'M7 10v12M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z',
  naoUtil: 'M17 14V2M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z',
  copiar: 'M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1 M11 9h9a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2z',
  refazer: 'M21 12a9 9 0 1 1-3-6.7L21 8 M21 3v5h-5',
  menu: 'M4 6h16M4 12h16M4 18h16',
  subir: 'M12 19V5M5 12l7-7 7 7',
  grafico: 'M3 3v18h18 M7 15l4-4 3 3 5-6',
  relogio: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M12 6v6l4 2',
  repetir: 'm17 2 4 4-4 4 M3 11v-1a4 4 0 0 1 4-4h14M7 22l-4-4 4-4 M21 13v1a4 4 0 0 1-4 4H3',
  cartoes: 'm12 2 10 5-10 5L2 7z m0 15 10-5M2 17l10 5M2 12l10 5 10-5',
  alerta: 'M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z M12 9v4M12 17h.01',
  info: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M12 16v-4M12 8h.01',
  pessoa: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M4 21a8 8 0 0 1 16 0',
  livro: 'M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5z M6.5 17A2.5 2.5 0 0 0 4 19.5 2.5 2.5 0 0 0 6.5 22H20v-5',
  editar: 'M12 20h9 M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z',
  ler: 'M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2M7 12h10',
  cronometro: 'M12 6a8 8 0 1 0 0 16 8 8 0 0 0 0-16z M12 10v4l2 2M10 2h4',
  globo: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M2 12h20 M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z',
  lixeira: 'M3 6h18 M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2 M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6 M10 11v6 M14 11v6',
  expandir: 'M15 3h6v6 M9 21H3v-6 M21 3l-7 7 M3 21l7-7',
  bandeira: 'M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z M4 22v-7',
};

export function Icone({ nome }: { nome: NomeIcone }) {
  return (
    <svg viewBox="0 0 24 24" className="ic" aria-hidden="true">
      <path d={CAMINHOS[nome]} />
    </svg>
  );
}
