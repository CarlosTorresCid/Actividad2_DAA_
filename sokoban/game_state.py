"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Representación del Estado
========================================================================================

Este módulo define la clase `GameState`, que representa una configuración concreta
del tablero en un instante de tiempo.

DECISIONES DE DISEÑO:
 1. Inmutabilidad (dataclass frozen):
    - Es CRÍTICO para los algoritmos de búsqueda que el estado sea hashable.
    - Permite almacenar estados en conjuntos (`visited`) y diccionarios.
    - Evita efectos colaterales al pasar el estado entre funciones recursivas.

 2. Estructura de Datos Eficiente:
    - Las cajas y objetivos se almacenan como `frozenset` de posiciones (x, y).
    - Esto permite búsquedas y comparaciones en O(1) y O(N) respectivamente,
      independientemente del orden de los elementos.
"""

from dataclasses import dataclass
from typing import List, Tuple

# Tipo alias para mejorar legibilidad: (fila, columna)
Position = Tuple[int, int]

@dataclass(frozen=True)
class GameState:
    """
    Representa un estado inmutable del juego Sokoban.
    
    Atributos:
    - grid: Matriz estática del nivel. Almacena paredes ('#'), obstáculos ('X') y suelo (' ').
            Los elementos dinámicos (jugador, cajas) se guardan aparte.
    - player: Coordenadas (fila, columna) del operador.
    - boxes: Conjunto inmutable de posiciones de las cajas.
    - goals: Conjunto inmutable de posiciones objetivo (metas).
    """
    grid: Tuple[Tuple[str, ...], ...]
    player: Position
    boxes: frozenset[Position]
    goals: frozenset[Position]

    @property
    def rows(self) -> int:
        """Número de filas del tablero."""
        return len(self.grid)

    @property
    def cols(self) -> int:
        """Número de columnas del tablero."""
        return len(self.grid[0]) if self.grid else 0

    def is_wall(self, r: int, c: int) -> bool:
        """Devuelve True si la celda es un obstáculo estructural."""
        return self.grid[r][c] in ('#', 'X')

    def in_bounds(self, r: int, c: int) -> bool:
        """Verifica que las coordenadas estén dentro de los límites del array."""
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_goal(self, pos: Position) -> bool:
        """Devuelve True si la posición es una meta."""
        return pos in self.goals

    def is_box(self, pos: Position) -> bool:
        """Devuelve True si hay una caja en la posición dada."""
        return pos in self.boxes

    def is_free(self, pos: Position) -> bool:
        """
        Determina si una celda es transitable (suelo libre y sin cajas).
        Utilizado para verificar movimientos simples.
        """
        r, c = pos
        return self.in_bounds(r, c) and not self.is_wall(r, c) and pos not in self.boxes

    def render_lines(self) -> List[str]:
        """
        Genera una representación ASCII del estado actual para depuración o UI de texto.
        
        Símbología estándar:
         - '#' Muro
         - ' ' Suelo
         - '.' Objetivo vacío
         - '$' Caja sobre suelo
         - '*' Caja sobre objetivo (¡Bien!)
         - '@' Jugador sobre suelo
         - '+' Jugador sobre objetivo
        """
        # Copiamos la base estática
        board = [[cell for cell in row] for row in self.grid]

        # 1. Dibujar Objetivos
        for (r, c) in self.goals:
            if board[r][c] == ' ':
                board[r][c] = '.'

        # 2. Dibujar Cajas (sobreescriben suelo u objetivo)
        for (r, c) in self.boxes:
            if (r, c) in self.goals:
                board[r][c] = '*'
            else:
                board[r][c] = '$'

        # 3. Dibujar Jugador (capa superior)
        pr, pc = self.player
        if (pr, pc) in self.goals:
            board[pr][pc] = '+'
        else:
            board[pr][pc] = '@'

        return ["".join(row) for row in board]

    def pretty_print(self) -> None:
        """Imprime el estado en consola."""
        for line in self.render_lines():
            print(line)
        print()

    def is_solved(self) -> bool:
        """
        Condición de victoria:
        El estado es solución si todas las cajas están sobre objetivos.
        """
        # Como usamos Sets, 'boxes <= goals' comprueba si boxes es subconjunto de goals
        # Además verificamos el tamaño para evitar falsos positivos si faltaran cajas.
        return self.boxes <= self.goals and len(self.boxes) == len(self.goals)
