import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { EtapaBase } from '../src/shared/components/fluxo/EtapaBase';

const MATERIAIS = [
  { arquivo: 'aula07.pdf', trechos: 30 },
  { arquivo: 'lgpd.html', trechos: 4, url: 'https://www.gov.br/lgpd', titulo: 'LGPD: princípios' },
  { arquivo: 'inss.html', trechos: 3, url: 'https://inss.gov.br/cargos', titulo: 'Técnico do INSS' },
];

function renderizar(aoContinuar = vi.fn()) {
  render(
    <MemoryRouter>
      <EtapaBase
        titulo="De onde saem as questões?"
        descricao=""
        textoEdital={null}
        avisoSemMaterial=""
        edital={null}
        materiais={MATERIAIS}
        inicial={null}
        aoContinuar={aoContinuar}
      />
    </MemoryRouter>,
  );
  return aoContinuar;
}

describe('fontes da web na base', () => {
  it('lista cada página com título e site e deixa escolher só uma', () => {
    const aoContinuar = renderizar();
    expect(screen.getByText('· gov.br', { exact: false })).toBeTruthy();
    expect(screen.getByText('· inss.gov.br', { exact: false })).toBeTruthy();

    fireEvent.click(screen.getByLabelText(/Técnico do INSS/));
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }));

    expect(aoContinuar).toHaveBeenCalledWith({ usarEdital: false, materiais: ['aula07.pdf', 'lgpd.html'] });
  });

  it('"Fontes da web" marca e desmarca todas sem mexer nos PDFs', () => {
    const aoContinuar = renderizar();
    const todas = screen.getByLabelText(/Fontes da web/) as HTMLInputElement;

    fireEvent.click(todas);
    expect((screen.getByLabelText(/LGPD/) as HTMLInputElement).checked).toBe(false);
    fireEvent.click(screen.getByLabelText(/LGPD/));
    expect(todas.indeterminate).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }));

    expect(aoContinuar).toHaveBeenCalledWith({ usarEdital: false, materiais: ['aula07.pdf', 'lgpd.html'] });
  });
});
