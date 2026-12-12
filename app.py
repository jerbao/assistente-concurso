import os
import uuid

import requests
import streamlit as st

from ui_edital import mostrarEdital

API_URL = os.getenv("API_URL") or "http://localhost:8000"

st.set_page_config(page_title="Assistente de Concurso", layout="wide")
st.title("Assistente de Concurso")

if "conversaId" not in st.session_state:
    st.session_state.conversaId = str(uuid.uuid4())
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []
if "aprovacaoPendente" not in st.session_state:
    st.session_state.aprovacaoPendente = None

with st.sidebar:
    usuarioId = st.text_input("Usuário", value="estudante1")
    mostrarEdital(API_URL, usuarioId)
    st.divider()
    st.subheader("Material de estudo")
    arquivoPdf = st.file_uploader("Enviar PDF", type=["pdf"], key="pdfMaterial")
    if st.button("Enviar material") and arquivoPdf is not None:
        respostaEnvio = requests.post(
            f"{API_URL}/material",
            headers={"X-Usuario": usuarioId},
            files={"arquivo": (arquivoPdf.name, arquivoPdf.getvalue(), "application/pdf")},
            data={"tipo": "material"},
            timeout=120,
        )
        if respostaEnvio.ok:
            st.success("Arquivo enviado com sucesso.")
        else:
            st.error(f"Erro ao enviar arquivo: {respostaEnvio.text}")
    if st.button("Nova conversa"):
        st.session_state.conversaId = str(uuid.uuid4())
        st.session_state.mensagens = []
        st.session_state.aprovacaoPendente = None
        st.rerun()

for item in st.session_state.mensagens:
    with st.chat_message(item["papel"]):
        st.write(item["texto"])
        if item.get("ferramentas"):
            st.caption(f"Ferramentas: {', '.join(item['ferramentas'])}")
        if item.get("agentes"):
            st.caption(f"Agentes: {', '.join(item['agentes'])}")

if st.session_state.aprovacaoPendente is not None:
    st.warning(f"Aprovação pendente: {st.session_state.aprovacaoPendente}")
    colunaAprovar, colunaRecusar = st.columns(2)
    if colunaAprovar.button("Aprovar"):
        respostaApi = requests.post(
            f"{API_URL}/aprovar",
            headers={"X-Usuario": usuarioId},
            json={"conversaId": st.session_state.conversaId, "aprovado": True},
            timeout=30,
        )
        dados = respostaApi.json()
        st.session_state.aprovacaoPendente = dados.get("aprovacaoPendente")
        st.session_state.mensagens.append(
            {
                "papel": "assistant",
                "texto": dados.get("texto", ""),
                "ferramentas": dados.get("ferramentas", []),
                "agentes": dados.get("agentes", []),
            }
        )
        st.rerun()
    if colunaRecusar.button("Recusar"):
        respostaApi = requests.post(
            f"{API_URL}/aprovar",
            headers={"X-Usuario": usuarioId},
            json={"conversaId": st.session_state.conversaId, "aprovado": False},
            timeout=30,
        )
        dados = respostaApi.json()
        st.session_state.aprovacaoPendente = dados.get("aprovacaoPendente")
        st.session_state.mensagens.append(
            {
                "papel": "assistant",
                "texto": dados.get("texto", ""),
                "ferramentas": dados.get("ferramentas", []),
                "agentes": dados.get("agentes", []),
            }
        )
        st.rerun()

entradaUsuario = st.chat_input("Digite sua mensagem")
if entradaUsuario:
    st.session_state.mensagens.append({"papel": "user", "texto": entradaUsuario})
    respostaApi = requests.post(
        f"{API_URL}/chat",
        headers={"X-Usuario": usuarioId},
        json={"conversaId": st.session_state.conversaId, "mensagem": entradaUsuario},
        timeout=30,
    )
    dados = respostaApi.json()
    st.session_state.aprovacaoPendente = dados.get("aprovacaoPendente")
    st.session_state.mensagens.append(
        {
            "papel": "assistant",
            "texto": dados.get("texto", ""),
            "ferramentas": dados.get("ferramentas", []),
            "agentes": dados.get("agentes", []),
        }
    )
    st.rerun()
