"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Análisis Experimental Comparativo
========================================================================================

Este script realiza una batería de pruebas automatizada para comparar el rendimiento
de los distintos algoritmos de búsqueda implementados.

EXPERIMENTOS:
 1. Comparativa Clásica: BFS vs DFS vs DFS-Poda vs A*.
    - Muestra cómo los algoritmos no informados (BFS/DFS) explotan exponencialmente.
    - Demuestra la eficacia de A* y las podas.
 
 2. A* vs Reward-Solver:
    - Compara la heurística estándar (Distancia Cajas-Meta) vs Enfoque RL (Recompensas).

RESULTADOS:
 - Se generan gráficos en `experiments/results/` mostrando Nodos Expandidos vs Dificultad.
 - Se visualiza la explosión combinatoria en escala logarítmica.
"""

import sys
import os
import time
import math
from statistics import mean
import matplotlib.pyplot as plt

# ------------------------------------------------------------
# Configuración del Entorno (Path Hacking)
# ------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sokoban.level_generator import generate_level
from sokoban.parser import load_level
from solver.dfs_solver import dfs_solve
from solver.dfs_pruned_solver import dfs_pruned_solve
from solver.bfs_solver import bfs_solve
from solver.astar_solver import a_star_solve
from solver.reward_solver import reward_solve


# ------------------------------------------------------------
# Parámetros del Experimento
# ------------------------------------------------------------
EPISODES = 50       # Número de episodios (niveles de dificultad)
RUNS_PER_EPISODE = 10 # Ejecuciones para promediar por episodio
BASE_N = 8          # Tamaño inicial del tablero
STEP_N = 1          # Incremento de tamaño por episodio

BASE_SCRAMBLE = 50  # Dificultad inicial (pasos de mezcla)
STEP_SCRAMBLE = 10  # Incremento agresivo de dificultad

MAX_NODES = 100_000 # Límite de seguridad (Cutoff)


# Diccionarios de Solvers (Nombre -> Lambda)
SOLVERS_CLASSIC = {
    "BFS": lambda s: bfs_solve(s, max_nodes=MAX_NODES),
    "DFS": lambda s: dfs_solve(s, max_nodes=MAX_NODES),
    "DFS+Poda": lambda s: dfs_pruned_solve(s, max_nodes=MAX_NODES),
    "A*": lambda s: a_star_solve(s, max_nodes=MAX_NODES),
}

SOLVERS_RL_VS_ASTAR = {
    "A*": lambda s: a_star_solve(s, max_nodes=MAX_NODES),
    "Reward (RL)": lambda s: reward_solve(s, max_nodes=MAX_NODES),
}


def run_experiment(solvers_dict):
    """
    Ejecuta el bucle principal de pruebas.
    Para cada 'episodio' de dificultad, genera RUNS_PER_EPISODE niveles,
    ejecuta los solvers y almacena la media de nodos/tiempo.
    """
    results = {
        name: {"nodes": [], "time": []}
        for name in solvers_dict
    }

    for ep in range(EPISODES):
        n = BASE_N + ep * STEP_N
        scramble = BASE_SCRAMBLE + ep * STEP_SCRAMBLE
        
        print(f"\n[Episodio {ep:02d}] Grid {n}x{n} | Complejidad {scramble} | {RUNS_PER_EPISODE} ejecuciones...")

        # Acumuladores temporales para el episodio actual
        ep_stats = {name: {"nodes": [], "time": []} for name in solvers_dict}

        for run in range(RUNS_PER_EPISODE):
            # Variar semilla para cada ejecución dentro del mismo nivel de dificultad
            # Reintentar generación si sale un nivel trivial (ya resuelto)
            retry_offset = 0
            while True:
                run_seed = (ep * 1000) + run + retry_offset
                level_text = generate_level(difficulty=5, seed=run_seed, n=n, scramble_steps=scramble)

                tmp_file = "_exp_tmp.txt"
                with open(tmp_file, "w", encoding="utf-8") as f:
                    f.write(level_text)
                state_base = load_level(tmp_file)
                
                if not state_base.is_solved():
                    break
                
                retry_offset += 1

            # Ejecutar cada solver sobre este nivel específico
            for name, solver_func in solvers_dict.items():
                try:
                    start_t = time.perf_counter()
                    solution, nodes = solver_func(state_base)
                    end_t = time.perf_counter()
                    elapsed = end_t - start_t

                    if solution is not None:
                        ep_stats[name]["nodes"].append(nodes)
                        ep_stats[name]["time"].append(elapsed)
                except Exception:
                    pass # Ignorar fallos catastróficos para la media


            # Feedback de progreso ligero (sin spam)
            print(f"  > Run {run+1}/{RUNS_PER_EPISODE} completado.", end="\r")

        # Calcular y guardar medias del episodio
        for name in solvers_dict:
            nodes_list = ep_stats[name]["nodes"]
            time_list = ep_stats[name]["time"]

            if nodes_list:
                results[name]["nodes"].append(mean(nodes_list))
                results[name]["time"].append(mean(time_list))
            else:
                # Si fallaron todas las ejecuciones, guardamos NaN
                results[name]["nodes"].append(math.nan)
                results[name]["time"].append(math.nan)

    # Limpieza
    if os.path.exists("_exp_tmp.txt"):
        os.remove("_exp_tmp.txt")

    return results


def moving_average(values, window=5):
    """Suavizado de curvas para visualizar tendencias."""
    result = []
    for i in range(len(values)):
        start_idx = max(0, i - window + 1)
        chunk = [v for v in values[start_idx : i+1] if not math.isnan(v)]
        if chunk:
            result.append(sum(chunk) / len(chunk))
        else:
            result.append(math.nan)
    return result


def plot_results(results, filename="comparativa.png", title="Resultados"):
    """
    Genera gráficos comparativos usando Matplotlib.
    Guarda el resultado en experiments/results/
    """
    fig, axes = plt.subplots(2, 1, figsize=(10, 10), sharex=True)

    # 1. Datos Crudos (Scatter/Line)
    for name, data in results.items():
        axes[0].plot(data["nodes"], marker='o', label=name, alpha=0.7)

    axes[0].set_yscale("log") # ¡Crucial para ver diferencias exponenciales!
    axes[0].set_ylabel("Nodos Expandidos (Log)")
    axes[0].set_title(f"{title} - Datos Crudos")
    axes[0].grid(True, which="both", linestyle="--", alpha=0.5)
    axes[0].legend()

    # 2. Tendencia Suavizada
    for name, data in results.items():
        smooth = moving_average(data["nodes"])
        axes[1].plot(smooth, marker='', linewidth=2, label=name)

    axes[1].set_yscale("log")
    axes[1].set_xlabel("Nivel de Dificultad (Episodio)")
    axes[1].set_ylabel("Nodos Expandidos (Log - Media Móvil)")
    axes[1].set_title(f"{title} - Tendencia")
    axes[1].grid(True, which="both", linestyle="--", alpha=0.5)

    plt.tight_layout()
    
    # Guardado
    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, filename)
    
    plt.savefig(out_path, dpi=150)
    print(f"\n[GRÁFICO] Guardado en: {out_path}")
    # plt.show() # Deshabilitado para automatización


if __name__ == "__main__":
    print("===========================================================")
    print(" EXPERIMENTO 1: Comparativa de Algoritmos Clásicos")
    print("===========================================================")
    res_classic = run_experiment(SOLVERS_CLASSIC)
    plot_results(res_classic, filename="multisolver_comparison.png", title="Clásicos: BFS vs DFS vs A*")

    print("\n===========================================================")
    print(" EXPERIMENTO 2: A* vs Reward Solver (RL)")
    print("===========================================================")
    res_rl = run_experiment(SOLVERS_RL_VS_ASTAR)
    plot_results(res_rl, filename="astar_vs_reward_comparison.png", title="Heurísticas: A* vs Reward")
