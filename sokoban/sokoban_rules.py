"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Reglas de Transición
========================================================================================

Este módulo define la "Física" del juego, es decir, la función de transición T(s, a).
Dada un estado s y una acción a, determina si es válida y cuál es el estado resultante s'.

REGLAS IMPLEMENTADAS:
 1. Movimiento Simple: El jugador se desplaza a una casilla vacía adyacente.
 2. Empuje (Push): El jugador empuja una caja si la casilla DETRÁS de la caja está libre.
 3. Restricciones: No se puede atravesar muros ('#') ni obstáculos ('X'), ni empujar dos cajas a la vez.
"""

from typing import Iterable, Tuple
from .game_state import GameState

# Definición de movimientos posibles (delta_fila, delta_columna, símbolo)
MOVES = [
    (-1, 0, '↑'), # Arriba (Up)
    (1, 0, '↓'),  # Abajo (Down)
    (0, -1, '←'), # Izquierda (Left)
    (0, 1, '→'),  # Derecha (Right)
]


def apply_move(state: GameState, move: Tuple[int, int, str]) -> GameState | None:
    """
    Aplica un movimiento atómico al estado.
    
    Args:
        state: Estado actual.
        move: Tupla (dr, dc, símbolo).

    Returns:
        Un nuevo objeto GameState si el movimiento es válido, o None si es ilegal.
    """
    dr, dc, _ = move
    pr, pc = state.player
    
    # Coordenada destino del jugador
    nr, nc = pr + dr, pc + dc

    # 1. Comprobación básica de límites y muros estáticos
    if not state.in_bounds(nr, nc) or state.is_wall(nr, nc):
        return None

    # 2. CASO A: Movimiento libre (la casilla destino NO tiene caja)
    if (nr, nc) not in state.boxes:
        return GameState(
            grid=state.grid,
            player=(nr, nc),
            boxes=state.boxes, # Las cajas no cambian
            goals=state.goals
        )

    # 3. CASO B: Empujar caja
    # La casilla destino tiene caja, verificamos la casilla siguiente (detrás de la caja)
    br, bc = nr + dr, nc + dc

    # No se puede empujar si detrás hay muro, fuera de límites u OTRA caja
    if not state.in_bounds(br, bc) or state.is_wall(br, bc) or (br, bc) in state.boxes:
        return None

    # Movimiento válido: actualizamos posición de la caja empujada
    # Usamos conjuntos inmutables, así que creamos uno nuevo
    new_boxes = set(state.boxes)
    new_boxes.remove((nr, nc)) # Quitamos caja de donde estaba
    new_boxes.add((br, bc))    # Ponemos caja en nueva posición

    return GameState(
        grid=state.grid,
        player=(nr, nc),       # El jugador ocupa el lugar donde estaba la caja
        boxes=frozenset(new_boxes),
        goals=state.goals
    )


def successors(state: GameState) -> Iterable[Tuple[GameState, str]]:
    """
    Función generadora de sucesores para los algoritmos de búsqueda.
    Expande el nodo actual generando todos los estados alcanzables en 1 paso.

    Yields:
        Tuples (nuevo_estado, etiqueta_accion)
        
        Etiquetas:
        - Flecha simple ('↑') para caminar.
        - Flecha doble ('↑↑') para indicar empuje de caja (útil para visualización/coste).
    """
    for dr, dc, sym in MOVES:
        pr, pc = state.player
        nr, nc = pr + dr, pc + dc

        # Optimización temprana: si es muro, descartamos inmediatamente
        if not state.in_bounds(nr, nc) or state.is_wall(nr, nc):
            continue

        # Lógica bifurcada para etiquetado correcto (caminar vs empujar)
        
        # Si NO hay caja, es un movimiento de caminar
        if (nr, nc) not in state.boxes:
            new_state = apply_move(state, (dr, dc, sym))
            if new_state is not None:
                yield new_state, sym
            continue

        # Si HAY caja, intentamos empujar
        # Verificamos casilla de tras de la caja
        br, bc = nr + dr, nc + dc
        # Chequeo rápido de bloqueo de empuje
        if not state.in_bounds(br, bc) or state.is_wall(br, bc) or (br, bc) in state.boxes:
            continue

        new_state = apply_move(state, (dr, dc, sym))
        if new_state is not None:
            # Convención: Doble flecha indica esfuerzo/empuje
            yield new_state, sym + sym
