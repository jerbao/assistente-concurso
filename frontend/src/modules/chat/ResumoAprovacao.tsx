import type { AprovacaoPendente } from '../../shared/api/tipos';
import { Alerta } from '../../shared/components/UI';

/** Aviso das ações que pedem aprovação sem formulário próprio (o caderno usa o FormularioCaderno). */
export function ResumoAprovacao({ aprovacao }: { aprovacao: AprovacaoPendente }) {
  return (
    <Alerta tipo="aviso">
      Ação pendente de aprovação: <strong>{aprovacao.ferramenta}</strong>. Deseja autorizar?
    </Alerta>
  );
}
