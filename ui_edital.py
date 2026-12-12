from datetime import date

import requests
import streamlit as st

TIMEOUT_CONSULTA = 30
TIMEOUT_EXTRACAO = 300


def detalheErro(resposta: requests.Response) -> str:
    try:
        detalhe = resposta.json().get("detail")
    except ValueError:
        detalhe = None
    if isinstance(detalhe, list):
        return "Dados inválidos: confira os campos."
    return detalhe or f"Erro {resposta.status_code}."


def chamarApi(metodo: str, url: str, usuarioId: str, timeout: int = TIMEOUT_CONSULTA, **argumentos):
    try:
        resposta = requests.request(
            metodo, url, headers={"X-Usuario": usuarioId}, timeout=timeout, **argumentos
        )
    except requests.RequestException:
        st.error("Não consegui falar com a API.")
        return None
    if resposta.status_code == 404 and metodo == "GET":
        return None
    if not resposta.ok:
        st.error(detalheErro(resposta))
        return None
    return resposta.json()


def formatarDisciplinas(disciplinas: list[dict]) -> str:
    linhas = []
    for disciplina in disciplinas:
        questoes = f" ({disciplina['questoes']})" if disciplina.get("questoes") is not None else ""
        topicos = "; ".join(disciplina.get("topicos", []))
        linhas.append(f"{disciplina['nome']}{questoes}: {topicos}" if topicos else f"{disciplina['nome']}{questoes}")
    return "\n".join(linhas)


def limparFluxo() -> None:
    st.session_state.resumoEdital = None
    st.session_state.rascunhoEdital = None


def mostrarAtual(apiUrl: str, usuarioId: str) -> None:
    atual = chamarApi("GET", f"{apiUrl}/edital", usuarioId)
    if atual is None:
        st.caption("Nenhum edital cadastrado.")
        return
    dataProva = atual.get("dataProva") or "sem data"
    st.caption(f"Atual: {atual['cargo']} · {atual['banca']} · prova {dataProva}")


def lerPdf(apiUrl: str, usuarioId: str) -> None:
    arquivo = st.file_uploader("PDF do edital", type=["pdf"], key="pdfEdital")
    if not st.button("Ler edital", disabled=arquivo is None):
        return
    with st.spinner("Lendo o edital..."):
        resposta = chamarApi(
            "POST", f"{apiUrl}/material", usuarioId, TIMEOUT_EXTRACAO,
            files={"arquivo": (arquivo.name, arquivo.getvalue(), "application/pdf")},
            data={"tipo": "edital"},
        )
    if resposta:
        st.session_state.resumoEdital = resposta["resumo"]
        st.session_state.rascunhoEdital = None


def escolherCargo(apiUrl: str, usuarioId: str) -> None:
    resumo = st.session_state.get("resumoEdital")
    if not resumo:
        return
    st.write(f"Banca: {resumo.get('banca') or '?'} · Prova: {resumo.get('dataProva') or '?'}")
    cargo = st.selectbox("Cargo", resumo["cargos"])
    if st.button("Extrair disciplinas"):
        with st.spinner("Extraindo as disciplinas do cargo..."):
            resultado = chamarApi(
                "POST", f"{apiUrl}/edital/extrair", usuarioId, TIMEOUT_EXTRACAO, json={"cargo": cargo}
            )
        if resultado:
            st.session_state.rascunhoEdital = resultado


def revisarRascunho(apiUrl: str, usuarioId: str) -> None:
    rascunho = st.session_state.get("rascunhoEdital")
    if not rascunho:
        return
    edital = rascunho["edital"]
    st.markdown(f"**{edital['cargo']}** · {edital['banca']} · prova {edital.get('dataProva') or '?'}")
    for aviso in rascunho.get("avisos", []):
        st.warning(aviso)
    for disciplina in edital["disciplinas"]:
        questoes = f" · {disciplina['questoes']} questões" if disciplina.get("questoes") else ""
        st.write(f"- {disciplina['nome']}{questoes} ({len(disciplina['topicos'])} tópicos)")
    if st.button("Confirmar e salvar", type="primary"):
        if chamarApi("POST", f"{apiUrl}/edital/confirmar", usuarioId, json=edital):
            limparFluxo()
            st.success("Edital salvo.")
            st.rerun()
    st.caption("Algo errado? Corrija abaixo em 'Cadastrar ou corrigir'.")


def formularioManual(apiUrl: str, usuarioId: str) -> None:
    rascunho = (st.session_state.get("rascunhoEdital") or {}).get("edital") or {}
    with st.expander("Cadastrar ou corrigir", expanded=False):
        with st.form("editalManual"):
            banca = st.text_input("Banca", value=rascunho.get("banca", ""))
            cargo = st.text_input("Cargo", value=rascunho.get("cargo", ""))
            dataTexto = rascunho.get("dataProva")
            dataProva = st.date_input("Data da prova", value=date.fromisoformat(dataTexto) if dataTexto else None)
            texto = st.text_area(
                "Disciplinas (uma por linha: Nome (questões): tópico 1; tópico 2)",
                value=formatarDisciplinas(rascunho.get("disciplinas", [])),
                height=200,
            )
            enviar = st.form_submit_button("Salvar")
        if enviar:
            corpo = {
                "banca": banca,
                "cargo": cargo,
                "dataProva": dataProva.isoformat() if dataProva else None,
                "disciplinas": texto,
            }
            if chamarApi("POST", f"{apiUrl}/edital/manual", usuarioId, json=corpo):
                limparFluxo()
                st.success("Edital salvo.")
                st.rerun()


def mostrarEdital(apiUrl: str, usuarioId: str) -> None:
    st.subheader("Meu edital")
    mostrarAtual(apiUrl, usuarioId)
    lerPdf(apiUrl, usuarioId)
    escolherCargo(apiUrl, usuarioId)
    revisarRascunho(apiUrl, usuarioId)
    formularioManual(apiUrl, usuarioId)
