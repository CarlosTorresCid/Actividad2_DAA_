"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Solver DFS (Profundidad)
========================================================================================

Algoritmo de Búsqueda en Profundidad (Depth-First Search) con límite.

CARACTERÍSTICAS:
 - Memoria: O(d), muy eficiente en espacio lineal respecto a la profundidad.
 - No Óptimo: La primera solución que encuentra no es necesariamente la más corta.
 - Incompleto (sin límite): Puede quedarse atrapado en ramas infinitas o cíclicas.
   Por ello implementamos un `max_depth`.
"""

from typing import List, Tuple, Optional, Set
from sokoban.game_state import GameState
from sokoban.sokoban_rules import successors


def dfs_solve(
    initial_state: GameState,
    max_depth: int = 50,
    max_nodes: int = 100000
) -> Tuple[Optional[List[str]], int]:
    """
    Ejecuta DFS iterativo (usando pila explícita) con control de profundidad.
    
    Args:
        initial_state: Configuración inicial.
        max_depth: Profundidad máxima permitida (corte).
        max_nodes: Límite de nodos explorados.

    Returns:
        (camino, nodos_expandidos)
    """
    
    # Pila LIFO: (estado, profundidad_actual, camino_acumulado)
    stack = [(initial_state, 0, [])]

    # Control de ciclos:
    # Guardamos (estado, profundidad) porque en DFS podemos llegar al mismo
    # estado por caminos de diferente longitud.
    visited: Set[Tuple[GameState, int]] = set()
    
    nodes_expanded = 0

    while stack:
        state, depth, path = stack.pop()
        nodes_expanded += 1

        if nodes_expanded > max_nodes:
            return None, nodes_expanded
        
        # Poda por profundidad
        if depth > max_depth:
            continue

        # Detección de ciclos en la rama actual
        state_id = (state, depth)
        if state_id in visited:
            continue
        visited.add(state_id)

        # Verificar objetivo
        if state.is_solved():
            return path, nodes_expanded

        # Expansión
        # Al ser una pila, los últimos añadidos se exploran primero.
        # reverse=True opcional dependiendo de si queremos priorizar u orden específico.
        children = list(successors(state))
        for new_state, move_symbol in children:
            new_path = path + [move_symbol]
            stack.append((new_state, depth + 1, new_path))

    return None, nodes_expanded
