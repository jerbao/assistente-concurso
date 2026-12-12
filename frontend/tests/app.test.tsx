import { render, screen } from '@testing-library/react';
import Markdown from 'react-markdown';
import { describe, expect, it } from 'vitest';
import { gravarFio, lerFio, novoFio, resumoBase } from '../src/shared/lib/conversas';
import { formatarData } from '../src/shared/lib/datas';
import { CHAVE_USUARIO, lerNome, lerUsuario, NOME_PADRAO, salvarNome, salvarUsuario } from '../src/shared/lib/usuario';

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
    expect(resumoBase({ usarEdital: false, usarLeis: true, materiais: [] })).toBe('leis base');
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
  it('gera id aleatório e estável quando não há usuário salvo', () => {
    localStorage.clear();
    const primeiro = lerUsuario();
    expect(primeiro).toMatch(/^[A-Za-z0-9._-]{1,64}$/);
    expect(primeiro).not.toBe('estudante1');
    expect(lerUsuario()).toBe(primeiro);
    expect(localStorage.getItem(CHAVE_USUARIO)).toBe(primeiro);
  });

  it('dois navegadores sem nome escolhido recebem ids diferentes', () => {
    localStorage.clear();
    const a = lerUsuario();
    localStorage.clear();
    expect(lerUsuario()).not.toBe(a);
  });

  it('persiste nome escolhido e troca o legado e valores inválidos', () => {
    localStorage.clear();
    expect(salvarUsuario('  lucas  ')).toBe('lucas');
    expect(lerUsuario()).toBe('lucas');
    localStorage.setItem(CHAVE_USUARIO, 'estudante1');
    expect(lerUsuario()).not.toBe('estudante1');
    expect(salvarUsuario('   ')).not.toBe('');
    expect(salvarUsuario('nome com espaço')).not.toBe('nome com espaço');
  });

  it('nome de exibição é só rótulo e não muda o id', () => {
    localStorage.clear();
    const id = lerUsuario();
    expect(lerNome()).toBe(NOME_PADRAO);
    expect(salvarNome('  Mariana  ')).toBe('Mariana');
    expect(lerNome()).toBe('Mariana');
    expect(salvarNome('   ')).toBe(NOME_PADRAO);
    expect(lerUsuario()).toBe(id);
  });

  it('?usuario= na URL troca o id (atalho de desenvolvimento)', () => {
    localStorage.clear();
    window.history.pushState({}, '', '/?usuario=ana');
    expect(lerUsuario()).toBe('ana');
    window.history.pushState({}, '', '/?usuario=in%20valido');
    expect(lerUsuario()).toBe('ana');
    window.history.pushState({}, '', '/');
  });

  it('formata data ISO em pt-BR', () => {
    expect(formatarData('2026-12-20')).toBe('20/12/2026');
    expect(formatarData(null)).toBe('sem data');
  });
});
