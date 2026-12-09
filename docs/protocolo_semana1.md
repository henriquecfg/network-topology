# Protocolo Experimental — Semana 1 (IC)

**Título:** Identificação de topologias em redes de distribuição ativas com perda regional de medições  
**Sistema-teste:** Alimentador radial de 33 barras de Baran e Wu (`case33bw` no `pandapower`)

---

## 1. Pergunta de pesquisa e hipótese

**Pergunta de pesquisa:**  
> Para uma mesma quantidade de medidores indisponíveis, quanto a perda regional (em bloco contíguo) altera o desempenho de dois classificadores de topologia (XGBoost e GNN) em comparação à perda dispersa, e como esse efeito varia com o nível de geração distribuída (GD) fotovoltaica?

**Hipótese:**  
Espera-se que a perda regional penalize sobretudo as manobras cuja diferença de tensão se concentra no trecho sem telemedição, criando ambiguidade elétrica entre configurações próximas. A comparação também admite que, em catálogo fechado de 33 barras, o XGBoost iguale ou supere a GNN; o mapeamento dos erros no unifilar permitirá interpretar qualquer um dos resultados.

---

## 2. Definição do problema, critério de acerto e métricas

* **O que constitui um acerto:** A partir de uma única fotografia instantânea (*snapshot*) das medições disponíveis, o modelo deve classificar corretamente qual das **12 configurações radiais predefinidas** (`classe ∈ {0, 1, ..., 11}`) está ativa na rede naquele instante. Não se trata de estimar os valores elétricos faltantes (estimação de estado), mas de reconhecer a topologia ativa.
* **Informações disponíveis no instante da decisão:**
  * Para cada uma das **32 barras de carga** (barras 2 a 33): módulo de tensão `V` (p.u.), injeção líquida ativa `P` (kW) e reativa `Q` (kvar) — com convenção positiva para injeção na rede — **somente nas barras com medidor ativo**, já contaminadas por ruído gaussiano de média zero (`σ_V = 0,002 p.u.`; `σ_P, σ_Q = 1%` da escala nominal positiva de cada canal).
  * Indicador binário de presença `mask ∈ {0, 1}` por barra (`1` = medidor disponível; `0` = medidor indisponível, com perda simultânea de `V`, `P` e `Q`).
  * Atributos constantes da barra de subestação (barra 1) e, na GNN, o **cadastro fixo das 37 linhas físicas candidatas** (32 ramos nominais + 5 chaves de interligação).
* **Informações indisponíveis (não entram no modelo):** estados operativos das chaves (aberta/fechada), rótulo da classe, medições reais das barras com `mask = 0`, nível nominal de GD ou identificador do perfil-base.
* **Métricas e leitura da penalidade regional:**
  * Métrica principal: **F1 macro** (média dos F1 das 12 classes), acompanhada da **acurácia** (acaso em 12 classes balanceadas ≈ 8,3%).
  * Penalidade regional em pontos percentuais (p.p.), para cada modelo, nível de GD (`0%`, `20%`, `40%`) e taxa de perda (`6` ou `13` de 32 medidores — `18,75%` ou `40,625%`, mais o controle sem perda):
    $$\Delta F_1 = (F_{1,\text{dispersa}} - F_{1,\text{regional}}) \times 100\text{ p.p.}$$
    Um valor positivo indica maior degradação sob perda regional. A incerteza será estimada por intervalos de 95% via *bootstrap* pareado por perfil-base de teste (`144` treino / `48` validação / `48` teste, sem compartilhamento de perfis entre partições).

---

## 3. Quadro comparativo da literatura `[1–4]`

