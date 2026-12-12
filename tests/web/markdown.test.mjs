// node --test tests/web/markdown.test.mjs : renderizador de markdown das respostas (segurança e formatos).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { markdownParaHtml } from '../../web/js/markdown.js';

test('escapa HTML vindo do modelo', () => {
  const html = markdownParaHtml('<img src=x onerror=alert(1)> **ok**');
  assert.ok(!html.includes('<img'));
  assert.ok(html.includes('&lt;img'));
  assert.ok(html.includes('<strong>ok</strong>'));
});

test('listas, títulos e tabela', () => {
  const html = markdownParaHtml('## Plano\n- um\n- dois\n\n| Dia | Matéria |\n|---|---|\n| Seg | Direito |');
  assert.match(html, /<h4>Plano<\/h4>/);
  assert.match(html, /<ul><li>um<\/li><li>dois<\/li><\/ul>/);
  assert.match(html, /<th>Dia<\/th>/);
  assert.match(html, /<td>Direito<\/td>/);
});

test('linha com barra sem separador não trava', () => {
  assert.match(markdownParaHtml('| só isso |'), /<p>/);
});

test('entrada vazia', () => {
  assert.equal(markdownParaHtml(''), '');
  assert.equal(markdownParaHtml(undefined), '');
});
