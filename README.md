# Identificação de Topologias em Redes de Distribuição Ativas com Perda Regional de Medições

Repositório de Iniciação Científica em **Sistemas Elétricos de Potência**, dedicado ao estudo controlado do impacto de **perdas regionais (contíguas) de telemedição** na identificação de topologia de redes de distribuição ativas com geração distribuída (GD) fotovoltaica.

---

## Pergunta de pesquisa e hipótese

> **Pergunta:** Para uma mesma quantidade de medidores indisponíveis, quanto a perda regional (em bloco contíguo) altera o desempenho de um classificador tabular (**XGBoost**) e de uma rede neural em grafos (**GNN**) em comparação à perda dispersa, e como esse efeito varia com a geração fotovoltaica?

**Hipótese:** A perda regional prejudica sobretudo as manobras cuja diferença de tensão se concentra na região sem telemedição. A comparação também admite que, em catálogo fechado de 33 barras, o XGBoost iguale ou supere a GNN; o mapeamento dos erros no unifilar permite interpretar eletricamente qualquer um desses resultados.

---

## Resumo do protocolo experimental

| Dimensão | Especificação de partida |
| :--- | :--- |
| **Sistema-teste** | Alimentador de 33 barras de Baran e Wu (`case33bw` no `pandapower`), equilibrado e em regime permanente |
| **Classes (saída)** | Catálogo fechado de **12 configurações radiais** (`classes 0 a 11`), incluindo a nominal e pares que diferem por 1 troca de ramos |
| **Medições (entrada)** | Fotografia única (*snapshot*) das 32 barras de carga: tensão `V` (p.u.), injeções líquidas `P` (kW) e `Q` (kvar) + indicador binário `mask ∈ {0, 1}` |
| **Estados de chave na entrada** | **Nenhum** — o XGBoost recebe 128 colunas (`32 × 4`) e a GNN utiliza sempre o mesmo grafo fixo das 37 linhas físicas candidatas |
| **Geração solar (GD FV)** | `0%`, `20%` e `40%` da demanda ativa de pico de referência |
| **Perfis e partições** | `240` perfis-base independentes (`144` treino / `48` validação / `48` teste) × `12` classes × `3` níveis de GD = `8.640` casos antes das máscaras |
| **Perda de telemedição** | Pareada (mesmo perfil, classe, GD e ruído): controle (`0%`) vs. `6` (`18,75%`) ou `13` (`40,625%`) medidores completos em padrão **disperso** ou **regional contíguo** |
| **Ruído gaussiano** | Média zero, `σ_V = 0,002 p.u.` em tensão e `1%` da escala nominal positiva nos canais de potência |
| **Métricas** | **F1 macro** (principal), acurácia e penalidade regional `ΔF1 = (F1_dispersa - F1_regional) × 100` (em p.p.) com IC 95% via *bootstrap* pareado por perfil |

Os detalhes completos e o quadro comparativo da literatura estão em [docs/protocolo_semana1.md](docs/protocolo_semana1.md), e todos os parâmetros e sementes fixas em [configs/experiment.yaml](configs/experiment.yaml).

---

## Estrutura do repositório

```text
network-topology/
├── configs/
│   └── experiment.yaml                      # Parâmetros do experimento, métricas e sementes fixas
├── docs/
│   ├── protocolo_semana1.md                 # Protocolo experimental e revisão comparativa [1–4]
│   ├── validacao_nominal_semana2.md         # Validação do caso-base, balanço energético e índices
│   ├── unifilar_33barras_semana1.drawio     # Unifilares (3 abas: configs A/B, padrões de perda, base 33B)
│   └── exemplo_tabela_xgboost_semana1.csv   # Exemplo no formato de entrada do XGBoost (128 features)
├── src/
│   ├── validate_nominal.py                  # Fluxo de potência nominal, balanço e validação radial (Sem. 2)
│   └── plot_unifilar.py                     # Plotagem planar reutilizável do unifilar 33B (Sem. 2+)
├── notebooks/                               # Análises exploratórias e figuras
├── data/                                    # Bases simuladas localmente (não versionadas)
├── results/
│   ├── nominal_balanco.csv                  # Tabela de balanço de potência do caso-base
│   ├── nominal_barras.csv                   # Tensões e injeções líquidas por barra (artigo <-> pandapower)
│   └── nominal_correspondencia_ramos.csv    # Correspondência dos 37 ramos e 5 chaves de interligação
├── requirements.txt                         # Versões congeladas do ambiente Python
└── README.md
```

