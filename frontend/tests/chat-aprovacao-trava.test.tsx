import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { avisoFalhaAmbigua, falhaAmbigua, useTravaUnica } from '../src/modules/chat/aprovacao';

describe('trava da aprovação', () => {
  it('duplo clique em Gerar dispara um único envio', async () => {
    let terminar: () => void = () => {};
    const enviar = vi.fn(() => new Promise<void>((resolve) => (terminar = resolve)));
    const { result } = renderHook(() => useTravaUnica());

    let primeiro: Promise<void> | undefined;
    act(() => {
      primeiro = result.current(enviar);
      void result.current(enviar);
    });
    expect(enviar).toHaveBeenCalledTimes(1);

    await act(async () => {
      terminar();
      await primeiro;
    });
    await act(() => result.current(async () => {}));
    expect(enviar).toHaveBeenCalledTimes(1);
  });

  it('libera a trava mesmo quando o envio falha', async () => {
    const { result } = renderHook(() => useTravaUnica());
    await act(() => result.current(() => Promise.reject(new Error('rede'))).catch(() => {}));
    const segundo = vi.fn(async () => {});
    await act(() => result.current(segundo));
    expect(segundo).toHaveBeenCalledTimes(1);
  });
});

describe('falha depois de aprovar', () => {
  it('rede, timeout e 5xx são ambíguos: o servidor pode ter criado o caderno', () => {
    expect(falhaAmbigua({ erro: new TypeError('Failed to fetch') })).toBe(true);
    expect(falhaAmbigua({ erro: Object.assign(new Error('t'), { name: 'TimeoutError' }) })).toBe(true);
    expect(falhaAmbigua({ status: 500 })).toBe(true);
    expect(falhaAmbigua({ status: 504 })).toBe(true);
  });

  it('4xx não é ambíguo: o pedido foi recusado antes de rodar', () => {
    expect(falhaAmbigua({ status: 422 })).toBe(false);
    expect(falhaAmbigua({ status: 409 })).toBe(false);
  });

  it('aviso manda conferir em Questões quando era um caderno', () => {
    expect(avisoFalhaAmbigua('criarCaderno')).toMatch(/Questões/);
    expect(avisoFalhaAmbigua('apagarProgresso')).not.toMatch(/Questões/);
  });
});
