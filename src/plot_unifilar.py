"""Plotagem reutilizável do diagrama unifilar de 33 barras (Baran & Wu / case33bw).

Usa layout planar (sem cruzamento de ramos) para visualizar:
- Caso nominal da Semana 2 (perfil de tensão, numeração artigo/pandapower e interligações);
- Manobras, diferenças de tensão e máscaras de perda nas Semanas 3, 4, 6 e 11.

Uso:
    python src/plot_unifilar.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
import numpy as np
import pandapower as pp

try:
    from src.validate_nominal import RESULTS_DIR, TIE_SWITCH_LABELS, run_nominal_case
except ModuleNotFoundError:
    from validate_nominal import RESULTS_DIR, TIE_SWITCH_LABELS, run_nominal_case


def get_planar_coords_pp() -> dict[int, tuple[float, float]]:
    """Coordenadas planares (x, y) indexadas pelo índice pandapower (0..32)."""
    coords: dict[int, tuple[float, float]] = {}
    # Tronco principal: barras artigo 1..18 -> idx 0..17
    for b_art in range(1, 19):
        coords[b_art - 1] = (float(b_art - 1), 0.0)
    # Ramal 1 (sai da barra 2 / idx 1): barras artigo 19..22 -> idx 18..21
    for step, b_art in enumerate([19, 20, 21, 22], start=1):
        coords[b_art - 1] = (1.0 + step, 1.55)
    # Ramal 3 (sai da barra 6 / idx 5): barras artigo 26..33 -> idx 25..32
    for step, b_art in enumerate(range(26, 34), start=1):
        coords[b_art - 1] = (5.0 + step, -1.55)
    # Ramal 2 (sai da barra 3 / idx 2): barras artigo 23..25 -> idx 22..24
    for step, b_art in enumerate([23, 24, 25], start=1):
        coords[b_art - 1] = (2.0 + step, -2.75)
    return coords


def _branch_polyline(u: int, v: int, coords: dict[int, tuple[float, float]]) -> tuple[list[float], list[float]]:
    """Retorna vértices (xs, ys) ortogonais sem cruzamentos para qualquer ramo do case33bw."""
    x1, y1 = coords[u]
    x2, y2 = coords[v]
    pair = frozenset((u, v))

    # Derivações dos ramais laterais
    if pair == frozenset((1, 18)):   # 2 - 19
        return [x1, x1, x2], [y1, y2, y2]
    if pair == frozenset((2, 22)):   # 3 - 23
        return [x1, x1, x2], [y1, y2, y2]
    if pair == frozenset((5, 25)):   # 6 - 26
        return [x1, x1, x2], [y1, y2, y2]

    # As 5 chaves de interligação (roteamento sem cruzamento)
    if pair == frozenset((7, 20)):   # s33: 8 - 21
        xm, ym = coords[20][0], 0.80
        return [coords[20][0], xm, coords[7][0], coords[7][0]], [coords[20][1], ym, ym, coords[7][1]]
    if pair == frozenset((8, 14)):   # s34: 9 - 15
        ym = -0.78
        return [coords[8][0], coords[8][0], coords[14][0], coords[14][0]], [coords[8][1], ym, ym, coords[14][1]]
    if pair == frozenset((11, 21)):  # s35: 12 - 22
        return [coords[21][0], coords[11][0], coords[11][0]], [coords[21][1], coords[21][1], coords[11][1]]
    if pair == frozenset((17, 32)):  # s36: 18 - 33
        return [coords[32][0], coords[17][0], coords[17][0]], [coords[32][1], coords[32][1], coords[17][1]]
    if pair == frozenset((24, 28)):  # s37: 25 - 29
        return [coords[24][0], coords[28][0], coords[28][0]], [coords[24][1], coords[24][1], coords[28][1]]

    return [x1, x2], [y1, y2]


def plot_case33bw(
    net: pp.pandapowerNet,
    save_path: Path | str,
    title: str = "Alimentador Nominal de 33 Barras — Baran & Wu (pandapower case33bw)",
    missing_buses_pp: Iterable[int] = (),
    highlight_open_lines: Iterable[int] = (),
    highlight_closed_lines: Iterable[int] = (),
    show_pp_indices: bool = True,
) -> Path:
    """Desenha o unifilar de 33 barras colorido pela tensão nodal (p.u.)."""
    coords = get_planar_coords_pp()
    missing_set = set(missing_buses_pp)
    hl_open = set(highlight_open_lines)
    hl_closed = set(highlight_closed_lines)

    vm = net.res_bus["vm_pu"].values
    vmin_idx = int(np.argmin(vm))
    vmin_val = float(vm[vmin_idx])

    fig, ax = plt.subplots(figsize=(16, 6.8), dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    # 1. Desenha todos os 37 ramos
    for idx, row in net.line.iterrows():
        u, v = int(row["from_bus"]), int(row["to_bus"])
        in_service = bool(row["in_service"])
        xs, ys = _branch_polyline(u, v, coords)

        if idx in hl_closed:
            color, ls, lw, z = "#16A34A", "-", 2.8, 2
        elif idx in hl_open:
            color, ls, lw, z = "#DC2626", "--", 2.4, 2
        elif in_service:
            color, ls, lw, z = "#1E293B", "-", 1.9, 1
        else:
            color, ls, lw, z = "#94A3B8", "--", 1.5, 1

        ax.plot(xs, ys, color=color, linestyle=ls, linewidth=lw, zorder=z)

        # Rótulos nas 5 chaves de interligação (indices 32..36)
        if idx in TIE_SWITCH_LABELS:
            mid_x = 0.5 * (xs[1] + xs[2]) if len(xs) == 4 else xs[1] - 0.5 * (xs[1] - xs[0])
            mid_y = 0.5 * (ys[1] + ys[2]) if len(ys) == 4 else ys[1]
            if idx == 35:  # s36 (18-33)
                mid_x, mid_y = 15.0, -1.55
            elif idx == 34:  # s35 (12-22)
                mid_x, mid_y = 8.0, 1.55
            elif idx == 36:  # s37 (25-29)
                mid_x, mid_y = 6.5, -2.75
            label = f"{TIE_SWITCH_LABELS[idx]} (L{idx})"
            ax.text(
                mid_x,
                mid_y,
                label,
                fontsize=8.2,
                color="#475569",
                ha="center",
                va="center",
                bbox={"boxstyle": "round,pad=0.18", "facecolor": "white", "edgecolor": "#CBD5E1", "linewidth": 0.7},
                zorder=3,
            )

    # 2. Desenha as 33 barras coloridas por tensão
    cmap = plt.get_cmap("viridis")
    norm = Normalize(vmin=0.91, vmax=1.00)

    for idx in range(len(net.bus)):
        x, y = coords[idx]
        b_art = idx + 1
        v_pu = float(vm[idx])

        if idx == 0:
            # Subestação (quadrado)
            ax.scatter([x], [y], s=440, marker="s", facecolor="#1E3A8A", edgecolor="#0F172A", linewidth=1.8, zorder=5)
            ax.text(x, y, "1\nSE", color="white", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6)
        elif idx in missing_set:
            ax.scatter([x], [y], s=360, marker="o", facecolor="#EF4444", edgecolor="#7F1D1D", linewidth=1.8, zorder=5)
            ax.text(x, y, f"{b_art}", color="white", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6)
        else:
            face = cmap(norm(v_pu))
            edge = "#DC2626" if idx == vmin_idx else "#0F172A"
            lw = 2.4 if idx == vmin_idx else 1.2
            ax.scatter([x], [y], s=360, marker="o", facecolor=face, edgecolor=edge, linewidth=lw, zorder=5)
            txt_color = "white" if v_pu < 0.955 else "#0F172A"
            ax.text(x, y, f"{b_art}", color=txt_color, fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6)

        # Anotação discreta do índice pandapower (0-based)
        if show_pp_indices:
            y_off = -0.34 if y <= 0.0 else 0.34
            if idx in (2, 5, 8, 14, 28):  # evita colidir com derivações verticais para baixo
                y_off = 0.34
            elif idx in (1, 7, 11, 17):  # evita colidir com linhas verticais para cima
                y_off = -0.34
            ax.text(x, y + y_off, f"[{idx}]", fontsize=6.8, color="#64748B", ha="center", va="center", zorder=4)

    # Anotação da barra de tensão mínima
    xm, ym = coords[vmin_idx]
    ax.annotate(
        f"V_min = {vmin_val:.4f} p.u.\n(Barra {vmin_idx + 1} / idx {vmin_idx})",
        xy=(xm, ym + 0.22),
        xytext=(xm - 1.4, ym + 1.15),
        fontsize=8.5,
        fontweight="bold",
        color="#991B1B",
        ha="center",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FEF2F2", "edgecolor": "#DC2626", "linewidth": 1.0},
        arrowprops={"arrowstyle": "->", "color": "#DC2626", "linewidth": 1.3},
        zorder=7,
    )

    # Colorbar de tensão
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Módulo de tensão nominal (p.u.)", fontsize=9.5)

    # Legenda
    legend_handles = [
        Line2D([0], [0], marker="s", color="w", label="Subestação — Barra 1 [idx 0]", markerfacecolor="#1E3A8A", markeredgecolor="#0F172A", markersize=9),
        Line2D([0], [0], color="#1E293B", lw=2.0, label="Ramo energizado (32 fechados: L0–L31)"),
        Line2D([0], [0], color="#94A3B8", lw=1.6, ls="--", label="Interligação aberta (5 chaves: s33–s37 / L32–L36)"),
        Line2D([0], [0], marker="o", color="w", label="Número interno = artigo (1..33) | [colchetes] = pandapower (0..32)", markerfacecolor="#E2E8F0", markeredgecolor="#0F172A", markersize=8),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.01),
        ncol=2,
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
        fontsize=8.6,
    )

    ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xlim(-0.9, 18.0)
    ax.set_ylim(-3.25, 2.25)
    ax.axis("off")

    out_path = Path(save_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=200)
    plt.close(fig)
    return out_path


def main() -> None:
    net = run_nominal_case()
    png_path = plot_case33bw(net, RESULTS_DIR / "unifilar_nominal_semana2.png")
    svg_path = plot_case33bw(net, RESULTS_DIR / "unifilar_nominal_semana2.svg")
    print(f"Unifilares salvos em:\n  - {png_path}\n  - {svg_path}")


if __name__ == "__main__":
    main()
