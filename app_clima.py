"""Interface web (Streamlit) da consulta meteorológica."""
import html

import plotly.graph_objects as go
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


ALTURA_CARTAO = 190  # mesma altura nos dois cartões de "Condições climáticas"


def mostrar_clima_atual(local, atual):
    # Título com cidade, estado (se a API informar) e país
    partes = [local["nome"], local.get("estado"), local["pais"]]
    st.header(", ".join(p for p in partes if p), anchor=False)

    # ---- Condições climáticas: dois cartões iguais, conteúdo centralizado ----
    st.subheader("Condições climáticas", anchor=False)
    col_clima, col_sensacao = st.columns(2)

    with col_clima.container(border=True, height=ALTURA_CARTAO, vertical_alignment="center"):
        # HTML/flexbox: ícone e texto lado a lado, juntos e centralizados no cartão.
        # html.escape evita que texto vindo da API seja interpretado como HTML.
        icone = api.URL_ICONE.format(atual["icone"])
        descricao = html.escape(atual["descricao"])
        st.markdown(
            '<div style="display:flex;align-items:center;justify-content:center;'
            'gap:1.2rem;flex-wrap:wrap">'
            f'<img src="{icone}" width="130" alt="{descricao}">'
            f'<div><div style="font-size:1.6rem;font-weight:600">{descricao}</div>'
            f'<div style="font-size:3.2rem;font-weight:700;line-height:1.15">'
            f'{atual["temperatura"]:.1f} °C</div></div></div>',
            unsafe_allow_html=True)

    with col_sensacao.container(border=True, height=ALTURA_CARTAO, vertical_alignment="center"):
        st.markdown(
            '<div style="text-align:center">'
            '<div style="opacity:.75">🌡️ Sensação térmica</div>'
            f'<div style="font-size:3.2rem;font-weight:700;line-height:1.15">'
            f'{atual["sensacao"]:.1f} °C</div>'
            f'<div style="opacity:.6;font-size:.9rem">Temperatura real: '
            f'{atual["temperatura"]:.1f} °C</div></div>',
            unsafe_allow_html=True)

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


def grafico_dia(blocos):
    """Gráfico de linha de um dia: temperatura prevista a cada 3 horas,
    com o ícone do clima acima de cada ponto e o valor escrito no ponto."""
    horas = [f"{b['momento'].hour:02d}h" for b in blocos]
    temps = [b["temperatura"] for b in blocos]
    t_min, t_max = min(temps), max(temps)
    margem = max(1.5, (t_max - t_min) * 0.5)  # folga para os rótulos e os ícones

    fig = go.Figure(go.Scatter(
        x=horas, y=temps, mode="lines+markers+text",
        text=[f"{t:.0f}°" for t in temps], textposition="top center",
        textfont=dict(size=15),
        line=dict(shape="spline", color="#f28c28", width=3),
        marker=dict(size=8, color="#f28c28"),
        hovertemplate="%{x}: %{y:.1f} °C<extra></extra>"))
    # Ícone de cada horário, em uma faixa acima da linha
    for hora, bloco in zip(horas, blocos):
        fig.add_annotation(x=hora, y=t_max + margem * 1.25, text=api.emoji_clima(bloco["icone"]),
                           showarrow=False, font=dict(size=26))
    fig.update_yaxes(visible=False, range=[t_min - margem * 0.7, t_max + margem * 1.8])
    fig.update_xaxes(side="top", showgrid=False, fixedrange=True)  # horários no topo
    fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), dragmode=False)
    return fig


# Linhas do gráfico de previsão: rótulo -> (campo em resumir_por_dia, cor, posição do valor)
LINHAS = {
    "Máxima": ("max", "#e5484d", "top center"),
    "Média": ("media", "#f28c28", "top center"),
    "Mínima": ("min", "#3b82f6", "bottom center"),
}


def grafico_dias(dias, hoje, escolhidas):
    """Gráfico único: uma linha por tipo de temperatura (máx., média, mín.),
    com os dias no eixo X e o ícone do clima de cada dia no topo."""
    rotulos = [api.rotulo_dia(d, hoje) for d in dias]
    fig = go.Figure()
    for nome in escolhidas:
        campo, cor, posicao = LINHAS[nome]
        valores = [v[campo] for v in dias.values()]
        fig.add_trace(go.Scatter(
            x=rotulos, y=valores, name=nome, mode="lines+markers+text",
            text=[f"{t:.0f}°" for t in valores], textposition=posicao,
            textfont=dict(size=14, color=cor),
            line=dict(shape="spline", color=cor, width=3), marker=dict(size=8, color=cor),
            hovertemplate=f"{nome}: " + "%{y:.1f} °C<extra></extra>"))

    todos = [v[LINHAS[n][0]] for n in escolhidas for v in dias.values()]
    t_min, t_max = min(todos), max(todos)
    margem = max(1.5, (t_max - t_min) * 0.35)  # folga para os rótulos e os ícones
    for rotulo, v in zip(rotulos, dias.values()):  # ícone de cada dia, acima das linhas
        fig.add_annotation(x=rotulo, y=t_max + margem * 1.5, text=api.emoji_clima(v["icone"]),
                           showarrow=False, font=dict(size=26))
    fig.update_yaxes(visible=False, range=[t_min - margem, t_max + margem * 2.1])
    fig.update_xaxes(side="top", showgrid=False, fixedrange=True)  # dias no topo
    fig.update_layout(height=440, margin=dict(l=10, r=10, t=40, b=10), dragmode=False,
                      legend=dict(orientation="h", y=-0.02, x=0.5, xanchor="center"))
    return fig


def mostrar_previsao(local, previsao):
    st.subheader("📅 Previsão para os próximos dias", anchor=False)
    dias = api.resumir_por_dia(previsao)
    hoje = previsao[0]["momento"].date()

    # Cartões: um por dia, com ícone, descrição, máxima e mínima
    for coluna, (dia, v) in zip(st.columns(len(dias)), dias.items()):
        with coluna.container(border=True):
            st.markdown(f"**{api.rotulo_dia(dia, hoje)}**")
            st.image(api.URL_ICONE.format(v["icone"]), width=70)
            st.caption(v["descricao"])
            # :red[...] e :blue[...] colorem o texto; ▲/▼ são texto, então também ganham cor
            st.markdown(f":red[▲ Máx **{v['max']:.0f}°C**]")
            st.markdown(f":blue[▼ Mín **{v['min']:.0f}°C**]")

    # Gráfico único de temperatura: o usuário escolhe quais linhas ver
    st.subheader(f"Variação prevista de temperatura — {local['nome']}", anchor=False)
    escolhidas = st.pills("Linhas do gráfico", list(LINHAS), selection_mode="multi",
                          default=list(LINHAS))
    if escolhidas:
        st.plotly_chart(grafico_dias(dias, hoje, escolhidas), width="stretch",
                        config={"displayModeBar": False})
    else:
        st.info("Selecione ao menos uma linha para ver o gráfico.")
    st.caption("Máxima, mínima e média calculadas a partir das previsões de 3 em 3 horas de cada dia.")

    # Detalhe opcional: temperatura hora a hora de um dia escolhido
    with st.expander("🕒 Ver temperatura hora a hora"):
        rotulos = {api.rotulo_dia(d, hoje): d for d in dias}
        escolha = st.selectbox("Dia", list(rotulos))
        blocos = [i for i in previsao if i["momento"].date() == rotulos[escolha]]
        st.plotly_chart(grafico_dia(blocos), width="stretch", config={"displayModeBar": False})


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