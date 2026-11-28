# Benchmark de Zum para el informe: distancia total, tiempo de ejecución y estados
# explorados a medida que aumenta el número de entregas n.
#
# Corre los mismos algoritmos que POST /api/route (Dijkstra + backtracking con poda),
# sin pasar por HTTP. El endpoint ubica cada punto marcado en su intersección más
# cercana, así que aquí se sortean directamente nodos del grafo de Surco.
#
# Uso (desde backend/):
#   python scripts/benchmark.py                      # n = 1..10, 10 corridas por n
#   python scripts/benchmark.py --max-n 8 --corridas 20 --semilla 7
#
# Deja en backend/scripts/resultados/:
#   benchmark.csv  una fila por corrida
#   benchmark.md   tabla con los promedios por n
#   benchmark.png  tiempo y estados explorados según n

import argparse
import csv
import math
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dijkstra import matriz_distancias  # noqa: E402
from app.graph import cargar_grafo  # noqa: E402
from app.tsp_backtracking import ruta_optima  # noqa: E402

CARPETA_RESULTADOS = Path(__file__).resolve().parent / "resultados"


def estados_sin_poda(n: int) -> int:
    """
    Rutas parciales que generaría el backtracking sin poda: todas las secuencias de
    k entregas distintas para k = 0..n, es decir, la suma de n! / (n - k)!.
    Se cuenta igual que ruta_optima (una por llamada), así ambas cifras se comparan.
    """
    return sum(math.perm(n, k) for k in range(n + 1))


def correr(grafo, puntos: list[int]) -> dict:
    """Una corrida: Dijkstra desde cada punto y backtracking sobre la matriz."""
    inicio = time.perf_counter()
    D, _ = matriz_distancias(grafo.G, puntos)
    medio = time.perf_counter()
    _, distancia, estados = ruta_optima(D)
    fin = time.perf_counter()
    return {
        "distancia_m": distancia,
        "dijkstra_ms": (medio - inicio) * 1000,
        "backtracking_ms": (fin - medio) * 1000,
        "estados": estados,
    }


def guardar_csv(corridas: list[dict]):
    with open(CARPETA_RESULTADOS / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["n", "corrida", "distancia_m", "dijkstra_ms", "backtracking_ms", "estados"])
        w.writeheader()
        for c in corridas:
            w.writerow({**c, "distancia_m": f"{c['distancia_m']:.1f}",
                        "dijkstra_ms": f"{c['dijkstra_ms']:.3f}", "backtracking_ms": f"{c['backtracking_ms']:.3f}"})


def guardar_tabla(resumen: list[dict], corridas_por_n: int, semilla: int):
    with open(CARPETA_RESULTADOS / "benchmark.md", "w", encoding="utf-8") as f:
        f.write(f"Promedio de {corridas_por_n} corridas por n (semilla {semilla}), puntos al azar de Surco.\n\n")
        f.write("| n | Distancia (m) | Dijkstra (ms) | Backtracking (ms) | Total (ms) "
                "| Estados (prom.) | Estados (máx.) | Sin poda | Descartado por la poda |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for r in resumen:
            descartado = 1 - r["estados"] / r["sin_poda"]
            f.write(f"| {r['n']} | {r['distancia_m']:,.0f} | {r['dijkstra_ms']:.1f} | {r['backtracking_ms']:.1f} "
                    f"| {r['dijkstra_ms'] + r['backtracking_ms']:.1f} | {r['estados']:,.0f} | {r['estados_max']:,} "
                    f"| {r['sin_poda']:,} | {descartado:.1%} |\n")


def guardar_grafico(resumen: list[dict]):
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado, se omite benchmark.png (pip install -r requirements.txt)")
        return

    azul, naranja = "#2a78d6", "#eb6834"
    tinta, tinta_suave, fondo = "#0b0b0b", "#52514e", "#fcfcfb"
    plt.rcParams.update({
        "font.size": 10, "text.color": tinta, "axes.labelcolor": tinta_suave,
        "xtick.color": tinta_suave, "ytick.color": tinta_suave, "axes.edgecolor": "#c9c8c3",
    })

    ns = [r["n"] for r in resumen]
    fig, (ax_t, ax_e) = plt.subplots(1, 2, figsize=(11, 4.2), facecolor=fondo)

    ax_t.plot(ns, [r["dijkstra_ms"] for r in resumen], "o-", color=azul, lw=2, ms=6, label="Dijkstra (n + 1 ejecuciones)")
    ax_t.plot(ns, [r["backtracking_ms"] for r in resumen], "s-", color=naranja, lw=2, ms=6, label="Backtracking con poda")
    ax_t.set(title="Tiempo de ejecución promedio", xlabel="Entregas (n)", ylabel="Tiempo (ms)")

    ax_e.plot(ns, [r["estados"] for r in resumen], "o-", color=azul, lw=2, ms=6, label="Con poda (promedio)")
    ax_e.plot(ns, [r["sin_poda"] for r in resumen], "s--", color=naranja, lw=2, ms=6, label="Sin poda (todas las rutas)")
    ax_e.set(title="Estados explorados por el backtracking", xlabel="Entregas (n)", ylabel="Estados (escala log)", yscale="log")

    for ax in (ax_t, ax_e):
        ax.set_facecolor(fondo)
        ax.set_xticks(ns)
        ax.grid(color="#e4e3df", lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, loc="upper left")

    fig.tight_layout()
    fig.savefig(CARPETA_RESULTADOS / "benchmark.png", dpi=200, facecolor=fondo)


def main():
    ap = argparse.ArgumentParser(description="Benchmark de Dijkstra + backtracking según n")
    ap.add_argument("--max-n", type=int, default=10, help="mayor número de entregas (por defecto 10)")
    ap.add_argument("--corridas", type=int, default=10, help="corridas por cada n (por defecto 10)")
    ap.add_argument("--semilla", type=int, default=42, help="semilla para repetir los mismos puntos")
    args = ap.parse_args()

    grafo = cargar_grafo()
    rng = random.Random(args.semilla)
    corridas, resumen = [], []

    print(f"Grafo: {grafo.num_nodos} nodos, {grafo.num_aristas} aristas\n")
    print(f"{'n':>2}  {'distancia':>10}  {'dijkstra':>10}  {'backtracking':>12}  {'estados':>9}  {'sin poda':>10}")
    for n in range(1, args.max_n + 1):
        de_n = []
        for k in range(1, args.corridas + 1):
            puntos = rng.sample(range(grafo.num_nodos), n + 1)  # origen + n entregas, todos distintos
            de_n.append({"n": n, "corrida": k, **correr(grafo, puntos)})
        corridas += de_n

        fila = {campo: statistics.mean(c[campo] for c in de_n)
                for campo in ("distancia_m", "dijkstra_ms", "backtracking_ms", "estados")}
        fila.update(n=n, estados_max=max(c["estados"] for c in de_n), sin_poda=estados_sin_poda(n))
        resumen.append(fila)
        print(f"{n:>2}  {fila['distancia_m']:>8,.0f} m  {fila['dijkstra_ms']:>7.1f} ms  "
              f"{fila['backtracking_ms']:>9.1f} ms  {fila['estados']:>9,.0f}  {fila['sin_poda']:>10,}")

    CARPETA_RESULTADOS.mkdir(exist_ok=True)
    guardar_csv(corridas)
    guardar_tabla(resumen, args.corridas, args.semilla)
    guardar_grafico(resumen)
    print(f"\nResultados en {CARPETA_RESULTADOS}")


if __name__ == "__main__":
    main()
