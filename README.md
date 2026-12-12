# Assistente de Concurso

Fazendo

## Como rodar

```bash
pip install -r requirements.txt
uvicorn api:app --port 8000
```

Abra http://localhost:8000/ (redireciona para a interface em `/app/`).

A interface é HTML/CSS/JS sem etapa de build, em `web/`, servida pela própria API.

## Testes

```bash
python -m pytest -q
node --test tests/web/markdown.test.mjs
```
