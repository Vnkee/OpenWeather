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
def consultar_cidade(cidade, pais):
    chave = obter_chave()
    local = api.buscar_coordenadas(cidade, chave, pais)
    atual = api.buscar_clima_atual(local, chave)
    previsao = api.buscar_previsao(local, chave)
    return local, atual, previsao


ALTURA_CARTAO = 210  # mesma altura nos dois cartões de "Condições climáticas"


def mostrar_clima_atual(local, atual):
    # Título com cidade, estado (se a API informar) e país
    partes = [local["nome"], local.get("estado"), local["pais"]]
    st.header(", ".join(p for p in partes if p), anchor=False)

    # ---- Condições climáticas: sensação térmica (esq.) + clima atual (dir.) ----
    st.subheader("Condições climáticas", anchor=False)
    col_clima, col_sensacao = st.columns([2, 1])  # clima à esquerda, sensação à direita

    with col_sensacao.container(border=True, height=ALTURA_CARTAO,
                                vertical_alignment="center"):
        st.metric("🌡️ Sensação térmica", f"{atual['sensacao']:.1f} °C",
                  help="Como a temperatura é percebida pelo corpo.")
        st.caption(f"Temperatura real: {atual['temperatura']:.1f} °C")

    with col_clima.container(border=True, height=ALTURA_CARTAO,
                             vertical_alignment="center"):
        col_icone, col_texto = st.columns([1, 2], vertical_alignment="center")
        col_icone.image(api.URL_ICONE.format(atual["icone"]), width=120)
        col_texto.subheader(atual["descricao"], anchor=False)
        col_texto.header(f"{atual['temperatura']:.1f} °C", anchor=False)

    # ---- Indicadores meteorológicos: 3 cartões (empilham no celular) ----
    st.subheader("Indicadores meteorológicos", anchor=False)
    indicadores = [
        ("💧 Umidade relativa", f"{atual['umidade']} %",
         "Quantidade de vapor d'água no ar."),
        ("💨 Velocidade do vento", f"{atual['vento_kmh']:.1f} km/h",
         "Velocidade média do vento."),
        ("🧭 Pressão atmosférica", f"{atual['pressao']} hPa",
         "Pressão do ar ao nível do local."),
    ]
    for coluna, (rotulo, valor, ajuda) in zip(st.columns(3), indicadores):
        with coluna.container(border=True):
            st.metric(rotulo, valor, help=ajuda)


def mostrar_previsao(local, previsao):
    st.subheader("📅 Previsão para os próximos dias", anchor=False)
    dias = api.resumir_por_dia(previsao)
    hoje = previsao[0]["momento"].date()

    colunas = st.columns(len(dias))
    for coluna, (dia, v) in zip(colunas, dias.items()):
        with coluna.container(border=True):
            st.markdown(f"**{api.rotulo_dia(dia, hoje)}**")
            st.image(api.URL_ICONE.format(v["icone"]), width=70)
            st.caption(v["descricao"])
            # Máxima e mínima do dia (menor e maior entre os blocos de 3h)
            # :red[...] e :blue[...] colorem o texto; ▲/▼ são texto, então também ganham cor
            st.markdown(f":red[▲ Máx **{v['max']:.0f}°C**]")
            st.markdown(f":blue[▼ Mín **{v['min']:.0f}°C**]")

    df = pd.DataFrame({
        "Momento": [i["momento"].replace(tzinfo=None) for i in previsao],
        "Temperatura (°C)": [i["temperatura"] for i in previsao],
    })
    fig = px.line(df, x="Momento", y="Temperatura (°C)", markers=True,
                  title=f"Variação prevista de temperatura — {local['nome']}")
    fig.update_xaxes(tickformat="%d/%m\n%Hh")  # datas no padrão brasileiro
    st.plotly_chart(fig, width="stretch")


def main():
    st.title("🌦️ Consulta de clima")
    col_busca, col_pais = st.columns([3, 2], vertical_alignment="bottom")
    cidade = col_busca.text_input("Digite o nome de uma cidade", placeholder="Ex.: Recife")
    escolha = col_pais.radio("Buscar em", ["Brasil", "Mundo todo"], horizontal=True)
    pais = "BR" if escolha == "Brasil" else None

    if not cidade.strip():
        st.info("Informe uma cidade para ver as condições atuais e a previsão.")
        return
    try:
        with st.spinner("Consultando a OpenWeather..."):
            local, atual, previsao = consultar_cidade(cidade.strip(), pais)
        mostrar_clima_atual(local, atual)
        mostrar_previsao(local, previsao)
    except api.ErroConsulta as erro:
        st.error(str(erro))
    st.caption("Fonte: OpenWeather")


main()