"""Interface web (Streamlit) da consulta meteorológica."""
import pandas as pd
import plotly.express as px
import streamlit as st

import api_clima as api

st.set_page_config(page_title="Clima", page_icon="🌦️", layout="wide")


def obter_chave():
    """Chave do Streamlit Secrets (local: .streamlit/secrets.toml; nuvem: painel
    Secrets). Se não houver, tenta a variável de ambiente."""
    try:
        return st.secrets["OPENWEATHER_API_KEY"]
    except Exception:
        return api.obter_chave_api()


# Cache de 10 min: repetir a cidade não gasta nova requisição.
# Erros (ErroConsulta) não são guardados no cache.
@st.cache_data(ttl=600, show_spinner=False)
def consultar_cidade(cidade):
    chave = obter_chave()
    local = api.buscar_coordenadas(cidade, chave)
    atual = api.buscar_clima_atual(local, chave)
    previsao = api.buscar_previsao(local, chave)
    return local, atual, previsao


def mostrar_clima_atual(local, atual):
    st.subheader(f"{local['nome']}, {local['pais']}")
    col_icone, col_temp = st.columns([1, 3], vertical_alignment="center")
    col_icone.image(api.URL_ICONE.format(atual["icone"]), width=110)
    col_temp.markdown(f"## {atual['temperatura']:.1f} °C")
    col_temp.write(atual["descricao"])

    # 4 indicadores (em telas pequenas as colunas empilham)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sensação térmica", f"{atual['sensacao']:.1f} °C")
    c2.metric("Umidade", f"{atual['umidade']} %")
    c3.metric("Vento", f"{atual['vento_kmh']:.1f} km/h")
    c4.metric("Pressão", f"{atual['pressao']} hPa")


def mostrar_previsao(local, previsao):
    st.subheader("Previsão para os próximos dias")
    dias = api.resumir_por_dia(previsao)
    hoje = previsao[0]["momento"].date()

    colunas = st.columns(len(dias))
    for coluna, (dia, v) in zip(colunas, dias.items()):
        with coluna.container(border=True):
            st.markdown(f"**{api.rotulo_dia(dia, hoje)}**")
            st.image(api.URL_ICONE.format(v["icone"]), width=70)
            st.caption(v["descricao"])
            st.write(f"{v['min']:.0f}° / {v['max']:.0f}°")

    df = pd.DataFrame({
        "Momento": [i["momento"].replace(tzinfo=None) for i in previsao],
        "Temperatura (°C)": [i["temperatura"] for i in previsao],
    })
    fig = px.line(df, x="Momento", y="Temperatura (°C)", markers=True,
                  title=f"Variação prevista de temperatura — {local['nome']}")
    st.plotly_chart(fig, width="stretch")


def main():
    st.title("🌦️ Consulta de clima")
    cidade = st.text_input("Digite o nome de uma cidade", placeholder="Ex.: Recife")
    if not cidade.strip():
        st.info("Informe uma cidade para ver as condições atuais e a previsão.")
        return
    try:
        with st.spinner("Consultando a OpenWeather..."):
            local, atual, previsao = consultar_cidade(cidade.strip())
        mostrar_clima_atual(local, atual)
        mostrar_previsao(local, previsao)
    except api.ErroConsulta as erro:
        st.error(str(erro))
    st.caption("Fonte: OpenWeather")


main()