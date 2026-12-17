# ⚓ PortFlow Analytics — Eficiência Portuária, Demurrage, Ocupação de Pátio & TOS Digital (ANTAQ)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Vectorized-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.26%2B-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Seaborn](https://img.shields.io/badge/Seaborn-300%20DPI%20Charts-4C72B0?style=for-the-badge)
![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Patio%20Matrix-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-10%2F10%20Passed-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
[![CI Pipeline](https://github.com/wendellbarbosacosta-cmyk/portflow-maritime-ports-projeto/actions/workflows/ci.yml/badge.svg)](https://github.com/wendellbarbosacosta-cmyk/portflow-maritime-ports-projeto/actions/workflows/ci.yml)
![ANTAQ](https://img.shields.io/badge/ANTAQ-Terminais_Marítimos-EAB308?style=for-the-badge)
![PEP 8](https://img.shields.io/badge/Code_Style-PEP_8-10B981?style=for-the-badge)

> **Autor:** Wendell Barbosa Costa  
> **Segmento de Mercado:** Portos, Navegação Marítima & Terminais de Contêineres (Longo Curso, Cabotagem, Reefer & Breakbulk)  
> **Padrão de Engenharia:** Pipeline Python estruturado em PEP 8 com regras de negócio portuárias alinhadas aos indicadores da **ANTAQ**.

---

## 📌 1. Contexto do Problema de Negócio

Operadores portuários brasileiros movimentam bilhões de reais em comércio exterior, mas enfrentam uma compressão severa de margem causada pelo **efeito cascata entre saturação de pátio (> 80%), baixa cadência de guindastes (MPH) e longas filas de navios em fundeio**.

Nesta auditoria executiva de **500 janelas/operações portuárias (`PRT-9501` a `PRT-10000`)**, cobrindo **5.421.709 TEUs/ano** e **R$ 8,28 bilhões** em receita tarifária anual em 5 complexos estratégicos (Santos, Paranaguá, Itapoá/Navegantes, Suape/Pecém e RJ/Vitória), diagnosticamos um **dreno operacional evitável de R$ 421,64 milhões/ano**:

- **Demurrage & Sobrestadia de Navios (R$ 262,32M/ano — 62,2%):** Espera média em fundeio de **25,0 horas** (com **307 operações** acima da zona crítica de 20h) e pontualidade de berço comprimida em **66,2%**.
- **Re-handling Improdutivo de Pilhas (R$ 159,32M/ano — 37,8%):** Com ocupação média de pátio em **79,3%** (**231 operações saturadas acima de 80%**), quase um quarto de todos os movimentos (**24,9%**) são remanejos improdutivos de contêineres.
- **Déficit de Digitalização Operacional:** Apenas **35,8% do volume de TEUs** opera com **TOS Preditivo + Gate OCR & Agendamento Digital**, mantendo a produtividade média em **79,4 MPH** (muito distante da referência classe mundial de **>= 95 MPH**).

---

## 📊 2. KPIs Principais Analisados & Regras de Negócio (ANTAQ)

| KPI Portuário | Baseline Atual | Régua / Limiar de Mercado | Diagnóstico Executivo |
| :--- | :---: | :---: | :--- |
| **Volume Movimentado (TEUs)** | **5.421.709 TEUs** | 500 operações / 5 complexos | Receita Tarifária de **R$ 8,28 Bi/ano** |
| **Produtividade de Berço (MPH)** | **79,4 MPH** | Crítico `< 70` · Classe Mundial `>= 95` | **203 operações** em Gargalo Crítico (`< 70 MPH`) |
| **Espera Média em Fundeio** | **25,0 horas** | Fluido `< 8h` · Crítico `> 20h` | **307 operações** acima de 20h (risco severo de Demurrage) |
| **Ocupação Média de Pátio** | **79,3%** | Alerta `68%–80%` · Saturado `> 80%` | **231 operações** em colapso de pilhas (`> 80%`) |
| **Taxa de Re-handling / Dwell** | **24,9% · 7,8 dias** | Meta Re-handling `< 15%` | Excesso de remanejo trava RTGs e eleva custo unitário |
| **Cobertura TOS + Gate OCR** | **35,8% TEUs** | `165` de `500` operações | Principal alavanca causal de destravamento de berço |
| **Dreno Operacional Evitável** | **R$ 421,64M/ano** | Demurrage + Re-handling | **R$ 262,32M** Demurrage + **R$ 159,32M** Re-handling |

---

## 🔍 3. Storytelling Executivo — Respondendo às 3 Perguntas Críticas

### Pergunta Crítica 1: Quais operações e complexos concentram o gargalo de produtividade e qual o efeito causal do TOS + Gate OCR Digital?
- **Concentração por Tipo de Operação:** **Contêineres Longo Curso (Imp/Exp)** (`197` ops, `3,26M TEUs`) concentra **R$ 289,85M/ano (68,7% do dreno total)** com espera média de **28,3h** e ocupação de **81,1%**. Já **Carga Geral & Projeto (Breakbulk)** apresenta o pior gargalo de produtividade (**55,6 MPH** e apenas **19,0%** de cobertura TOS).
- **Concentração Geográfica:** **Porto de Santos (SP)** (**R$ 151,30M/ano**, espera de **31,4h**, ocupação **84,1%**), **Paranaguá (PR)** (**R$ 103,35M/ano**) e **RJ/Vitória** (**R$ 65,07M/ano**) somam **75,8%** de todo o desperdício nacional — enquanto **Itapoá & Navegantes (SC)** atua como benchmark interno com **89,5 MPH** e **16,6h** de espera.
- **Prova Causal (TOS + Gate OCR):** Operações com **TOS Preditivo + Gate OCR Digital** atingem **99,9 MPH** (padrão Classe Mundial) e **12,9h** de espera em fundeio, contra **68,0 MPH** e **31,8h** nas operações manuais/legadas — um ganho estrutural de **+31,9 MPH** e corte de **-18,9 horas** na fila de atracação.

### Pergunta Crítica 2: Como o dreno se divide entre Demurrage vs. Re-handling e o que acontece quando o pátio rompe 80% de ocupação?
- **Decomposição do Dreno (R$ 421,64M/ano):** **62,2% (R$ 262,32M/ano)** decorrem de **Demurrage e sobrestadia de navios** em fila de fundeio, enquanto **37,8% (R$ 159,32M/ano)** vêm de **re-handling improdutivo** de pilhas no pátio.
- **Efeito Não-Linear do Limiar de 80%:** Nas **231 operações com Pátio Saturado (> 80%)**, a taxa média de re-handling explode para **34,5%** (e a fila em fundeio dispara para **35,4 horas**), contra apenas **8,8%** de re-handling e **8,6 horas** de espera em terminais com **Pátio Fluido (< 68%)** — uma deterioração de **3,9x em remanejos improdutivos** e **4,1x no tempo de fila**.

### Pergunta Crítica 3: Qual o ROI, Payback e ganho de MPH do plano integrado "Terminal Inteligente Completo" no Ano 1?
Combinando as 3 alavancas sobre **421 operações elegíveis**:
1. **TOS Preditivo + Gate OCR & Agendamento Digital** (`R$ 145 mil/op`): **+R$ 108,17M/ano** economizados.
2. **Automação de Guindastes STS/RTG + Otimização de Pilhas** (`R$ 185 mil/op`): **+R$ 80,16M/ano** economizados.
3. **Despacho Antecipado Canal Verde / Porto Sem Papel** (`R$ 72 mil/op`): **+R$ 54,90M/ano** economizados.

- **Resultados Projetados (Ano 1):**
  - Produtividade de Berço: **79,4 → 96,0 MPH (+16,6 MPH — padrão Classe Mundial)**
  - Espera em Fundeio: **25,0h → 13,1h (-11,9h / -47,6%)**
  - Ocupação de Pátio: **79,3% → 66,8%** (eliminação da saturação crônica)
  - Pontualidade de Berço: **66,2% → 77,2% (+11,0 p.p.)**
  - **Economia Total Anual:** **R$ 243,23M/ano** | **Investimento Ano 1:** **R$ 145,63M** | **Ganho Líquido Ano 1:** **+R$ 97,60M** | **Payback:** **7,2 meses** | **ROI Ano 1:** **1,67x**.

---

## 📈 4. Principais Insights Visuais Obtidos

### Dreno Operacional & Espera Ponderada por Complexo Portuário
![Dreno Operacional e Espera por Complexo](./relatorios_portos_maritimo/01_dreno_e_espera_por_complexo_portuario.png)

### Impacto Causal do TOS Preditivo + Gate OCR na Produtividade (MPH)
![Impacto TOS OCR na Produtividade MPH](./relatorios_portos_maritimo/02_impacto_tos_ocr_produtividade_mph.png)

> 📊 **Matriz Interativa de Congestionamento:** Abra [`03_matriz_congestionamento_patio_interativa.html`](./relatorios_portos_maritimo/03_matriz_congestionamento_patio_interativa.html) no navegador para explorar o gráfico Plotly Dark (*Ocupação de Pátio % × Espera em Fundeio h × TEUs*).

Artefatos e base analítica do repositório:

1. **`dataset_portos_maritimo_operacoes.csv`:** Base analítica calibrada com 500 operações (`PRT-9501` a `PRT-10000`) e 19 colunas prontas para consumo em Power BI, Tableau ou Data Warehouse.
2. **`01_dreno_e_espera_por_complexo_portuario.png` (Seaborn 300 DPI):** Ranking horizontal com espera média ponderada por TEUs, expondo Santos (`R$ 151,3M` · `31,4h`) e Paranaguá (`R$ 103,3M` · `26,7h`) frente à fluidez de Itapoá/Navegantes (`16,6h`).
3. **`02_impacto_tos_ocr_produtividade_mph.png` (Seaborn 300 DPI):** Boxplot causal provando o salto de produtividade de `68,0 MPH` para `99,9 MPH` com adoção de TOS + Gate OCR, rompendo a linha Classe Mundial (`95 MPH`).
4. **`03_matriz_congestionamento_patio_interativa.html` (Plotly Dark Interativo):** Dispersão interativa destacando visualmente o quadrante crítico acima de `80%` de ocupação e `20h` de fila em fundeio.

---

## 🚀 5. Próximos Passos (Fase 2 do Projeto)

Para evoluir o **PortFlow Analytics** de um diagnóstico descritivo/prescritivo para uma plataforma operacional em tempo real:

1. **Previsão de ETA de Navios via Dados AIS + Meteorologia Marítima (XGBoost/LightGBM):** Consumir feeds AIS em tempo real e janelas de maré/vento para prever chegadas com 72h de antecedência e realocar janelas de berço dinamicamente.
2. **Otimização Combinatória de Alocação de Berços e Pilhas (Pesquisa Operacional / OR-Tools):** Solver de programação inteira mista (MILP) para minimizar distância de transporte interno (TT) e eliminar re-handlings noturnos em pilhas de exportação.
3. **Integração em Tempo Real com Porto Sem Papel (ANTAQ) e DUIMP (Receita Federal):** Automatizar alertas de retenção documental no dia D-2 para reduzir o Dwell Time em cargas Reefer e Longo Curso abaixo de 4,5 dias.
4. **Telemetria IoT e Manutenção Preditiva em Guindastes STS/RTG:** Monitoramento de vibração e consumo energético de spreaders para eliminar paradas não programadas durante picos de atracação.

---

## ⚙️ 6. Como Executar Localmente

```bash
# 1. Clonar o repositório dedicado
git clone https://github.com/wendellbarbosacosta-cmyk/portflow-maritime-ports-projeto.git
cd portflow-maritime-ports-projeto

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Executar a suíte completa de testes unitários (10 testes ANTAQ/PortFlow)
pytest -v

# 4. Executar o pipeline analítico (gráficos 300 DPI + matriz Plotly HTML)
python pipeline_port_maritime_analytics.py
```

---

## Autor

**Wendell Barbosa**  
Senior Data Analyst & Analytics Engineer  
GitHub: [@wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)

---

## Auditoria e Certificação Técnica (17/12/2026)

- **Vetorização Integral (NumPy / Pandas):** Substituição completa dos loops Python em `gerar_base_portuaria` e `simular_plano_terminal_inteligente` (`itertuples`) por máscaras booleanas e cálculos vetorizados (`np.select`, `np.where`, `np.clip`), com configuração imutável via `@dataclass(frozen=True)` (`PortFlowConfig`).
- **Consistência Ponderada ANTAQ & Preservação da Base:** Carregamento seguro do CSV calibrado via `carregar_ou_gerar_base` sem sobrescrita destrutiva; alinhamento do gráfico `01_dreno_e_espera_por_complexo_portuario.png` à espera média **ponderada por volume de TEUs** (em linha com os KPIs executivos e o storytelling).
- **Qualidade, Visual & CI/CD:** Remoção de deprecations do Seaborn, adição de backend headless `matplotlib.use("Agg")`, proteção UTF-8 em `stdout`, **10 testes unitários** aprovados em **Pytest** e workflow automatizado no **GitHub Actions**.
