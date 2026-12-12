export const CHAVE_USUARIO = 'meuEdital:usuario';
export const CHAVE_NOME = 'meuEdital:nome';
export const NOME_PADRAO = 'Estudante';

// Mesmo formato aceito pela API (X-Usuario): 1 a 64 caracteres de [A-Za-z0-9._-].
const FORMATO_VALIDO = /^[A-Za-z0-9._-]{1,64}$/;
// Valor do antigo padrão compartilhado: nunca mais deve ser usado.
const USUARIO_LEGADO = 'estudante1';

// crypto.randomUUID só existe em contexto seguro (https/localhost); o deploy
// pode estar em http, então getRandomValues é o plano B.
export function gerarUsuarioAleatorio(): string {
  if (typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

function valido(usuario: string | null | undefined): usuario is string {
  return !!usuario && usuario !== USUARIO_LEGADO && FORMATO_VALIDO.test(usuario);
}

// Atalho de desenvolvimento: abrir a página com ?usuario=ana troca o id (útil para
// simular duas pessoas). Sem login, o id é a única identidade.
function usuarioDaUrl(): string | null {
  const valor = new URLSearchParams(window.location.search).get('usuario')?.trim();
  return valido(valor) ? valor : null;
}

export function lerUsuario(): string {
  const daUrl = usuarioDaUrl();
  if (daUrl) {
    localStorage.setItem(CHAVE_USUARIO, daUrl);
    return daUrl;
  }
  const guardado = localStorage.getItem(CHAVE_USUARIO)?.trim();
  if (valido(guardado)) return guardado;
  const novo = gerarUsuarioAleatorio();
  localStorage.setItem(CHAVE_USUARIO, novo);
  return novo;
}

export function salvarUsuario(usuario: string): string {
  const limpo = usuario.trim();
  const final = valido(limpo) ? limpo : gerarUsuarioAleatorio();
  localStorage.setItem(CHAVE_USUARIO, final);
  return final;
}

// Nome de exibição: só rótulo na tela, não identifica nem isola ninguém.
export function lerNome(): string {
  return localStorage.getItem(CHAVE_NOME)?.trim() || NOME_PADRAO;
}

export function salvarNome(nome: string): string {
  const limpo = nome.trim().slice(0, 40) || NOME_PADRAO;
  localStorage.setItem(CHAVE_NOME, limpo);
  return limpo;
}
