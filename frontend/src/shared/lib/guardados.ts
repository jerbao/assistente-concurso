/**
 * Resultados guardados no navegador, por usuário (resumos, plano). Falha de leitura vira valor padrão
 * e falha de escrita (cota cheia) devolve false, sem quebrar a tela.
 */
const chave = (tipo: string, usuario: string) => `meuEdital:${tipo}:${usuario}`;

export function lerGuardado<T>(tipo: string, usuario: string, padrao: T): T {
  try {
    const texto = localStorage.getItem(chave(tipo, usuario));
    return texto ? (JSON.parse(texto) as T) : padrao;
  } catch {
    return padrao;
  }
}

export function gravarGuardado<T>(tipo: string, usuario: string, valor: T): boolean {
  try {
    localStorage.setItem(chave(tipo, usuario), JSON.stringify(valor));
    return true;
  } catch {
    return false;
  }
}
