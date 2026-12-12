import { fireEvent, render, screen, within } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { DialogoBase } from '../src/modules/chat/DialogoBase';

it('permite escolher as leis sem edital nem PDF e reabrir a seleção', () => {
  const confirmar = vi.fn();
  const props = { materiais: [], edital: null, aoConfirmar: confirmar, aoCancelar: vi.fn() };
  const tela = render(<DialogoBase {...props} aberto={false} atual={null} />);
  const modal = tela.container.querySelector('dialog')!;
  modal.showModal = () => { modal.open = true; };
  modal.close = () => { modal.open = false; };
  tela.rerender(<DialogoBase {...props} aberto atual={null} />);

  const leis = within(screen.getByRole('dialog')).getByRole('checkbox', { name: /Leis base/ });
  expect(leis).not.toBeChecked();
  fireEvent.click(leis);
  fireEvent.click(screen.getByRole('button', { name: 'Usar esta base' }));
  const base = { materiais: [], usarEdital: false, usarLeis: true };
  expect(confirmar).toHaveBeenCalledWith(base);

  tela.rerender(<DialogoBase {...props} aberto={false} atual={base} />);
  tela.rerender(<DialogoBase {...props} aberto atual={base} />);
  expect(leis).toBeChecked();
  fireEvent.click(leis);
  fireEvent.click(screen.getByRole('button', { name: 'Usar esta base' }));
  expect(confirmar).toHaveBeenLastCalledWith({ ...base, usarLeis: false });
});
