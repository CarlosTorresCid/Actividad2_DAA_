"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Solver Basado en Recompensas (RL Style)
========================================================================================

Este módulo implementa una variante de búsqueda inspirada en Aprendizaje por Refuerzo.
En lugar de minimizar puramente un coste, buscamos MAXIMIZAR una RECOMPENSA acumulada.

CONCEPTO:
 Definimos una función de Recompensa R(s):
  - (+100) Puntos masivos por colocar una caja en su objetivo.
  - (-Dist) Penalización gradual proporcional a la distancia a las metas (shaping).

 ADAPTACIÓN A BÚSQUEDA (A*):
 Para usar las estructuras estándar de A* (Min-Heap), transformamos el problema:
   Maximizar Reward(s)  <==>  Minimizar (Coste - Reward(s))
   Prioridad = LongitudCamino - Reward(s)

 Esto incentiva caminos cortos (bajo coste) que logren objetivos rápidamente (alta recompensa).
"""

from typing import List, Tuple, Optional, Set, Dict
import heapq
from itertools import count

from sokoban.game_state import GameState
from sokoban.sokoban_rules import successors

def calculate_reward(state: GameState) -> int:
    """
    Función de evaluación de recompensa R(s).
     +100: Por cada caja situada correctamente.
     -MinDist: Penalización por lejanía (Distance Shaping) para guiar el gradiente.
    """
    total_reward = 0
    targets = state.goals
    
    for bx, by in state.boxes:
        if (bx, by) in targets:
            # Gran incentivo por completar un sub-objetivo
            total_reward += 100
        else:
            # Penalización suave: Distancia Manhattan a la meta más cercana
            min_dist = float('inf')
            for tx, ty in targets:
                dist = abs(bx - tx) + abs(by - ty)
                if dist < min_dist:
                    min_dist = dist
            
            if min_dist != float('inf'):
                total_reward -= min_dist
            
    return total_reward

def reward_solve(initial_state: GameState, max_nodes: int = 100000) -> Tuple[Optional[List[str]], int]:
    """
    Solver híbrido Greedy/A* maximizador de recompensas.
    """
    tie_counter = count()
    
    # Priority Queue: (prioridad_inversa, path_len, tie, state)
    # Queremos MAXIMIZAR reward, así que en un Min-Heap usamos NEGATIVO.
    # Además penalizamos caminos largos.
    # Priority = path_length - reward
    
    start_reward = calculate_reward(initial_state)
    start_priority = 0 - start_reward
    
    open_heap = []
    heapq.heappush(open_heap, (start_priority, 0, next(tie_counter), initial_state))
    
    # Set de visitados simple (tipo Graph Search)
    visited: Set[GameState] = {initial_state}
    parent: Dict[GameState, GameState] = {}
    move_taken: Dict[GameState, str] = {}
    
    nodes_expanded = 0
    
    while open_heap:
        _, path_len, _, state = heapq.heappop(open_heap)
        nodes_expanded += 1
        
        if nodes_expanded > max_nodes:
            return None, nodes_expanded
            
        if state.is_solved():
            # Reconstrucción
            path = []
            current = state
            while current in parent:
                path.append(move_taken[current])
                current = parent[current]
            path.reverse()
            return path, nodes_expanded
        
        for new_state, move_symbol in successors(state):
            if new_state not in visited:
                visited.add(new_state)
                parent[new_state] = state
                move_taken[new_state] = move_symbol
                
                # Cálculo de la nueva prioridad compuesta
                new_path_len = path_len + 1
                new_reward = calculate_reward(new_state)
                
                # Fórmula de "Energía": Más largo es malo (+), Más reward es bueno (-)
                new_priority = new_path_len - new_reward
                
                heapq.heappush(open_heap, (new_priority, new_path_len, next(tie_counter), new_state))
                
    return None, nodes_expanded
