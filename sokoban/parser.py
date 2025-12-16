"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Parser de Niveles
========================================================================================

Este módulo se encarga de traducir archivos de texto plano (.txt) a la 
representación interna del estado (`GameState`).

FORMATO ESTÁNDAR:
 - '#' : Muro (Wall)
 - 'X' : Obstáculo temporal/fijo (relevante para variantes)
 - ' ' : Suelo vacío (Empty)
 - '.' : Objetivo (Goal)
 - '@' : Jugador sobre suelo (Player)
 - '+' : Jugador sobre objetivo (Player on Goal)
 - '$' : Caja sobre suelo (Box)
 - '*' : Caja sobre objetivo (Box on Goal)
"""

from typing import List, Set
from .game_state import GameState, Position

def load_level(path: str) -> GameState:
    """
    Lee un archivo de texto y construye el GameState inicial.
    
    Proceso de Carga:
    1. Lectura de líneas y normalización de longitud (padding con espacios).
    2. Identificación de elementos estáticos (muros, objetivos).
    3. Identificación de elementos dinámicos (jugador, cajas).
    4. Validaciones básicas (existencia de jugador, consistencia).

    Args:
        path: Ruta absoluta o relativa al archivo .txt

    Returns:
        GameState: Objeto inmutable listo para ser procesado por los solvers.
    
    Raises:
        ValueError: Si el nivel está vacío, mal formado o sin jugador.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            # Eliminar saltos de línea pero preservar espacios finales significativos
            raw_lines = [line.rstrip("\n") for line in f]
    except FileNotFoundError:
        raise FileNotFoundError(f"El archivo de nivel no existe: {path}")

    if not raw_lines:
        raise ValueError(f"El archivo '{path}' está vacío.")

    # Normalizar al ancho máximo (rectangularizar el grid)
    width = max(len(line) for line in raw_lines)
    lines = [line.ljust(width) for line in raw_lines]

    grid: List[List[str]] = []
    goals: Set[Position] = set()
    boxes: Set[Position] = set()
    player: Position | None = None

    for r, line in enumerate(lines):
        row_cells: List[str] = []
        for c, ch in enumerate(line):
            # --- Capa Estática (Grid) ---
            if ch == '#':
                row_cells.append('#')
            elif ch == 'X':
                row_cells.append('X') # Obstáculo fijo
            else:
                row_cells.append(' ') # Por defecto suelo, los objetos van encima

            # --- Capa de Objetivos ---
            if ch in ('.', '+', '*'):
                goals.add((r, c))

            # --- Capa de Objetivos Dinámicos (Cajas) ---
            if ch in ('$', '*'):
                boxes.add((r, c))

            # --- Capa del Jugador ---
            if ch in ('@', '+'):
                if player is not None:
                    raise ValueError("Nivel inválido: Se ha detectado más de un jugador.")
                player = (r, c)

        grid.append(row_cells)

    if player is None:
        raise ValueError("Nivel inválido: No se ha encontrado al jugador ('@' o '+').")

    # Construcción del estado inmutable
    state = GameState(
        grid=tuple(tuple(row) for row in grid), # Convertir a tuplas para inmutabilidad
        player=player,
        boxes=frozenset(boxes),
        goals=frozenset(goals),
    )
    return state
