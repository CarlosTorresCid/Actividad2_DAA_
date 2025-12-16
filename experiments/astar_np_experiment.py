"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - NP vs P (Búsqueda vs Verificación)
========================================================================================

Este experimento ilustra una propiedad fundamental de los problemas NP:
 "Es difícil encontrar una solución (Coste Exponencial), pero es fácil verificarla (Coste Polinomial)".

METODOLOGÍA:
 1. Generamos niveles de dificultad creciente.
 2. Medimos el tiempo que tarda A* en encontrar la solución (Búsqueda).
 3. Medimos el tiempo que tarda el sistema en simular esa solución y comprobar que gana (Verificación).
 
RESULTADOS ESPERADOS:
 - Curva de Búsqueda: Crece exponencialmente con la dificultad.
 - Curva de Verificación: Crece linealmente con la longitud de la solución.
"""

import sys
import os
import time
from statistics import mean
import matplotlib.pyplot as plt

# Hack para paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sokoban.level_generator import generate_level
from sokoban.parser import load_level
from sokoban.sokoban_rules import apply_move
from solver.astar_solver import a_star_solve


def verify_solution(initial_state, moves):
    """
    Verificador determinista de soluciones.
    Complejidad: O(L) donde L es la longitud de la solución.
    """
    state = initial_state
    
    # Mapeo de símbolos
    sym_map = {
        '↑': (-1, 0, '↑'), '↓': (1,0,'↓'), 
        '←': (0,-1,'←'), '→': (0,1,'→')
    }
    
    for m in moves:
        # Extraer flecha base (m puede ser '↑↑')
        base_arrow = m[0]
        if base_arrow not in sym_map: return False
        
        move_tuple = sym_map[base_arrow]
        state = apply_move(state, move_tuple)
        
        if state is None: return False # Movimiento ilegal

    return state.is_solved()


def run_experiment():
    EPISODES = 10
    RUNS_PER_EPISODE = 10  # Reducido para pruebas rápidas
    
    # Configuración de Dificultad
    base_n = 8
    step_n = 2
    base_scramble = 20
    step_scramble = 6

    # Datos para ploteo
    search_times = []
    verify_times = []
    expanded_nodes = []
    difficulties = []

    print(f"Calculando {EPISODES} puntos de datos...")

    for ep in range(EPISODES):
        n = base_n + ep * step_n
        scramble = base_scramble + ep * step_scramble
        difficulties.append(scramble)
        
        print(f"Episodio {ep+1}/{EPISODES} (Grid {n}x{n}, Scramble {scramble})")

        # Acumuladores para media
        ep_search_t = []
        ep_verify_t = []
        ep_nodes = []

        seed = 0
        valid_samples = 0
        
        while valid_samples < RUNS_PER_EPISODE:
            # 1. Generar
            level = generate_level(n, seed=seed, scramble_steps=scramble)
            
            with open("_np_test.tmp", "w", encoding="utf-8") as f: f.write(level)
            state = load_level("_np_test.tmp")
            
            # 2. Buscar (NP - Hard)
            t0 = time.perf_counter()
            sol, nodes = a_star_solve(state, max_nodes=50000) # Cutoff agresivo
            t1 = time.perf_counter()
            
            if sol is None:
                # Si A* falla por cutoff, la muestra no es válida para comparar tiempos
                seed += 1
                continue
                
            # 3. Verificar (P - Easy)
            t2 = time.perf_counter()
            ok = verify_solution(state, sol)
            t3 = time.perf_counter()
            
            if not ok:
                print(" [!] ALERTA: Solución inválida detectada.")
            
            ep_search_t.append(t1 - t0)
            ep_verify_t.append(t3 - t2)
            ep_nodes.append(nodes)
            
            valid_samples += 1
            seed += 1

        # Agregar medias
        search_times.append(mean(ep_search_t))
        verify_times.append(mean(ep_verify_t))
        expanded_nodes.append(mean(ep_nodes))

    # Limpieza
    if os.path.exists("_np_test.tmp"): os.remove("_np_test.tmp")

    # ------------------
    # VISUALIZACIÓN
    # ------------------
    fig, ax1 = plt.subplots(figsize=(10, 6))

    color = 'tab:blue'
    ax1.set_xlabel('Dificultad (Pasos de Scramble)')
    ax1.set_ylabel('Tiempo Búsqueda (s)', color=color)
    ax1.plot(difficulties, search_times, color=color, marker='o', label="Tiempo Búsqueda (A*)")
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.set_yscale("log") # La búsqueda escala exponencialmente

    ax2 = ax1.twinx()  # Segundo eje Y compartido
    color = 'tab:green'
    ax2.set_ylabel('Tiempo Verificación (s)', color=color)
    ax2.plot(difficulties, verify_times, color=color, marker='x', linestyle='--', label="Tiempo Verificación")
    ax2.tick_params(axis='y', labelcolor=color)
    # La verificación suele ser tan rápida que lineal se ve plana, pero es polinomial baja

    plt.title("Asimetría NP: Coste de búsqueda vs verificación de la solución")
    fig.tight_layout()
    
    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "complexity_asymmetry.png")
    
    plt.savefig(out_path, dpi=150)
    print(f"Gráfica guardada en {out_path}")


if __name__ == "__main__":
    run_experiment()
