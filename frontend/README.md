# Frontend (`frontend/`)

**Frente responsável:** Frente 5 (Segurança, interface e deploy).

Aplicação **SPA em React 19 + Vite 6 + TypeScript 5.8 (modo estrito)** com cliente HTTP tipado gerado automaticamente a partir do `/openapi.json` do FastAPI. Em produção é compilada em container multi-stage (`node:22-alpine` → `nginx:1.27-alpine`) e servida pelo nginx com proxy reverso `/api/*` → `backend:8000/*` (mesma origem, sem CORS, com CSP e `limit_req`).

---

## Estrutura (`app/` + `shared/` + `modules/`)

```text
frontend/
├── src/
│   ├── main.tsx                # Bootstrap React + CSS global
│   ├── app/                    # Shell: App.tsx (rotas + QueryClient), Layout.tsx (sidebar/menu), AppContext.tsx (usuário + toasts)
│   ├── shared/                 # Código compartilhado (ver src/shared/README.md)
│   │   ├── api/                # schema.d.ts (gerado), tipos.ts, cliente.ts, hooks.ts
│   │   ├── components/         # Icone.tsx, UI.tsx, SeletorTopico.tsx
│   │   ├── lib/                # usuario.ts, conversas.ts, datas.ts
│   │   └── styles/             # estilo.css
│   └── modules/                # 1 pasta por tela/domínio (ver src/modules/README.md)
│       ├── inicio/             # TelaInicio.tsx (Home Liquid Glass + carrossel + preview Pós-MVP)
│       ├── materiais/          # TelaMateriais.tsx + CartaoEdital.tsx
│       ├── chat/               # PainelChat.tsx + DialogoBase.tsx
│       ├── duvidas/            # TelaDuvidas.tsx
│       ├── plano/              # TelaPlano.tsx
│       ├── resumos/            # TelaResumos.tsx
│       └── questoes/           # TelaQuestoes.tsx
├── tests/                      # Vitest + Testing Library (setup.ts, app.test.tsx)
├── Dockerfile                  # multi-stage: node build -> nginx
├── nginx.conf                  # SPA fallback + CSP + rate limit + proxy /api
└── vite.config.ts              # dev server (:5173) com proxy /api -> localhost:8000
```

---

## Comandos

```bash
npm install
npm run dev         # http://localhost:5173 (proxy /api -> http://127.0.0.1:8000)
npm run typecheck   # tsc --noEmit
npm test            # vitest run
npm run build       # tsc -b && vite build
```

### Regenerar tipos quando mudar a API do backend

```bash
make gen-api
```
