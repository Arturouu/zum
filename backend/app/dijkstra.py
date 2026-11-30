# Camino más corto con Dijkstra (heapq), O((V + E) log V) por ejecución.
# Se corre desde el origen y desde cada entrega para armar la matriz de distancias.

import heapq as hq
import math


# 1. Algoritmo de Dijkstra
def dijkstra(G: list[list[tuple[int, float]]], s: int) -> tuple[list[int | None], list[float]]:
    """path[v] es el nodo anterior a v y cost[v] la distancia mínima de s a v."""
    n = len(G)
    visited = [False] * n
    path = [None] * n
    cost = [math.inf] * n
    cost[s] = 0
    queue = [(0, s)]
    while queue:
        g_u, u = hq.heappop(queue)
        if not visited[u]:
            visited[u] = True
            for v, w in G[u]:
                f = g_u + w
                if f < cost[v]:
                    cost[v] = f
                    path[v] = u
                    hq.heappush(queue, (f, v))
    return path, cost


# 2. Reconstruir la ruta desde el destino usando path
def get_route(path: list[int | None], t: int) -> list[int]:
    """Lista de nodos desde el origen de Dijkstra hasta t, en orden."""
    route = []
    while t is not None:
        route.append(t)
        t = path[t]
    return route[::-1]


# 3. Matriz de distancias entre los puntos de la ruta
def matriz_distancias(
    G: list[list[tuple[int, float]]], puntos: list[int]
) -> tuple[list[list[float]], list[list[int | None]]]:
    """D[i][j] es la distancia del punto i al j; paths[i] sirve para get_route."""
    D = []
    paths = []
    for s in puntos:
        path, cost = dijkstra(G, s)
        D.append([cost[t] for t in puntos])
        paths.append(path)
    return D, paths
