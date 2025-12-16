"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Solver A* (A-Star)
========================================================================================

Algoritmo de búsqueda informada A*. Utiliza una función de evaluación f(n) = g(n) + h(n).
 - g(n): Coste real desde el inicio hasta n.
 - h(n): Estimación heurística desde n hasta la meta.

COMPONENTES:
 - Cola de Prioridad (Min-Heap): Para expandir siempre el nodo con menor f(n).
 - Heurística: Distancia Manhattan cajas-meta (en heuristics.py).

PROPIEDADES:
 - Si h(n) es admisible, A* garantiza encontrar la solución óptima.
 - Es el estándar de oro para pathfinding en grafos ponderados.
"""

import heapq
from itertools import count
from typing import Dict, List, Optional, Tuple, Set

from sokoban.game_state import GameState
from sokoban.sokoban_rules import successors
from solver.heuristics import heuristic_boxes_to_goals, heuristic_advanced


def a_star_solve(
    initial_state: GameState,
    max_nodes: int = 200000
) -> Tuple[Optional[List[str]], int]:

    # Contador para desempatar elementos con misma f(n) en la cola de prioridad
    tie_counter = count()

    # Heap almacena tuplas: (f_score, g_score, tie_breaker, state)
    open_heap = []

    # Mapas para costes y reconstrucción
    g_cost: Dict[GameState, int] = {initial_state: 0}
    parent: Dict[GameState, GameState] = {}
    move_taken: Dict[GameState, str] = {}
    
    # Conjunto cerrado (nodos ya expandidos)
    closed: Set[GameState] = set()

    # Inicialización
    h0 = heuristic_advanced(initial_state)
    heapq.heappush(open_heap, (h0, 0, next(tie_counter), initial_state))

    nodes_expanded = 0

    while open_heap:
        # Extraer nodo con menor f(n)
        f, g, _, state = heapq.heappop(open_heap)
        
        # Si ya lo cerramos con un coste menor o igual, ignoramos (lazy deletion)
        if state in closed:
            continue
            
        nodes_expanded += 1
        closed.add(state)

        if nodes_expanded > max_nodes:
            return None, nodes_expanded

        # Verificar victoria
        if state.is_solved():
            path = []
            current = state
            while current in parent:
                path.append(move_taken[current])
                current = parent[current]
            path.reverse()
            return path, nodes_expanded

        # Expansión
        for new_state, move_symbol in successors(state):
            # Coste uniforme: moverse cuesta 1
            tentative_g = g + 1
            
            # Si encontramos un camino mejor hacia new_state
            if new_state not in g_cost or tentative_g < g_cost[new_state]:
                g_cost[new_state] = tentative_g
                h = heuristic_advanced(new_state)
                f_new = tentative_g + h
                
                parent[new_state] = state
                move_taken[new_state] = move_symbol
                
                heapq.heappush(
                    open_heap,
                    (f_new, tentative_g, next(tie_counter), new_state)
                )

    return None, nodes_expanded
