import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { ATALHOS, AtalhosCriar } from '../src/modules/chat/AtalhosCriar';
import { BarraBase, etiquetasDaBase } from '../src/modules/chat/BarraBase';

const MATERIAIS = [
  { arquivo: 'Aula 07.pdf', trechos: 10 },
  { arquivo: 'Aula 08.pdf', trechos: 10 },
  { arquivo: 'Aula 09.pdf', trechos: 10 },
  { arquivo: 'lgpd.html', trechos: 2, url: 'https://gov.br/lgpd' },
];

describe('barra da base', () => {
  it('mostra edital, leis, dois PDFs pelo nome, o resto contado e as páginas da web', () => {
    const base = { usarEdital: true, usarLeis: true, materiais: MATERIAIS.map((m) => m.arquivo) };
    expect(etiquetasDaBase(base, MATERIAIS).map((e) => e.texto)).toEqual([
      'Edital',
      'Leis base',
      'Aula 07',
      'Aula 08',
      '+1 PDF',
      '1 página da web',
    ]);
  });

  it('sem base pede para escolher com botão principal', () => {
    const aoTrocar = vi.fn();
    render(<BarraBase base={null} materiais={MATERIAIS} aoTrocar={aoTrocar} />);
    fireEvent.click(screen.getByRole('button', { name: /Escolher base/ }));
    expect(aoTrocar).toHaveBeenCalled();
  });

  it('base sem material avisa que as respostas são gerais', () => {
    render(<BarraBase base={{ usarEdital: false, materiais: [] }} materiais={[]} aoTrocar={vi.fn()} />);
    expect(screen.getByText('Sem material: respostas gerais')).toBeTruthy();
    expect(screen.getByRole('button', { name: /Trocar base/ })).toBeTruthy();
  });
});

describe('atalhos de criar', () => {
  it('cada card devolve o atalho escolhido', () => {
    const aoEscolher = vi.fn();
    render(<AtalhosCriar temBase desativado={false} aoEscolher={aoEscolher} />);
    fireEvent.click(screen.getByRole('button', { name: /Plano de estudos/ }));
    expect(aoEscolher).toHaveBeenCalledWith(ATALHOS.find((a) => a.id === 'plano'));
    expect(screen.getByText('Criar com esta base')).toBeTruthy();
  });

  it('desativados enquanto o assistente responde', () => {
    render(<AtalhosCriar temBase={false} desativado aoEscolher={vi.fn()} />);
    expect(screen.getAllByRole('button').every((b) => (b as HTMLButtonElement).disabled)).toBe(true);
    expect(screen.getByText('Criar')).toBeTruthy();
  });
});
