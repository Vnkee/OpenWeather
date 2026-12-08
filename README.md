# 🌦️ Consulta de clima

Aplicação web em Python + Streamlit que consulta a API OpenWeather e mostra as condições meteorológicas de uma cidade: clima atual, indicadores e previsão para os próximos dias, com gráfico de temperatura.

🔗 Aplicação publicada: https://openweather1.streamlit.app/

## Funcionalidades

- Pesquisa por cidade, com seletor Brasil (padrão) ou Mundo todo.
- Condições climáticas: ícone, descrição do clima (ex.: "Chuva leve"), temperatura atual em °C e sensação térmica.
- Indicadores meteorológicos: umidade relativa, velocidade do vento (km/h) e pressão atmosférica (hPa).
- Previsão dos próximos dias: um cartão por dia com ícone, descrição, temperatura máxima e mínima.
- Gráfico de linhas da variação prevista de temperatura (máxima, média e mínima por dia), com botões para ligar e desligar cada linha, e detalhe hora a hora de um dia escolhido.
- Tratamento de erros: cidade não encontrada, falha de conexão, tempo esgotado, chave inválida, limite de requisições e resposta inválida.
- Interface responsiva:*os cartões usam colunas que empilham em telas pequenas.

#Endpoints utilizados

| Endpoint | Função |
|----------|--------|
| `GET https://api.openweathermap.org/geo/1.0/direct` | Geocodificação: converte o nome da cidade em latitude e longitude |
| `GET https://api.openweathermap.org/data/2.5/weather` | Clima atual |
| `GET https://api.openweathermap.org/data/2.5/forecast` | Previsão de 5 dias, em blocos de 3 horas |

**Parâmetros:**

| Parâmetro | Uso |
|-----------|-----|
| `q` | Cidade (no modo Brasil, o código acrescenta `,BR`, como em `Recife,BR`) |
| `lat`, `lon` | Coordenadas obtidas na geocodificação |
| `appid` | Chave da API |
| `units=metric` | Temperatura em °C e vento em m/s |
| `lang=pt_br` | Descrição do clima em português |

Ícones: `https://openweathermap.org/img/wn/{código}@2x.png`

Documentação: <https://openweathermap.org/api>

Como funciona

1. O usuário digita a cidade e escolhe a abrangência da busca.
2. `buscar_coordenadas` consulta a Geocoding API. Lista vazia significa "cidade não encontrada".
3. Com as coordenadas, `buscar_clima_atual` e `buscar_previsao` fazem as demais requisições.
4. Todas as chamadas passam por `requisitar_json`, que faz o GET, verifica o status HTTP (401, 429 e outros), converte a resposta em JSON e traduz cada falha em uma mensagem clara (`ErroConsulta`).
5. As funções extraem do JSON só os campos usados: `main.temp`, `main.feels_like`, `main.humidity`, `main.pressure`, `wind.speed` (convertido de m/s para km/h) e `weather[0].description` e `icon`.
6. Na previsão, o horário (`dt`, em UTC) é convertido para o fuso da cidade usando `city.timezone`. `resumir_por_dia` agrupa os blocos de 3 horas por dia e calcula máxima, mínima e média.
7. O Streamlit exibe cartões e gráficos Plotly. As consultas ficam em cache por 10 minutos (`st.cache_data`) para não repetir requisições.

## Estrutura do projeto

```
├── app_clima.py                     # Interface Streamlit
├── api_clima.py                     # Requisições à OpenWeather e tratamento do JSON
├── requirements.txt                 # Dependências
├── .gitignore                       # Impede o envio da chave ao GitHub
└── .streamlit/
    └── secrets.toml.example         # Modelo do arquivo de chave
```

A lógica de dados (`api_clima.py`) é independente da interface.

## Chave da API (segurança)

A chave **não fica no código nem no GitHub**.

- **Local:** copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e coloque a chave. O arquivo está no `.gitignore`.
  ```toml
  OPENWEATHER_API_KEY = "sua_chave"
  ```
- **Streamlit Community Cloud:** cole a mesma linha em *Settings → Secrets* do app.
- Alternativa: variável de ambiente `OPENWEATHER_API_KEY`.

## Como executar localmente

Requisitos: Python 3.9 ou superior.

```bash
pip install -r requirements.txt
streamlit run app_clima.py
```

O app abre em `http://localhost:8501`. Se o comando `streamlit` não for reconhecido, use `python -m streamlit run app_clima.py`.

## Tecnologias

Python · Streamlit · Requests · Plotly

## Observações

- A previsão tem intervalos de 3 horas. Máxima, mínima e média do dia são calculadas a partir desses valores, e não de medições contínuas.
- O primeiro dia ("Hoje") pode ter menos pontos, porque a previsão começa no próximo bloco de 3 horas.
- Cidades com o mesmo nome dentro do Brasil retornam o resultado mais relevante da API. O estado aparece no título para conferência.
- No plano gratuito há limite de requisições, e o cache reduz o consumo.

## Fonte

Dados: [OpenWeather](https://openweathermap.org)
