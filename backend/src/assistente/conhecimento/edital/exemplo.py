from datetime import date

from assistente.conhecimento.edital.modelos import Disciplina, Edital

EDITAL_EXEMPLO = Edital(
    banca="Cebraspe",
    cargo="Analista Judiciário",
    dataProva=date(2027, 3, 14),
    disciplinas=[
        Disciplina(
            nome="Direito Constitucional",
            topicos=["Princípios Fundamentais", "Direitos e Garantias Fundamentais"],
        ),
        Disciplina(
            nome="Direito Administrativo",
            topicos=["Atos Administrativos", "Licitações e Contratos"],
        ),
    ],
)
