"""Validação do alimentador nominal de 33 barras (Baran & Wu / case33bw).

Executa o fluxo de potência em regime permanente no pandapower, verifica
conectividade, radialidade, balanço de potência ativa e reativa, e exporta
as tabelas de validação e correspondência de índices (artigo <-> simulador).

Uso:
    python src/validate_nominal.py
"""

from __future__ import annotations

from pathlib import Path
import networkx as nx
import pandas as pd
import pandapower as pp
import pandapower.networks as pn

TOLERANCE_MVA = 1e-10
BALANCE_TOL_KW = 1e-6
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"

# Rótulos usuais das 5 chaves de interligação (normalmente abertas) no case33bw
TIE_SWITCH_LABELS = {
    32: "s33",
    33: "s34",
    34: "s35",
    35: "s36",
    36: "s37",
}


def run_nominal_case() -> pp.pandapowerNet:
    """Carrega o caso de 33 barras de Baran & Wu e executa fluxo de potência NR."""
    net = pn.case33bw()
    pp.runpp(net, algorithm="nr", tolerance_mva=TOLERANCE_MVA, numba=False)
    if not net.converged:
        raise RuntimeError("O fluxo de potência do caso nominal não convergiu.")
    return net


def check_topology(net: pp.pandapowerNet) -> dict[str, object]:
    """Verifica conectividade, número de ramos energizados e radialidade."""
    graph = nx.Graph()
    graph.add_nodes_from(net.bus.index.tolist())

    closed_lines = net.line[net.line["in_service"]]
    open_lines = net.line[~net.line["in_service"]]

    for _, row in closed_lines.iterrows():
        graph.add_edge(int(row["from_bus"]), int(row["to_bus"]))

    n_buses = len(net.bus)
    n_closed = len(closed_lines)
    n_open = len(open_lines)
    is_connected = nx.is_connected(graph)
    is_tree = nx.is_tree(graph)

    assert n_buses == 33, f"Esperadas 33 barras, encontradas {n_buses}."
    assert n_closed == 32, f"Esperados 32 ramos energizados, encontrados {n_closed}."
    assert n_open == 5, f"Esperadas 5 interligações abertas, encontradas {n_open}."
    assert is_connected, "A rede nominal não está totalmente conectada."
    assert is_tree, "A rede nominal não é radial (possui ciclos ou ilhas)."

    return {
        "n_buses": n_buses,
        "n_closed_lines": n_closed,
        "n_open_ties": n_open,
        "is_connected": is_connected,
        "is_radial_tree": is_tree,
    }


def build_power_balance_table(net: pp.pandapowerNet) -> pd.DataFrame:
    """Constrói tabela de balanço energético (kW e kvar) e valida resíduos."""
    p_sub_kw = float(net.res_ext_grid["p_mw"].sum() * 1000.0)
    q_sub_kvar = float(net.res_ext_grid["q_mvar"].sum() * 1000.0)

    p_gd_kw = float(net.res_sgen["p_mw"].sum() * 1000.0) if len(net.sgen) else 0.0
    q_gd_kvar = float(net.res_sgen["q_mvar"].sum() * 1000.0) if len(net.sgen) else 0.0

    p_load_kw = float(net.res_load["p_mw"].sum() * 1000.0)
    q_load_kvar = float(net.res_load["q_mvar"].sum() * 1000.0)

    p_loss_kw = float(net.res_line["pl_mw"].sum() * 1000.0)
    q_loss_kvar = float(net.res_line["ql_mvar"].sum() * 1000.0)

    res_p_kw = abs((p_sub_kw + p_gd_kw) - (p_load_kw + p_loss_kw))
    res_q_kvar = abs((q_sub_kvar + q_gd_kvar) - (q_load_kvar + q_loss_kvar))

    assert res_p_kw < BALANCE_TOL_KW, f"Resíduo de potência ativa alto: {res_p_kw:.3e} kW"
    assert res_q_kvar < BALANCE_TOL_KW, f"Resíduo de potência reativa alto: {res_q_kvar:.3e} kvar"

    rows = [
        ("Suprimento da subestação (ext_grid)", p_sub_kw, "kW", q_sub_kvar, "kvar", "Positivo = entrega à rede"),
        ("Geração distribuída (sgen)", p_gd_kw, "kW", q_gd_kvar, "kvar", "Positivo = injeção na rede"),
        ("Demanda total das cargas (load)", p_load_kw, "kW", q_load_kvar, "kvar", "Positivo = consumo"),
        ("Perdas totais nos ramos (line)", p_loss_kw, "kW", q_loss_kvar, "kvar", "Positivo = perda"),
        ("Resíduo absoluto |Supr + GD - Cargas - Perdas|", res_p_kw, "kW", res_q_kvar, "kvar", f"Tolerância < {BALANCE_TOL_KW:.0e}"),
    ]
    return pd.DataFrame(
        rows,
        columns=["Componente", "P_valor", "P_unidade", "Q_valor", "Q_unidade", "Convencao_ou_nota"],
    )