---

## Ambiente Python e reprodutibilidade

Ambiente de referência: **Python 3.11.18** (`pandapower 3.5.6`, `xgboost 3.2.0`, `torch 2.15.0+cpu`, `torch-geometric 2.8.1`).

```bash
# 1. Clonar o repositório
git clone https://github.com/henriquecfg/network-topology.git
cd network-topology

# 2. Criar ambiente isolado com Python 3.11 (usando uv)
uv venv --python 3.11 .venv
source .venv/bin/activate

# 3. Instalar dependências congeladas
uv pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
```

Alternativamente, com `venv` + `pip`:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
```

---

## Andamento (12 semanas)

- [x] **Semana 1:** Delimitação da pergunta, quadro comparativo `[1–4]`, diagrama unifilar de exemplo, estrutura Git e protocolo inicial.
- [x] **Semana 2:** Validação do alimentador nominal `case33bw` no `pandapower`, balanço de potência (`< 10⁻⁶ kW`), radialidade e unifilar.
- [ ] **Semana 3:** Construção e validação do catálogo fechado de 12 topologias radiais.
- [ ] **Semana 4:** Assinatura elétrica (`|ΔV| / σ_V`) e piloto inicial com XGBoost.
- [ ] **Semana 5:** Geração da base elétrica pareada (perfis separados por origem em treino/validação/teste).
- [ ] **Semana 6:** Aplicação de ruído e gerador pareado de perdas dispersas vs. regionais.
- [ ] **Semana 7:** Classificador tabular (XGBoost) e controle negativo apenas com máscaras.
- [ ] **Semana 8:** Implementação da GNN (PyTorch Geometric) com grafo fixo de ramos candidatos.
- [ ] **Semana 9:** Seleção de hiperparâmetros na validação, 3 sementes da GNN e controle de permutação de arestas.
- [ ] **Semana 10:** Avaliação final no conjunto de teste reservado e intervalos de confiança (*bootstrap* pareado).
- [ ] **Semana 11:** Análise elétrica das confusões no unifilar e relação com fluxo reverso da GD.
- [ ] **Semana 12:** Manuscrito final (LaTeX IEEE/SBA) e verificação completa de reprodutibilidade.

---

## Referências principais

1. G. N. Nabeyama, E. N. Asada e M. Matrakas. *Identificação de topologia de sistemas de distribuição de energia elétrica por métodos de aprendizagem inteligentes*. SBSE, 2020.
2. G. N. D. Nabeyama. *Identificação de topologia de sistemas de distribuição de energia elétrica por método de aprendizagem de inteligência artificial*. Tese de doutorado, EESC-USP, 2023.
3. S. Zhu, C. Yu, H. Ge e Z. Liu. *Topology identification of active distribution networks considering high penetration of distributed generation and missing measurements*. Journal of Electrical Engineering and Automation, 2026.
4. Y. Liu, S. Zhang, Q. Hu, Z. Qu, X. Zhao e S. Gao. *A Physics-Informed Graph-Masked Autoencoder for Robust Joint Topology–State Estimation in Distribution Systems*. Electronics Letters, 2026. DOI: [10.1049/ell2.70637](https://doi.org/10.1049/ell2.70637).
5. pandapower. *Power System Test Cases — `case33bw` (Baran & Wu 33-bus system)*.
6. G. Cavraro, A. Bernstein, V. Kekatos e Y. Zhang. *Real-Time Identifiability of Power Distribution Network Topologies With Limited Monitoring*. IEEE Control Systems Letters, 2020. DOI: [10.1109/LCSYS.2019.2926101](https://doi.org/10.1109/LCSYS.2019.2926101).
