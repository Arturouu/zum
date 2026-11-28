# Benchmark del algoritmo para el informe: distancia, tiempo y estados explorados según n.
#
# Usa los mismos módulos que POST /api/route (sin pasar por HTTP), así mide solo
# Dijkstra + backtracking. Los puntos son nodos de Surco al azar.
#
# Uso (desde backend/):  python scripts/benchmark.py [--corridas 5] [--max-n 10] [--semilla 42]
# Salida en backend/scripts/resultados/: benchmark.csv, benchmark.md y benchmark.png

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

CARPETA_SALIDA = Path(__file__).resolve().parent / "resultados"

def puntos_al_azar(grafo, n, rng):
    """n + 1 nodos distintos del grafo: el origen y n entregas."""
    return rng.sample(range(grafo.num_nodos), n + 1)


def medir(grafo, nodos):
    """Corre el algoritmo y devuelve (distancia_m, exec_ms, estados), o None si hay un punto sin camino."""
    inicio = time.perf_counter()
    D, _ = matriz_distancias(grafo.G, nodos)
    if any(math.isinf(d) for fila in D for d in fila):
        return None
    _, total, estados = ruta_optima(D)
    return total, (time.perf_counter() - inicio) * 1000, estados


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corridas", type=int, default=5, help="repeticiones por cada n")
    ap.add_argument("--max-n", type=int, default=10)
    ap.add_argument("--semilla", type=int, default=42)
    args = ap.parse_args()

    grafo = cargar_grafo()
    rng = random.Random(args.semilla)
    crudo, resumen = [], []

    for n in range(1, args.max_n + 1):
        corridas = []
        while len(corridas) < args.corridas:
            resultado = medir(grafo, puntos_al_azar(grafo, n, rng))
            if resultado is None:  # nodos sin camino entre sí (grafo dirigido): se sortea de nuevo
                continue
            corridas.append(resultado)
            crudo.append((n, len(corridas), *resultado))
        dist, ms, est = zip(*corridas)
        resumen.append((n, statistics.mean(dist), statistics.mean(ms), statistics.mean(est), max(est)))
        print(f"n={n:2d}  dist={resumen[-1][1]:9.0f} m  tiempo={resumen[-1][2]:10.1f} ms  estados={resumen[-1][3]:12.0f}")

    CARPETA_SALIDA.mkdir(exist_ok=True)
    with open(CARPETA_SALIDA / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["n", "corrida", "distancia_m", "tiempo_ms", "estados"])
        w.writerows((n, c, f"{d:.1f}", f"{t:.2f}", e) for n, c, d, t, e in crudo)

    with open(CARPETA_SALIDA / "benchmark.md", "w", encoding="utf-8") as f:
        f.write(f"Promedio de {args.corridas} corridas por n (semilla {args.semilla}).\n\n")
        f.write("| n | Distancia (m) | Tiempo (ms) | Estados (prom.) | Estados (máx.) | n! |\n|---|---|---|---|---|---|\n")
        for n, d, t, e, emax in resumen:
            f.write(f"| {n} | {d:,.0f} | {t:,.1f} | {e:,.0f} | {emax:,} | {math.factorial(n):,} |\n")

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado: se omite el gráfico (pip install -r requirements.txt).")
        return

    ns = [r[0] for r in resumen]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.plot(ns, [r[2] for r in resumen], "o-", color="#d62828")
    ax1.set(xlabel="Entregas (n)", ylabel="Tiempo (ms)", title="Tiempo de ejecución")
    ax2.plot(ns, [r[3] for r in resumen], "o-", label="Estados explorados (con poda)", color="#d62828")
    ax2.plot(ns, [math.factorial(n) for n in ns], "s--", label="n! (sin poda)", color="gray")
    ax2.set(xlabel="Entregas (n)", ylabel="Estados", title="Estados explorados", yscale="log")
    ax2.legend()
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(CARPETA_SALIDA / "benchmark.png", dpi=150)
    print(f"Resultados en {CARPETA_SALIDA}")


if __name__ == "__main__":
    main()
