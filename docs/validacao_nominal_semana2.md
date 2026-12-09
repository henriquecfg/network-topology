# Validação do Alimentador Nominal — Semana 2 (IC)

**Caso-base:** Alimentador radial de 33 barras de Baran e Wu (1989) — `pandapower.networks.case33bw()`  
**Scripts de reprodução:** [src/validate_nominal.py](../src/validate_nominal.py) e [src/plot_unifilar.py](../src/plot_unifilar.py)

---

## 1. Resumo do fluxo de potência nominal

* **Algoritmo e tolerância numérica:** Newton-Raphson (`algorithm="nr"`, `tolerance_mva=1e-10` MVA).
* **Convergência:** `True` (`net.converged == True`).
* **Tensão nominal base:** `12,66 kV`.
* **Barra de referência (*slack*):** Barra **`1`** do artigo (índice `0` no `pandapower`), com `V = 1,0000 p.u.` e ângulo `0,0°`.
* **Tensão mínima:** **`0,91309 p.u.`** na barra **`18`** do artigo (índice `17` no `pandapower`).
* **Verificação topológica (`networkx`):**
  * `33` barras (`0..32`), `32` ramos energizados (`in_service = True`), `5` interligações abertas (`in_service = False`).
  * Conectividade total (`nx.is_connected == True`) e radialidade estrita (`nx.is_tree == True`).

---

## 2. Tabela de balanço de potência

* **Unidades:** potência ativa em `kW` e reativa em `kvar` (convertidas de `MW`/`Mvar` do `pandapower` multiplicando por `1000`).
* **Tolerância de fechamento do balanço:** `< 1e-6 kW` e `< 1e-6 kvar`.
* **Convenção de sinais adotada para o dataset da IC (`results/nominal_barras.csv`):** injeções líquidas **positivas para injeção na rede**, ou seja, `P_inj_kW = -net.res_bus["p_mw"] * 1000` e `Q_inj_kvar = -net.res_bus["q_mvar"] * 1000` (cargas puras entram negativas; geração/suprimento entram positivos).

| Componente | Potência Ativa (`kW`) | Potência Reativa (`kvar`) | Convenção na tabela de balanço |
| :--- | ---: | ---: | :--- |
| Suprimento da subestação (`ext_grid`) | `3917,677126` | `2435,140971` | Positivo = entrega à rede |
| Geração distribuída (`sgen`) | `0,000000` | `0,000000` | Positivo = injeção na rede (sem GD no caso-base) |
| Demanda total das cargas (`load`) | `3715,000000` | `2300,000000` | Positivo = consumo das cargas |
| Perdas totais nos ramos (`line`) | `202,677126` | `135,140971` | Positivo = perdas ôhmicas/reativas |
| **Resíduo `\|Supr + GD - Cargas - Perdas\|`** | **`0,000000`** | **`0,000000`** | Fechamento `< 1e-6` |

*Arquivo completo em CSV:* [results/nominal_balanco.csv](../results/nominal_balanco.csv)

---

## 3. Correspondência entre numeração do artigo e índices do `pandapower`

* **Barras:** $\text{barra\_artigo} = \text{idx\_pandapower} + 1$ (`0..32` no simulador ↔ `1..33` em Baran e Wu).
* **Ramos:** `37` linhas físicas (`0..31` = ramos nominais fechados; `32..36` = 5 chaves de interligação abertas).

| Rótulo da chave | Índice `net.line` (`pandapower`) | `from_bus – to_bus` (0-based) | Barras no artigo (1-based) | `R` (Ω) | `X` (Ω) | Estado nominal |
| :---: | :---: | :---: | :---: | ---: | ---: | :---: |
| **`s33`** | `32` | `20 – 7` | `21 – 8` | `2,0` | `2,0` | Aberta |
| **`s34`** | `33` | `8 – 14` | `9 – 15` | `2,0` | `2,0` | Aberta |
| **`s35`** | `34` | `11 – 21` | `12 – 22` | `2,0` | `2,0` | Aberta |
| **`s36`** | `35` | `17 – 32` | `18 – 33` | `0,5` | `0,5` | Aberta |
| **`s37`** | `36` | `24 – 28` | `25 – 29` | `0,5` | `0,5` | Aberta |

*Correspondência completa dos 37 ramos e das 33 barras:*
* [results/nominal_correspondencia_ramos.csv](../results/nominal_correspondencia_ramos.csv)
* [results/nominal_barras.csv](../results/nominal_barras.csv)

---

## 4. Diagrama unifilar nominal

O diagrama unifilar planar colorido pelo perfil de tensão nominal (mostrando simultaneamente a numeração `1..33` do artigo e `[0]..[32]` do `pandapower`) é gerado por `python -m src.plot_unifilar` em `results/unifilar_nominal_semana2.png` e `results/unifilar_nominal_semana2.svg`.

![Diagrama unifilar nominal do sistema de 33 barras](../results/unifilar_nominal_semana2.png)
