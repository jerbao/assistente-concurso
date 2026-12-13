import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { FontesWeb } from '../src/modules/materiais/FontesWeb';
import type { ItemMaterial } from '../src/shared/api/tipos';
import { FonteCitada, SelosFonte } from '../src/shared/components/FonteCitada';
import {
  agruparPorAssunto,
  comWeb,
  exibirFonte,
  separarMateriais,
  siteDe,
  tituloDaPagina,
} from '../src/shared/lib/fontesWeb';

const PDF: ItemMaterial = { arquivo: 'aula.pdf', trechos: 10 };
const PAGINA_A: ItemMaterial = {
  arquivo: 'regressao-1.html',
  trechos: 4,
  url: 'https://www.ibm.com/regressao',
  titulo: 'O que é regressão logística?',
  assunto: 'Regressão logística',
};
const PAGINA_B: ItemMaterial = {
  arquivo: 'kmeans-1.html',
  trechos: 3,
  url: 'https://pt.wikipedia.org/k-means',
  titulo: 'K-means',
  assunto: 'K-Means',
};
const ANTIGA: ItemMaterial = { arquivo: 'atos-administrativos-2.html', trechos: 2, url: 'https://a.gov.br/atos' };

describe('fontes da web', () => {
  it('separa PDFs das páginas da web', () => {
    expect(separarMateriais([PDF, PAGINA_A, PAGINA_B])).toEqual({ pdfs: [PDF], web: [PAGINA_A, PAGINA_B] });
  });

  it('usa o título guardado e, em página antiga, deriva do nome do arquivo', () => {
    expect(tituloDaPagina(PAGINA_A)).toBe('O que é regressão logística?');
    expect(tituloDaPagina(ANTIGA)).toBe('Atos administrativos 2');
  });

  it('mostra só o domínio, sem www, e ignora link que não é http(s)', () => {
    expect(siteDe(PAGINA_A.url)).toBe('ibm.com');
    expect(siteDe('javascript:alert(1)')).toBeNull();
  });

  it('agrupa por assunto e junta as páginas sem assunto', () => {
    const grupos = agruparPorAssunto([PAGINA_A, PAGINA_B, ANTIGA]);
    expect(grupos.map((g) => g.assunto)).toEqual(['Regressão logística', 'K-Means', 'Outras páginas']);
  });

  it('cita PDF por arquivo e página, e página da web por título e site', () => {
    expect(exibirFonte('aula.pdf', 3, [PDF])).toEqual({ texto: 'aula.pdf, p. 3', url: null, site: null });
    expect(exibirFonte('regressao-1.html', 1, [PAGINA_A])).toEqual({
      texto: 'O que é regressão logística?',
      url: 'https://www.ibm.com/regressao',
      site: 'ibm.com',
    });
  });

  it('marca e desmarca as páginas da web sem mexer nos PDFs', () => {
    const web = [PAGINA_A, PAGINA_B];
    expect(comWeb(['aula.pdf'], web, true)).toEqual(['aula.pdf', 'regressao-1.html', 'kmeans-1.html']);
    expect(comWeb(['aula.pdf', 'regressao-1.html'], web, false)).toEqual(['aula.pdf']);
  });

  it('FonteCitada vira link para página da web e texto para PDF', () => {
    const { rerender } = render(<FonteCitada arquivo="regressao-1.html" pagina={1} materiais={[PAGINA_A]} />);
    const link = screen.getByRole('link', { name: /O que é regressão logística\?/ });
    expect(link).toHaveAttribute('href', 'https://www.ibm.com/regressao');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    rerender(<FonteCitada arquivo="aula.pdf" pagina={2} materiais={[PDF]} />);
    expect(screen.getByText('aula.pdf, p. 2')).toBeInTheDocument();
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('lista as páginas por assunto e remove pelo arquivo', () => {
    const aoRemover = vi.fn();
    render(<FontesWeb paginas={[PAGINA_A, PAGINA_B]} removendo="" aoRemover={aoRemover} />);
    expect(screen.getByText('2 páginas · 2 assuntos')).toBeInTheDocument();
    expect(screen.getByText('K-Means')).toBeInTheDocument();
    expect(screen.queryByText('kmeans-1.html')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Remover K-means' }));
    expect(aoRemover).toHaveBeenCalledWith('kmeans-1.html');
  });

  it('não aparece sem páginas da web', () => {
    const { container } = render(<FontesWeb paginas={[]} removendo="" aoRemover={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe('selos de fonte na questão', () => {
  it('mostra o site com link para página da web e o arquivo para PDF', () => {
    render(
      <SelosFonte
        fontes={[
          { arquivo: 'regressao-1.html', pagina: 1 },
          { arquivo: 'aula.pdf', pagina: 3 },
        ]}
        materiais={[PAGINA_A, PDF]}
      />,
    );
    const web = screen.getByRole('link', { name: 'Página da web: O que é regressão logística?' });
    expect(web).toHaveTextContent('ibm.com');
    expect(web).toHaveAttribute('href', 'https://www.ibm.com/regressao');
    expect(screen.getByLabelText('PDF: aula.pdf, p. 3')).toHaveTextContent('aula.pdf, p. 3');
  });

  it('página removida do material ainda aparece como web, sem link', () => {
    render(<SelosFonte fontes={[{ arquivo: 'apagada.html', pagina: 1 }]} materiais={[]} />);
    expect(screen.getByLabelText(/^Página da web:/)).toBeInTheDocument();
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('mostra só duas e resume o resto', () => {
    const fontes = [1, 2, 3, 4].map((pagina) => ({ arquivo: 'aula.pdf', pagina }));
    render(<SelosFonte fontes={fontes} materiais={[PDF]} />);
    expect(screen.getByText('+2')).toBeInTheDocument();
  });
});
