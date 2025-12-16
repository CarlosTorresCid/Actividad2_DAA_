"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Post-procesado y Obstáculos
========================================================================================

Este módulo permite modificar niveles existentes añadiendo complejidad sin romper su validez.
Su función principal es inyectar obstáculos ('X') en el mapa garantizando que la solución
original siga siendo válida.

TÉCNICA DE INYECCIÓN SEGURA:
 1. Se calcula el conjunto de "Celdas Críticas": todas las casillas que el jugador
    o la caja tocan durante la ejecución de la solución conocida.
 2. Se seleccionan aleatoriamente celdas vacías que NO sean críticas.
 3. Se convierten en obstáculos.
"""

import random
from typing import List, Tuple, Set

# Definición de tipos y constantes locales para independencia
Position = Tuple[int, int]
EMPTY, WALL, OBSTACLE = ' ', '#', 'X'
GOAL, PLAYER, BOX = '.', '@', '$'
BOX_ON_GOAL, PLAYER_ON_GOAL = '*', '+'

MOVE_DELTA = {
    '↑': (-1, 0), '↓': (1, 0), '←': (0, -1), '→': (0, 1), # Flechas visuales
    'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1), # Notación estándar
}

def parse_level_light(level_text: str):
    """Parsea el nivel a una estructura mutable simple (matriz de caracteres)."""
    grid = [list(line) for line in level_text.splitlines()]
    player = box = goal = None

    for r in range(len(grid)):
        for c in range(len(grid[r])):
            ch = grid[r][c]
            # Normalizar celdas compuestas
            if ch in (PLAYER, PLAYER_ON_GOAL):
                player = (r, c)
            if ch in (BOX, BOX_ON_GOAL):
                box = (r, c)
            if ch in (GOAL, BOX_ON_GOAL, PLAYER_ON_GOAL):
                goal = (r, c)
    return grid, player, box, goal


def critical_cells(level_text: str, moves: List[str]) -> Set[Position]:
    """Identifica todas las celdas imprescindibles para la solución."""
    _, player, box, _ = parse_level_light(level_text)
    critical = {player, box} # Estado inicial es crítico

    # Simulación de la traza
    for m in moves:
        # Normalizar movimientos dobles ('↑↑' -> '↑')
        char_move = m[0]
        if char_move not in MOVE_DELTA: continue
        
        dr, dc = MOVE_DELTA[char_move]
        next_player = (player[0] + dr, player[1] + dc)
        
        # Lógica de empuje
        if next_player == box:
            box_next = (box[0] + dr, box[1] + dc)
            critical.add(box)      # Donde estaba la caja
            critical.add(box_next) # Donde va la caja
            box = box_next
            
        player = next_player
        critical.add(player) # Pisada del jugador

    return critical


def inject_obstacles_preserving_solution(level_text: str, solution_moves: List[str], k: int, seed: int = None) -> str:
    """
    Añade K obstáculos al nivel sin bloquear el camino de la solución dada.
    """
    if k <= 0: return level_text
    if seed is not None: random.seed(seed)

    grid, player, box, goal = parse_level_light(level_text)
    forbidden = critical_cells(level_text, solution_moves)
    forbidden.add(goal) # Proteger objetivo siempre

    # Buscar candidatos
    candidates = []
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0

    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            # Solo celdas vacías (suelo puro) y no críticas
            if grid[r][c] == EMPTY and (r, c) not in forbidden:
                candidates.append((r, c))

    random.shuffle(candidates)

    # Inserción
    inserted = 0
    for r, c in candidates:
        if inserted >= k: break
        grid[r][c] = OBSTACLE
        inserted += 1

    # Reconstrucción del string
    return "\n".join("".join(row) for row in grid)
