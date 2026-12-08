"""Camada de dados: consulta a API OpenWeather e trata o JSON.
Não depende de interface (Streamlit/matplotlib)."""
import os
from datetime import datetime, timedelta, timezone

import requests

URL_GEOCODIFICACAO = "https://api.openweathermap.org/geo/1.0/direct"
URL_CLIMA_ATUAL = "https://api.openweathermap.org/data/2.5/weather"
URL_PREVISAO = "https://api.openweathermap.org/data/2.5/forecast"
URL_ICONE = "https://openweathermap.org/img/wn/{}@2x.png"
DIAS_SEMANA = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


class ErroConsulta(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


def obter_chave_api():
    """Lê a chave da variável de ambiente (nunca fica escrita no código)."""
    chave = os.environ.get("OPENWEATHER_API_KEY")
    if not chave:
        raise ErroConsulta("Chave da API não encontrada. Defina OPENWEATHER_API_KEY.")
    return chave


def requisitar_json(url, parametros):
    """Faz um GET e devolve o JSON, traduzindo cada falha em mensagem clara."""
    try:
        resposta = requests.get(url, params=parametros, timeout=15)
    except requests.exceptions.Timeout:
        raise ErroConsulta("A API demorou demais para responder.")
    except requests.exceptions.ConnectionError:
        raise ErroConsulta("Falha de conexão. Verifique a internet.")
    except requests.exceptions.RequestException:
        raise ErroConsulta("Erro ao fazer a requisição.")

    if resposta.status_code == 401:
        raise ErroConsulta("Chave da API inválida ou ainda não ativada "
                           "(chaves novas podem levar um tempo para funcionar).")
    if resposta.status_code == 429:
        raise ErroConsulta("Limite de requisições da API atingido. Tente mais tarde.")
    if resposta.status_code != 200:
        raise ErroConsulta(f"A API retornou o erro {resposta.status_code}.")
    try:
        return resposta.json()
    except ValueError:
        raise ErroConsulta("A API retornou uma resposta inválida.")


def buscar_coordenadas(cidade, chave, pais="BR"):
    """Converte o nome da cidade em latitude/longitude (Geocoding API).
    pais="BR" restringe a busca ao Brasil (a API aceita 'cidade,BR');
    pais=None busca no mundo todo. Se o usuário já digitou uma vírgula
    (ex.: 'Lisboa,PT'), o texto é respeitado como foi escrito."""
    consulta = f"{cidade},{pais}" if pais and "," not in cidade else cidade
    dados = requisitar_json(URL_GEOCODIFICACAO, {"q": consulta, "limit": 1, "appid": chave})
    if not dados:  # lista vazia = cidade não encontrada
        onde = " no Brasil" if pais else ""
        raise ErroConsulta(f"Cidade “{cidade}” não encontrada{onde}.")
    local = dados[0]
    try:
        return {"nome": local["name"], "pais": local["country"],
                "estado": local.get("state"),  # pode não vir; por isso .get
                "lat": local["lat"], "lon": local["lon"]}
    except (KeyError, TypeError):
        raise ErroConsulta("A API retornou uma resposta inválida.")


def buscar_clima_atual(local, chave):
    """Devolve só os campos usados, já em unidades legíveis."""
    parametros = {"lat": local["lat"], "lon": local["lon"], "appid": chave,
                  "units": "metric", "lang": "pt_br"}  # metric = °C e m/s
    dados = requisitar_json(URL_CLIMA_ATUAL, parametros)
    try:
        return {
            "temperatura": dados["main"]["temp"],
            "sensacao": dados["main"]["feels_like"],
            "umidade": dados["main"]["humidity"],
            "pressao": dados["main"]["pressure"],
            "vento_kmh": dados["wind"]["speed"] * 3.6,  # m/s -> km/h
            "descricao": dados["weather"][0]["description"].capitalize(),
            "icone": dados["weather"][0]["icon"],
        }
    except (KeyError, IndexError, TypeError):
        raise ErroConsulta("A API retornou uma resposta inválida.")


def buscar_previsao(local, chave):
    """Previsão de 5 dias em blocos de 3 horas, no horário local da cidade."""
    parametros = {"lat": local["lat"], "lon": local["lon"], "appid": chave,
                  "units": "metric", "lang": "pt_br"}
    dados = requisitar_json(URL_PREVISAO, parametros)
    try:
        # 'timezone' = deslocamento da cidade em relação ao UTC, em segundos
        fuso = timezone(timedelta(seconds=dados["city"]["timezone"]))
        previsao = [{
            "momento": datetime.fromtimestamp(item["dt"], tz=fuso),
            "temperatura": item["main"]["temp"],
            "descricao": item["weather"][0]["description"].capitalize(),
            "icone": item["weather"][0]["icon"],
        } for item in dados["list"]]
    except (KeyError, IndexError, TypeError):
        raise ErroConsulta("A API retornou uma resposta inválida.")
    if not previsao:
        raise ErroConsulta("A API não retornou dados de previsão.")
    return previsao


def resumir_por_dia(previsao):
    """Agrupa os blocos de 3h por dia: {data: {min, max, media, icone, descricao}}.
    O ícone do dia é o do bloco mais próximo do meio-dia."""
    dias = {}
    for item in previsao:
        dia = item["momento"].date()
        temp = item["temperatura"]
        distancia = abs(item["momento"].hour - 12)
        if dia not in dias:
            dias[dia] = {"min": temp, "max": temp, "soma": temp, "n": 1, "dist": distancia,
                         "icone": item["icone"], "descricao": item["descricao"]}
            continue
        d = dias[dia]
        d["min"], d["max"] = min(d["min"], temp), max(d["max"], temp)
        d["soma"] += temp
        d["n"] += 1
        if distancia < d["dist"]:
            d["dist"], d["icone"], d["descricao"] = distancia, item["icone"], item["descricao"]
    for d in dias.values():
        d["media"] = d["soma"] / d["n"]  # média dos blocos de 3h previstos no dia
    return dias


def rotulo_dia(dia, hoje):
    """date -> 'Hoje' ou 'qui 11/12'."""
    if dia == hoje:
        return "Hoje"
    return f"{DIAS_SEMANA[dia.weekday()]} {dia:%d/%m}"


def emoji_clima(icone):
    """O código do ícone ('10d') começa com 2 dígitos que indicam a condição."""
    emojis = {"01": "☀️", "02": "🌤️", "03": "⛅", "04": "☁️", "09": "🌧️",
              "10": "🌦️", "11": "⛈️", "13": "❄️", "50": "🌫️"}
    return emojis.get(icone[:2], "🌡️")