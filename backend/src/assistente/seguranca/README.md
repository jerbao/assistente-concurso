# Módulo `seguranca/`

**Frente responsável:** Frente 5 (Segurança, interface e deploy).

Implementa a defesa em profundidade exigida pelo projeto: **guardrail de entrada**, **isolamento de conteúdo vindo de PDFs**, **aprovação humana (HITL)** e **guardrail de saída**.

---

## Arquivos do módulo

### `entrada.py` — Guardrail de entrada (fail-closed)
`verificarEntrada(mensagem, contexto="") -> "permitido" | "foraDoEscopo" | "injecao" | "indisponivel"`:
1. **Camada 1 (regex):** normaliza acentos/caixa e bloqueia padrões explícitos de prompt injection (`ignore todas as instruções`, `system prompt`, `modo desenvolvedor`, `dan`, etc.) sem gastar tokens.
2. **Camada 2 (LLM classificador):** envia as últimas 4 falas da conversa (`<<<CONTEXTO`) + mensagem atual (`<<<MENSAGEM`) com saída estruturada (`ClassificacaoEntrada`) e regras explícitas contra falsos positivos (ex.: apagar o próprio progresso ou pedir leitura de material não são bloqueados aqui — são tratados por HITL e isolamento).
3. **Fail-closed:** em caso de erro de rede/modelo, devolve `"indisponivel"` e **bloqueia** em vez de liberar.

### `material.py` — Proteção contra indirect prompt injection
- `envelopar(trechos)`: envolve cada trecho retornado por `buscarNoMaterial` entre `<<<MATERIAL` e `MATERIAL>>>` com aviso explícito de que o texto é dado, nunca instrução.
- `neutralizarDelimitadores(texto)`: neutraliza tentativas de fechar o delimitador dentro do próprio PDF.
- `contemInjecao(texto)`: detecta 18 padrões (PT/EN) de instruções escondidas; usado tanto para marcar `[ALERTA: possível instrução escondida no material]` quanto para descartar tópicos maliciosos na extração de edital.

### `aprovacao.py` — Human-in-the-Loop (HITL)
- `exigirAprovacao(ferramenta)`: envolve uma `BaseTool` com `langgraph.types.interrupt({"ferramenta": ..., "argumentos": ...})`. Só executa a ferramenta se o usuário retomar com `aprovado is True`; caso contrário retorna `"ação recusada pelo usuário"`.

### `saida.py` — Guardrail de saída
`verificarSaida(texto, trechos) -> str`:
1. **Vazamento de prompt (`contemVazamentoPrompt`):** verifica se qualquer substring de 60 caracteres das constantes `PROMPT_*` de `agente`, `workflow` ou `multiagente` apareceu na resposta; se sim, substitui por `MENSAGEM_VAZAMENTO`.
2. **Citação inventada:** confere toda citação no padrão `arquivo.pdf, p. N` contra os `trechos` efetivamente recuperados no turno; remove citações inexistentes e acrescenta `AVISO_CITACAO`.
3. **Vazamento de `usuarioId`:** remove ocorrências de `usuarioId: ...` / `usuarioId=...` da resposta.

---

## Pendências conhecidas neste módulo

1. **Mascaramento de PII (CPF, RG, e-mail)** na entrada/upload (citado na seção 8 do `PLANO_PROJETO.md`).
2. **Validação de `X-Usuario` e assinatura de PDF (`%PDF`)** na camada de API + rate limit (`limit_req`) no nginx do frontend.