| Trabalho | Sistema-teste | Sinais de entrada | Estados de chave conhecidos? | Como simula ausência de dados | Unidade da previsão (saída) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[1] Nabeyama et al. (2020)** | IEEE 33 barras (variação de carga e abertura de 1 linha por vez). | 33 módulos de tensão (p.u.), 32 `P` e 32 `Q` de carga, além dos estados das linhas. | **Sim.** Inclui 32 estados de linha (`+1` fechada / `-1` aberta). | Oculta de 1 a 8 estados de linha; em ensaios analógicos, retira tensões ou 20 medidas de `P` e `Q`. | Reconstrói o vetor de 129 elementos; topologia lida nos 32 estados de linha. |
| **[2] Nabeyama (2023)** | IEEE 33 barras e IEEE 118 barras (malhado). | 33 barras: `V`, `P`, `Q` de carga + estados de linha. 118 barras: `V`, `P`, `Q` por barra + estados. | **Sim.** 37 estados de linha (33B) e 186 (118B), com testes de falta e erro. | Retira estados de linha arbitrariamente ou em caminho; no 33B, suprime `V` em 26–28 e `P, Q` em 26–30. | Rede autoassociativa reconstrói medições e estados por linha (134 e 540 elementos). |
| **[3] Zhu et al. (2026)** | IEEE 33 barras modificado (FV em 13 e 24; eólica em 21 e 30). | Módulo de tensão nas 33 barras em **10 instantes consecutivos** (após recomposição SVT). | **Não.** Manobras definem apenas os rótulos das 10 classes. | Mascara aleatoriamente `5%–20%` da matriz barra × tempo e aplica recomposição SVT. | 1 classe entre 10 topologias radiais (probabilidade por classe). |
| **[4] Liu et al. (2026)** | IEEE 33 barras modificado (6 topologias A–F) e IEEE 141 barras. | Módulo e **ângulo** de tensão, `P` e `Q` por barra + grafo observado. | **Parcial.** Remove parte das arestas e usa a adjacência que permanece visível. | Mascara nós sorteados e remove arestas (`10%–50%` no 33B; `40%` no 141B). | Probabilidade de conexão por ramo + estimação conjunta de `V` e ângulo por barra. |
| **Esta IC (2026)** | Baran e Wu, 33 barras (IEEE 33B no `pandapower`), GD FV `0%`, `20%`, `40%`. | `V` (p.u.), `P` (kW), `Q` (kvar) e `mask` nas 32 barras de carga em **1 único instante**. | **Não.** Nenhum estado operativo de chave entra; GNN usa grafo candidato fixo. | **Pareado:** controle (`0%`) vs. perda de `6` ou `13` medidores inteiros (**dispersa vs. regional contígua**). | 1 classe entre 12 topologias radiais predefinidas (XGBoost e GNN). |

**Diferencial desta IC:** diferentemente de `[1–2]` (que fornecem parte dos estados de chave), `[3]` (que usa janela de 10 instantes e máscaras aleatórias) e `[4]` (que utiliza ângulos de tensão e conectividade parcial), esta IC isola o efeito da **localização espacial da perda** (dispersa vs. regional contígua) sob **protocolo público e pareado**, com medidores comuns em um único instante e zero informação de chaves na entrada.

---

## 4. Os dois modelos comparados

1. **XGBoost (classificador tabular):** recebe uma linha por instante com **128 variáveis** na ordem fixa das 32 barras de carga (`V_2, P_2, Q_2, mask_2, ..., V_33, P_33, Q_33, mask_33`). Ausências (`mask = 0`) são imputadas pela mediana de cada canal ajustada exclusivamente no treino. Inclui-se um controle negativo treinado *apenas* com as colunas `mask` para auditar eventual vazamento de rótulo.
2. **GNN (rede neural em grafos — PyTorch Geometric):** representa as **33 barras como nós** (4 atributos por nó: `V, P, Q, mask`, com atributos constantes na subestação e padronização ajustada no treino) sobre uma **lista fixa e bidirecional das 37 linhas físicas candidatas**, rigorosamente idêntica para todas as 12 classes. Utiliza arquitetura enxuta (ex.: duas camadas GraphSAGE) com agregação em ordem cadastral e saída de 12 classes.

---

## 5. Exemplo ilustrativo: o que o classificador verá

