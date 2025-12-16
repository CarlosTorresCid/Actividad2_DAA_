"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Heurísticas
========================================================================================

Este módulo define funciones heurísticas para estimar el coste restante hasta la solución.
Son utilizadas por algoritmos informados como A*.

NOTA DE DISEÑO:
 - Se utiliza la distancia Manhattan porque en el grid de Sokoban solo se permiten
   movimientos ortogonales (no diagonales).
 - Es una heurística 'admisible' (nunca sobreestima) para el movimiento de cajas,
   ya que una caja debe recorrer al menos su distancia Manhattan hasta el objetivo.
"""

from typing import Tuple, Dict, FrozenSet
from collections import deque
from functools import lru_cache
import math
from sokoban.game_state import GameState

def manhattan(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    """Distancia Manhattan (|dx| + |dy|) entre dos puntos."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def heuristic_boxes_to_goals(state: GameState) -> int:
    """
    Calcula una estimación del coste total sumando la distancia mínima
    de cada caja a su objetivo más cercano.
    
    Complejidad: O(Cajas * Objetivos)
    
    Esta heurística relaja el problema asumiendo que:
    1. Las cajas no chocan entre sí.
    2. El jugador puede teleportarse para empujar.
    3. No hay muros bloqueando el camino directo.
    
    A pesar de ser simple, guía efectivamente la búsqueda hacia estados
    donde las cajas están geométricamente más cerca de las metas.
    """
    total = 0
    goals = list(state.goals)

    for box in state.boxes:
        # Encontramos la meta más cercana para esta caja específica
        # (Greedy assignment simplificado)
        best_dist = min(manhattan(box, g) for g in goals)
        total += best_dist

    return total

@lru_cache(maxsize=128)
def get_distance_map(grid: Tuple[Tuple[str, ...], ...], goals: FrozenSet[Tuple[int, int]]) -> Dict[Tuple[int, int], int]:
    """
    Calcula la distancia real de empuje desde cualquier celda hasta la meta más cercana.
    Utiliza Reverse BFS (Flood Fill) desde todas las metas simultáneamente.
    
    Devuelve:
        Un diccionario (r, c) -> distancia.
        Si una celda no está en el diccionario, es inalcanzable (Deadlock estático).
    """
    rows = len(grid)
    cols = len(grid[0])
    dist_map = {}
    queue = deque()

    # Inicializar BFS desde todas las metas
    for g in goals:
        dist_map[g] = 0
        queue.append(g)
    
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    while queue:
        r, c = queue.popleft()
        current_dist = dist_map[(r, c)]

        for dr, dc in directions:
            nr, nc = r + dr, c + dc

            # Verificar límites
            if 0 <= nr < rows and 0 <= nc < cols:
                # Si es muro, no podemos pasar
                cell = grid[nr][nc]
                if cell == '#' or cell == 'X':
                    continue
                
                # Si no lo hemos visitado aún, lo añadimos
                if (nr, nc) not in dist_map:
                    dist_map[(nr, nc)] = current_dist + 1
                    queue.append((nr, nc))
    
    return dist_map

def heuristic_advanced(state: GameState) -> int:
    """
    Heurística mejorada que utiliza un mapa de distancias reales (BFS).
    
    Ventajas:
    1. Considera los muros (evita distancias Manhattan irreales).
    2. Detecta Deadlocks Estáticos: Si una caja está en una posición desde la cual
       es imposible llegar a ninguna meta (ej. esquinas), devuelve infinito.
    """
    dist_map = get_distance_map(state.grid, state.goals)
    total_dist = 0
    
    # Pre-calcular acceso al grid para velocidad
    rows = len(state.grid)
    cols = len(state.grid[0])
    
    for box in state.boxes:
        # A. Check Deadlock Estático por Inalcanzabilidad (BFS)
        if box not in dist_map:
            return float('inf')
        
        # B. Check Corner Deadlock (Esquinas)
        # Si la caja no está en una meta, y forma una esquina con las paredes, es imposible de mover.
        if box not in state.goals:
            r, c = box
            # Comprobar muros adyacentes
            # Wall Up: (r-1, c), Wall Down: (r+1, c)
            # Wall Left: (r, c-1), Wall Right: (r, c+1)
            
            # Helper para chequear muro o borde
            def is_wall_or_bound(rr, cc):
                if not (0 <= rr < rows and 0 <= cc < cols): return True # Fuera es muro
                cell = state.grid[rr][cc]
                return cell == '#' or cell == 'X'
            
            w_up = is_wall_or_bound(r-1, c)
            w_down = is_wall_or_bound(r+1, c)
            w_left = is_wall_or_bound(r, c-1)
            w_right = is_wall_or_bound(r, c+1)
            
            # Esquina: (Arriba O Abajo) Y (Izquierda O Derecha)
            if (w_up or w_down) and (w_left or w_right):
                 return float('inf')

        total_dist += dist_map[box]

    return total_dist
