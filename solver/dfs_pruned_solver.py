"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Solver DFS con Poda (Pruning)
========================================================================================

Variante optimizada de DFS que incorpora técnicas de poda para reducir
el espacio de búsqueda inútil.

ESTRATEGIAS DE PODA:
 1. Control de Visitados Superior: Si llegamos a un estado que ya hemos visto antes
    con una profundidad MENOR o IGUAL, podamos esta rama. Esto indica que ya hemos
    encontrado una manera igual o mejor de llegar aquí, por lo que seguir es redundante.
 
 2. Branch & Bound Simple: Si ya se ha encontrado una solución de longitud L, 
    cualquier rama que supere profundidad L se poda.
"""

from typing import List, Tuple, Optional, Dict
from sokoban.game_state import GameState
from sokoban.sokoban_rules import successors


def dfs_pruned_solve(
    initial_state: GameState,
    max_depth: int = 100,
    max_nodes: int = 100000
) -> Tuple[Optional[List[str]], int]:
    
    stack = [(initial_state, 0, [])]
    
    # Diccionario: Estado -> Mejor profundidad vista hasta ahora
    # Si volvemos a ver 'estado' con profundidad >= visited[estado], lo descartamos.
    visited: Dict[GameState, int] = {} 
    
    # Para Branch & Bound (opcional, si quisiéramos encontrar la óptima con DFS)
    # Aquí lo usamos en modo "primera solución", pero mantenemos estructura
    # por si quisiéramos iterar.
    best_solution_len: Optional[int] = None
    
    nodes_expanded = 0

    while stack:
        state, depth, path = stack.pop()
        nodes_expanded += 1

        if nodes_expanded > max_nodes:
            return None, nodes_expanded

        # --- PODA 1: Profundidad Máxima ---
        if depth > max_depth:
            continue

        # --- PODA 2: Peor que solución conocida (Branch & Bound) ---
        if best_solution_len is not None and depth >= best_solution_len:
            continue

        # --- PODA 3: Estado ya alcanzado de forma más eficiente ---
        if state in visited and visited[state] <= depth:
            continue
        
        # Marcamos este estado con su profundidad actual (la mejor hasta ahora)
        visited[state] = depth

        # Verificar victoria
        if state.is_solved():
            # Al ser DFS, no necesariamente es la óptima global, pero devolvemos la primera
            best_solution_len = depth
            return path, nodes_expanded

        # Expansión
        for new_state, move_symbol in successors(state):
            new_path = path + [move_symbol]
            stack.append((new_state, depth + 1, new_path))

    return None, nodes_expanded