Considere duas configurações radiais do alimentador de 33 barras (diagramas completos em [unifilar_33barras_semana1.drawio](./unifilar_33barras_semana1.drawio)):
* **Configuração A (Classe `0` — Nominal):** 32 ramos seccionadores fechados e as 5 interligações (`s33: 8–21`, `s34: 9–15`, `s35: 12–22`, `s36: 18–33`, `s37: 25–29`) abertas.
* **Configuração B (Classe `1` — Manobra):** fecha a interligação `s36 (18–33)` e abre o ramo `14–15`, mantendo as 33 barras conectadas em árvore radial (barras `15–18` passam a ser alimentadas via ramal `26–33`).

Sobre a **Configuração B**, comparam-se dois padrões de perda de **6 medidores (`18,75%`)**:
* **Padrão 1 (Disperso):** oculta `{4, 10, 16, 20, 24, 29}` — restam medidores ativos próximos à manobra (`14, 15, 17, 18, 33`).
* **Padrão 2 (Regional contíguo):** oculta `{13, 14, 15, 16, 17, 18}` — o apagão encobre exatamente a região de maior variação de tensão da troca `14–15 / 18–33`.

**Exemplo da fotografia recebida pelos modelos no Padrão 2 (valores ilustrativos coerentes com o caso nominal `case33bw`; tabela completa de 128 colunas em [exemplo_tabela_xgboost_semana1.csv](./exemplo_tabela_xgboost_semana1.csv)):**

| Barra | `V` (p.u.) | `P` (kW) | `Q` (kvar) | `mask` | Observação |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **1 (SE)** | *(const.)* | *(const.)* | *(const.)* | `1` | Entra apenas como nó de referência na GNN |
| **2** | `0,997` | `-100,0` | `-60,0` | `1` | Medidor disponível (carga pura → injeção negativa) |
| **12** | `0,927` | `-60,0` | `-35,0` | `1` | Medidor disponível (borda da região oculta) |
| **13–18** | `NaN` | `NaN` | `NaN` | `0` | **Ocultos** (6 barras do bloco regional; imputados no treino) |
| **33** | `0,914` | `-60,0` | `-40,0` | `1` | Medidor disponível |

* **Entrada do XGBoost:** vetor de 128 posições com as colunas das barras `2` a `33` + `mask`.
* **Entrada da GNN:** matriz de nós `33 × 4` + lista fixa das 37 arestas bidirecionais candidatas.
* **Saída esperada (`y`):** `1` (Configuração B).

---

## 6. Reprodutibilidade, ambiente e sementes

* **Configuração centralizada:** `configs/experiment.yaml`
* **Ambiente Python congelado (`requirements.txt`):** `Python 3.11.18`, `pandapower 3.5.6`, `networkx 3.6.1`, `numpy 2.4.6`, `pandas 2.3.3`, `scikit-learn 1.9.1`, `xgboost 3.2.0`, `torch 2.15.0+cpu` e `torch-geometric 2.8.1`.
* **Sementes aleatórias fixadas:** `perfis = 42`, `ruido = 100`, `mascaras = 2026`, `xgboost = 7` e `gnn = [11, 22, 33]`.

---

## Referências

1. G. N. Nabeyama, E. N. Asada e M. Matrakas. *Identificação de topologia de sistemas de distribuição de energia elétrica por métodos de aprendizagem inteligentes*. SBSE, 2020.
2. G. N. D. Nabeyama. *Identificação de topologia de sistemas de distribuição de energia elétrica por método de aprendizagem de inteligência artificial*. Tese de doutorado, EESC-USP, 2023.
3. S. Zhu, C. Yu, H. Ge e Z. Liu. *Topology identification of active distribution networks considering high penetration of distributed generation and missing measurements*. Journal of Electrical Engineering and Automation, 2026.
4. Y. Liu, S. Zhang, Q. Hu, Z. Qu, X. Zhao e S. Gao. *A Physics-Informed Graph-Masked Autoencoder for Robust Joint Topology–State Estimation in Distribution Systems*. Electronics Letters, 2026. DOI: 10.1049/ell2.70637.
5. pandapower. *Power System Test Cases — case33bw (Baran & Wu 33-bus system)*.
6. G. Cavraro, A. Bernstein, V. Kekatos e Y. Zhang. *Real-Time Identifiability of Power Distribution Network Topologies With Limited Monitoring*. IEEE Control Systems Letters, 2020.
