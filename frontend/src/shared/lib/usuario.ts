export const CHAVE_USUARIO = 'meuEdital:usuario';
export const USUARIO_PADRAO = 'estudante1';

export function lerUsuario(): string {
  return localStorage.getItem(CHAVE_USUARIO)?.trim() || USUARIO_PADRAO;
}

export function salvarUsuario(usuario: string): string {
  const limpo = usuario.trim() || USUARIO_PADRAO;
  localStorage.setItem(CHAVE_USUARIO, limpo);
  return limpo;
}
