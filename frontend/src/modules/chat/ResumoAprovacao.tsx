import type { AprovacaoPendente } from '../../shared/api/tipos';
import { Alerta } from '../../shared/components/UI';
import { formatarData } from '../../shared/lib/datas';

function texto(valor: unknown): string {
  return typeof valor === 'string' ? valor.trim() : '';
}

/** O que o estudante disse no chat para o novo plano; o que faltar vem do perfil salvo. */
export function detalhesDoPlano(argumentos: Record<string, unknown>): string[] {
  const detalhes: string[] = [];
  const horas = argumentos.horasSemana;
  if (typeof horas === 'number' && horas > 0) detalhes.push(`${horas} h por semana`);
  if (texto(argumentos.dataProva)) detalhes.push(`prova em ${formatarData(texto(argumentos.dataProva))}`);
  if (texto(argumentos.dificuldades)) detalhes.push(`dificuldade em ${texto(argumentos.dificuldades)}`);
  if (texto(argumentos.observacoes)) detalhes.push(texto(argumentos.observacoes));
  return detalhes;
}

/** Aviso das ações que pedem aprovação sem formulário próprio (o caderno usa o FormularioCaderno). */
export function ResumoAprovacao({ aprovacao }: { aprovacao: AprovacaoPendente }) {
  if (aprovacao.ferramenta === 'criarPlano') {
    const detalhes = detalhesDoPlano(aprovacao.argumentos ?? {});
    return (
      <Alerta tipo="aviso">
        <strong>Montar um novo plano de estudos?</strong> Ele substitui o plano atual.{' '}
        {detalhes.length ? `Com ${detalhes.join(', ')}; o resto vem do seu perfil.` : 'Usa o seu perfil salvo.'}
      </Alerta>
    );
  }
  return (
    <Alerta tipo="aviso">
      Ação pendente de aprovação: <strong>{aprovacao.ferramenta}</strong>. Deseja autorizar?
    </Alerta>
  );
}
