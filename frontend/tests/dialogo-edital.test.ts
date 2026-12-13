import { filtrarDisciplinas, totalTopicos } from '../src/modules/materiais/DialogoEdital';

const disciplinas = [
  { nome: 'Língua Portuguesa', topicos: ['Emprego da crase', 'Concordância verbal'] },
  { nome: 'Direito Administrativo', topicos: ['Atos administrativos', 'Licitações'] },
  { nome: 'Raciocínio Lógico' },
];

describe('filtrarDisciplinas', () => {
  it('sem termo mostra tudo', () => {
    expect(filtrarDisciplinas(disciplinas, '  ')).toHaveLength(3);
  });

  it('acha tópico sem acento nem maiúscula e mostra só os tópicos que casam', () => {
    const [unica, ...resto] = filtrarDisciplinas(disciplinas, 'CONCORDANCIA');
    expect(resto).toHaveLength(0);
    expect(unica.disciplina.nome).toBe('Língua Portuguesa');
    expect(unica.topicos).toEqual(['Concordância verbal']);
  });

  it('nome da disciplina casando mostra todos os tópicos dela', () => {
    const [unica] = filtrarDisciplinas(disciplinas, 'administrativo');
    expect(unica.topicos).toEqual(['Atos administrativos', 'Licitações']);
  });

  it('sem resultado devolve lista vazia; total conta tópicos', () => {
    expect(filtrarDisciplinas(disciplinas, 'física quântica')).toEqual([]);
    expect(totalTopicos(disciplinas)).toBe(4);
  });
});
