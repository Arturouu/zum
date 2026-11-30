# Orden de visita con la menor distancia total: backtracking con poda, peor caso O(n!).
# Ruta abierta: sale del origen (0), pasa por todas las entregas y no vuelve.

import math


def ruta_optima(D: list[list[float]]) -> tuple[list[int], float, int]:
    """Devuelve (orden, distancia_total, estados_explorados) a partir de la matriz D."""
    n = len(D)
    mejor_orden = []
    mejor_distancia = math.inf
    estados = 0

    def backtracking(actual, recorrido, visitados, acumulado):
        nonlocal mejor_orden, mejor_distancia, estados
        estados += 1

        # Poda: esta ruta ya no puede mejorar a la mejor
        if acumulado >= mejor_distancia:
            return

        # Se visitaron todas las entregas: es la nueva mejor ruta
        if len(recorrido) == n:
            mejor_distancia = acumulado
            mejor_orden = recorrido[:]
            return

        # Probar cada entrega no visitada, la más cercana primero
        candidatos = sorted((j for j in range(1, n) if not visitados[j]), key=lambda j: D[actual][j])
        for siguiente in candidatos:
            visitados[siguiente] = True
            recorrido.append(siguiente)
            backtracking(siguiente, recorrido, visitados, acumulado + D[actual][siguiente])

            # Retroceder
            recorrido.pop()
            visitados[siguiente] = False

    visitados = [False] * n
    visitados[0] = True
    backtracking(0, [0], visitados, 0)
    return mejor_orden, mejor_distancia, estados
