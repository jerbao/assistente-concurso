import { render, screen } from '@testing-library/react';
import Markdown from 'react-markdown';
import { describe, expect, it } from 'vitest';
import { gravarFio, lerFio, novoFio, resumoBase } from '../src/shared/lib/conversas';
import { formatarData } from '../src/shared/lib/datas';
import { lerUsuario, salvarUsuario, USUARIO_PADRAO } from '../src/shared/lib/usuario';

describe('segurança do markdown (react-markdown)', () => {
  it('não injeta HTML arbitrário vindo do modelo', () => {
    const { container } = render(
      <Markdown>{'<img src=x onerror=alert(1)> **ok**'}</Markdown>,
    );
    expect(container.querySelector('img')).toBeNull();
    expect(screen.getByText('ok').tagName).toBe('STRONG');
  });
});

describe('conversas e resumo de base', () => {
  it('formata resumo de base conforme seleção', () => {
    expect(resumoBase({ usarEdital: true, materiais: [] })).toBe('edital');
    expect(resumoBase({ usarEdital: true, materiais: ['cf.pdf'] })).toBe('edital + cf.pdf');
    expect(resumoBase({ usarEdital: false, materiais: ['a.pdf', 'b.pdf'] })).toBe('2 materiais');
    expect(resumoBase({ usarEdital: false, materiais: [] })).toBe(
      'sem material (respostas gerais)',
    );
  });

  it('persiste e recupera fio por usuário e modo', () => {
    localStorage.clear();
    const fio = { ...novoFio(), mensagens: [{ papel: 'usuario' as const, texto: 'oi' }] };
    expect(gravarFio('ana', 'duvidas', fio)).toBe(true);
    expect(lerFio('ana', 'duvidas').mensagens).toHaveLength(1);
    expect(lerFio('bia', 'duvidas').mensagens).toHaveLength(0);
  });
});

describe('usuário e datas', () => {
  it('usa padrão quando vazio e persiste novo valor', () => {
    localStorage.clear();
    expect(lerUsuario()).toBe(USUARIO_PADRAO);
    expect(salvarUsuario('  lucas  ')).toBe('lucas');
    expect(lerUsuario()).toBe('lucas');
  });

  it('formata data ISO em pt-BR', () => {
    expect(formatarData('2026-12-20')).toBe('20/12/2026');
    expect(formatarData(null)).toBe('sem data');
  });
});
