"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Solver BFS (Anchura)
========================================================================================

Algoritmo de Búsqueda en Anchura (Breadth-First Search).

CARACTERÍSTICAS:
 - Completo: Encuentra solución si existe (y el espacio es finito).
 - Óptimo: Garantiza encontrar el camino más corto (en número de movimientos)
   porque el coste de cada paso es uniforme (1).
 - Memoria: O(b^d), donde b es el factor de ramificación y d la profundidad.
            Suele consumir mucha memoria en problemas grandes.
"""

from collections import deque
from typing import Dict, List, Tuple, Optional, Set

from sokoban.game_state import GameState
from sokoban.sokoban_rules import successors


def bfs_solve(initial_state: GameState, max_nodes: int = 100000) -> Tuple[Optional[List[str]], int]:
    """
    Ejecuta BFS para encontrar la solución más corta en pasos.
    
    Args:
        initial_state: Estado partida.
        max_nodes: Límite de seguridad para evitar bucles infinitos en memoria.

    Returns:
        (camino, nodos_expandidos): camino es lista de movimientos ['↑', '→', ...].
    """
    # Cola FIFO para expansión por niveles
    queue = deque([initial_state])
    
    # Registro de visitados para evitar ciclos y estados repetidos
    visited: Set[GameState] = {initial_state}

    # Diccionarios para reconstruir el camino inverso (backtracking)
    parent: Dict[GameState, GameState] = {}
    move_taken: Dict[GameState, str] = {}

    nodes_expanded = 0

    while queue:
        state = queue.popleft()
        nodes_expanded += 1

        if nodes_expanded > max_nodes:
            # Se devuelve None para indicar fallo por recursos
            return None, nodes_expanded

        # Verificación temprana de victoria
        if state.is_solved():
            # Reconstrucción del camino desde la meta hasta el inicio
            path = []
            current = state
            while current in parent:
                path.append(move_taken[current])
                current = parent[current]
            path.reverse() # Invertir para orden cronológico
            return path, nodes_expanded

        # Generación de hijos
        for new_state, move_symbol in successors(state):
            if new_state not in visited:
                visited.add(new_state)
                parent[new_state] = state
                move_taken[new_state] = move_symbol
                queue.append(new_state)

    # Agotado el espacio de búsqueda sin solución
    return None, nodes_expanded
