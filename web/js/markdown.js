// Markdown mínimo e seguro para as respostas do assistente: escapa TODO o HTML antes de formatar.
// Cobre parágrafos, títulos, listas, citações, tabelas, **negrito**, *itálico* e `código`.

function escapar(texto) {
  return texto.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function inline(texto) {
  return escapar(texto)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>')
    .replace(/(^|\W)_([^_\s][^_]*)_(?=\W|$)/g, '$1<em>$2</em>');
}

const LISTA = /^\s*([-*+]|\d+[.)])\s+(.*)$/;
const TABELA = /^\s*\|.*\|\s*$/;
const SEPARADOR = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;

function celulas(linha) {
  return linha.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => inline(c.trim()));
}

function tabela(linhas) {
  const [cabecalho, , ...corpo] = linhas;
  const th = celulas(cabecalho).map((c) => `<th>${c}</th>`).join('');
  const tr = corpo.map((l) => `<tr>${celulas(l).map((c) => `<td>${c}</td>`).join('')}</tr>`).join('');
  return `<div class="tabela"><table><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>`;
}

/** @param {string} texto @returns {string} HTML seguro */
export function markdownParaHtml(texto) {
  const linhas = String(texto ?? '').replace(/\r\n?/g, '\n').split('\n');
  const blocos = [];
  let i = 0;
  while (i < linhas.length) {
    const linha = linhas[i];
    if (!linha.trim()) { i += 1; continue; }
    const titulo = linha.match(/^(#{1,6})\s+(.*)$/);
    if (titulo) {
      const nivel = Math.min(titulo[1].length + 2, 6);
      blocos.push(`<h${nivel}>${inline(titulo[2])}</h${nivel}>`);
      i += 1;
      continue;
    }
    if (TABELA.test(linha) && SEPARADOR.test(linhas[i + 1] ?? '')) {
      const grupo = [];
      while (i < linhas.length && TABELA.test(linhas[i])) grupo.push(linhas[i++]);
      blocos.push(tabela(grupo));
      continue;
    }
    if (LISTA.test(linha)) {
      const ordenada = /^\s*\d/.test(linha);
      const itens = [];
      while (i < linhas.length && (LISTA.test(linhas[i]) || (/^\s{2,}\S/.test(linhas[i]) && itens.length))) {
        const item = linhas[i].match(LISTA);
        if (item) itens.push(inline(item[2]));
        else itens[itens.length - 1] += ` ${inline(linhas[i].trim())}`;
        i += 1;
      }
      const tag = ordenada ? 'ol' : 'ul';
      blocos.push(`<${tag}>${itens.map((t) => `<li>${t}</li>`).join('')}</${tag}>`);
      continue;
    }
    if (/^\s*>/.test(linha)) {
      const citacao = [];
      while (i < linhas.length && /^\s*>/.test(linhas[i])) citacao.push(inline(linhas[i++].replace(/^\s*>\s?/, '')));
      blocos.push(`<blockquote>${citacao.join('<br>')}</blockquote>`);
      continue;
    }
    const paragrafo = [inline(linhas[i++])]; // consome ao menos uma linha: nunca trava
    while (i < linhas.length && linhas[i].trim() && !LISTA.test(linhas[i]) && !/^#{1,6}\s/.test(linhas[i]) && !TABELA.test(linhas[i])) {
      paragrafo.push(inline(linhas[i++]));
    }
    blocos.push(`<p>${paragrafo.join('<br>')}</p>`);
  }
  return blocos.join('');
}