def build_bus_table(net: pp.pandapowerNet) -> pd.DataFrame:
    """Retorna tabela por barra com correspondência de índices e injeções líquidas.

    Convenção do protocolo da IC:
        - Potências em kW e kvar;
        - Injeções líquidas POSITIVAS para injeção na rede (oposto de net.res_bus).
    """
    slack_buses = set(net.ext_grid["bus"].astype(int).tolist())
    df = pd.DataFrame({
        "idx_pandapower": net.bus.index.astype(int),
        "barra_artigo": net.bus.index.astype(int) + 1,
        "tipo": ["Subestação (Slack)" if b in slack_buses else "Carga (PQ)" for b in net.bus.index],
        "vm_pu": net.res_bus["vm_pu"].values,
        "va_degree": net.res_bus["va_degree"].values,
        "p_inj_kw": -net.res_bus["p_mw"].values * 1000.0,
        "q_inj_kvar": -net.res_bus["q_mvar"].values * 1000.0,
    })
    return df


def build_branch_table(net: pp.pandapowerNet) -> pd.DataFrame:
    """Retorna tabela de correspondência dos 37 ramos (artigo <-> pandapower)."""
    df = pd.DataFrame({
        "idx_line_pandapower": net.line.index.astype(int),
        "rotulo_chave": [TIE_SWITCH_LABELS.get(int(i), f"L{int(i)}") for i in net.line.index],
        "from_idx_pp": net.line["from_bus"].astype(int),
        "to_idx_pp": net.line["to_bus"].astype(int),
        "from_barra_artigo": net.line["from_bus"].astype(int) + 1,
        "to_barra_artigo": net.line["to_bus"].astype(int) + 1,
        "r_ohm": net.line["r_ohm_per_km"].values * net.line["length_km"].values,
        "x_ohm": net.line["x_ohm_per_km"].values * net.line["length_km"].values,
        "in_service_nominal": net.line["in_service"].astype(bool),
        "tipo_ramo": ["Nominal (fechado)" if s else "Interligação (aberta)" for s in net.line["in_service"]],
    })
    return df


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    net = run_nominal_case()
    topo = check_topology(net)
    df_balance = build_power_balance_table(net)
    df_buses = build_bus_table(net)
    df_branches = build_branch_table(net)

    # Salva tabelas em CSV
    balance_path = RESULTS_DIR / "nominal_balanco.csv"
    buses_path = RESULTS_DIR / "nominal_barras.csv"
    branches_path = RESULTS_DIR / "nominal_correspondencia_ramos.csv"

    df_balance.to_csv(balance_path, index=False)
    df_buses.to_csv(buses_path, index=False)
    df_branches.to_csv(branches_path, index=False)

    # Relatório no terminal
    slack_idx = int(net.ext_grid.loc[0, "bus"])
    vmin_idx = int(net.res_bus["vm_pu"].idxmin())
    vmin_val = float(net.res_bus.loc[vmin_idx, "vm_pu"])

    print("=" * 74)
    print("VALIDAÇÃO DO CASO NOMINAL — BARAN & WU 33 BARRAS (pandapower case33bw)")
    print("=" * 74)
    print(f"Convergência NR (tol={TOLERANCE_MVA:.0e} MVA): OK")
    print(f"Barra de referência (Slack): idx pandapower = {slack_idx} (barra {slack_idx + 1} do artigo)")
    print(f"Tensão nominal base: {float(net.bus.loc[slack_idx, 'vn_kv']):.2f} kV | V_slack = {float(net.ext_grid.loc[0, 'vm_pu']):.4f} p.u.")
    print(f"Tensão mínima: {vmin_val:.5f} p.u. na barra {vmin_idx + 1} do artigo (idx {vmin_idx})")
    print(
        f"Topologia: {topo['n_buses']} barras | {topo['n_closed_lines']} ramos fechados | "
        f"{topo['n_open_ties']} interligações abertas | conectada={topo['is_connected']} | radial={topo['is_radial_tree']}"
    )
    print("\n--- Balanço de Potência ---")
    print(df_balance.to_string(index=False, float_format=lambda x: f"{x:.6f}"))

    print("\n--- Chaves de Interligação Disponíveis (Abertas no Caso Nominal) ---")
    df_ties = df_branches[~df_branches["in_service_nominal"]][
        ["idx_line_pandapower", "rotulo_chave", "from_idx_pp", "to_idx_pp", "from_barra_artigo", "to_barra_artigo", "r_ohm", "x_ohm"]
    ]
    print(df_ties.to_string(index=False))

    print("\n--- Arquivos salvos ---")
    print(f"  - {balance_path}")
    print(f"  - {buses_path}")
    print(f"  - {branches_path}")


if __name__ == "__main__":
    main()
