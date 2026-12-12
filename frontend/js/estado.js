// Usuário de teste e avisos flutuantes.

import { h, icone } from './dom.js';

const CHAVE_USUARIO = 'meuEdital:usuario';
const USUARIO_PADRAO = 'estudante1';
const DURACAO_AVISO_MS = 3500;

/** @returns {string} */
export function usuarioAtual() {
  return localStorage.getItem(CHAVE_USUARIO)?.trim() || USUARIO_PADRAO;
}

/** @param {string} usuario */
export function definirUsuario(usuario) {
  localStorage.setItem(CHAVE_USUARIO, usuario.trim() || USUARIO_PADRAO);
}

/** Aviso curto no canto (região aria-live): substitui o st.toast. */
export function avisar(texto, nomeIcone = 'info') {
  const area = document.getElementById('avisos');
  const aviso = h('div', { class: 'aviso-flutuante' }, icone(nomeIcone), h('span', {}, texto));
  area.append(aviso);
  setTimeout(() => aviso.remove(), DURACAO_AVISO_MS);
}

export function emBreve(nome) {
  avisar(`${nome}: em breve.`, 'relogio');
}
