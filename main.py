"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos (Grado en Ingeniería Informática)
 ACTIVIDAD:  Actividad 2 grupal - Algoritmos para problemas NP (Sokoban)
========================================================================================

DESCRIPCIÓN:
 Este script principal (`main.py`) actúa como punto de entrada para el sistema de resolución
 automática del juego Sokoban. Se ha diseñado para cumplir con los requisitos de la actividad,
 permitiendo:
 
 1. Cargar niveles desde ficheros (benchmarks clásicos).
 2. Generar niveles procedurales aleatorios con control de dificultad (1-10),
    topología estructurada y garantía de resolubilidad (Reverse Walk 2.0).
 3. Seleccionar entre múltiples algoritmos de búsqueda (BFS, DFS, A*, Reward/RL) para
    comparar su rendimiento en términos de nodos expandidos y tiempo.
 4. Visualizar la solución utilizando una interfaz gráfica basada en Pygame.

DECISIONES DE DISEÑO CLAVE:
 - Arquitectura modular: Separación clara entre `sokoban` (lógica del juego), `solver` (algoritmos)
   y `visualization` (interfaz).
 - Polimorfismo: Todos los solvers aceptan una entrada común (`GameState`) y devuelven un formato
   estandarizado (camino, métricas), facilitando la comparativa.
 - Robustez: Manejo de casos donde no existe solución o el algoritmo excede el límite de recursos.

USO (CLI):
    1. Básico (Nivel aleatorio con A*):
       python main.py --solver astar

    2. Cargar nivel específico:
       python main.py --level assets/level1.txt --solver bfs

    3. Generación Procedural Avanzada:
       python main.py --size 8 --scramble 15 --obstacles 2 --solver dfs_pruned

    4. Comparativa Total (Ejecuta todos los algoritmos):
       python main.py --solver all --render none

    5. EXPERTO (Todos los argumentos):
       Genera un nivel 10x10, semilla 42, muy mezclado (40 pasos), añade 3 obstáculos, 
       lo guarda en disco, lo resuelve con el algoritmo Reward, y graba un video.
       
        python main.py --difficulty 9 --obstacles 0 --solver reward --render record --output-video sol.mp4
"""

import argparse
import sys
from typing import Dict, Callable, Tuple, Optional, List

# --- Módulos del Proyecto ---
from sokoban.parser import load_level
from sokoban.level_generator import generate_level
from sokoban.postprocess import inject_obstacles_preserving_solution
from sokoban.game_state import GameState

# --- Algoritmos de Resolución ---
from solver.bfs_solver import bfs_solve
from solver.dfs_solver import dfs_solve
from solver.dfs_pruned_solver import dfs_pruned_solve
from solver.astar_solver import a_star_solve
from solver.reward_solver import reward_solve

# --- Visualización ---
from visualization.pygame_renderer import (
    play_solution_interactive,
    play_solution_recorded,
    play_solution_auto
)


# Definición de solvers disponibles para facilitar la escalabilidad
# Mapea: nombre_cli -> (función_solver, nombre_legible)
SOLVER_REGISTRY = {
    "bfs": (bfs_solve, "BFS (Breadth-First Search)"),
    "dfs": (dfs_solve, "DFS (Depth-First Search)"),
    "dfs_pruned": (dfs_pruned_solve, "DFS con Poda (Pruned)"),
    "astar": (a_star_solve, "A* (A-Star Euclidean/Manhattan)"),
    "reward": (reward_solve, "Heurística basada en Recompensa (RL-like)")
}


def main():
    # -------------------------------------------------------------------------
    # 1. Configuración de Argumentos (ArgParse)
    # -------------------------------------------------------------------------
    # Se utilizan argumentos de línea de comandos para permitir una ejecución flexible,
    # vital para realizar las baterías de pruebas requeridas en la memoria.
    parser = argparse.ArgumentParser(
        description="DAA Actividad 2: Sokoban Solver - Comparativa de Algoritmos"
    )

    # Entradas de Nivel
    group_input = parser.add_argument_group("Configuración del Nivel")
    group_input.add_argument("--level", type=str, default=None,
                             help="Ruta a un archivo .txt con el nivel. Si se omite, se genera uno procedural.")
    group_input.add_argument("--size", type=int, default=10,
                             help="[Procedural] Tamaño del tablero N x N (default: 10).")
    group_input.add_argument("--difficulty", type=int, default=None,
                             help="[Procedural] Nivel de dificultad (1-10). Sobrescribe size/scramble.")
    group_input.add_argument("--seed", type=int, default=123,
                             help="[Procedural] Semilla para reproducibilidad de experimentos.")
    group_input.add_argument("--scramble", type=int, default=None, 
                             help="[Procedural] Pasos de mezcla (dificultad). Mayor = más difícil.")
    group_input.add_argument("--obstacles", type=int, default=0,
                             help="[Procedural] Añadir X obstáculos extra garantizando resolubilidad.")
    group_input.add_argument("--save", type=str, default=None,
                             help="Guardar el nivel generado en un fichero.")

    # Configuración de Solver
    group_solver = parser.add_argument_group("Configuración del Solver")
    group_solver.add_argument("--solver", 
                              choices=list(SOLVER_REGISTRY.keys()) + ["all"], 
                              default="astar",
                              help="Algoritmo a utilizar. 'all' ejecuta todos para comparar.")

    # Configuración de Visualización
    group_render = parser.add_argument_group("Visualización")
    group_render.add_argument("--render", choices=["interactive", "record", "none", "auto"], default="auto",
                              help="Modo de salida: jugar, grabar video, auto o solo texto (default: auto).")
    group_render.add_argument("--output-video", type=str, default="experiments/results/solution.mp4",
                              help="Ruta para guardar el video si --render=record.")

    args = parser.parse_args()

    # -------------------------------------------------------------------------
    # 2. Inicialización del Estado (Carga o Generación)
    # -------------------------------------------------------------------------
    state: Optional[GameState] = None
    level_source_info = ""

    if args.level:
        # CASO A: Carga desde archivo
        print(f"[*] Cargando nivel desde archivo: {args.level}")
        try:
            state = load_level(args.level)
            level_source_info = f"File: {args.level}"
        except FileNotFoundError:
            print(f"[ERROR] No se encontró el archivo: {args.level}")
            sys.exit(1)
    else:
        # CASO B: Generación Procedural
        if args.difficulty:
            print(f"[*] Generando nivel procedural (Dificultad {args.difficulty}, Seed: {args.seed})...")
            level_text = generate_level(
                difficulty=args.difficulty,
                seed=args.seed
            )
            # Actualizar info para display
            level_source_info = f"Procedural Diff-{args.difficulty}"
            
        else:
            # Calcular scramble si no se especifica explícitamente
            scramble_value = args.scramble if args.scramble else args.size * 2
            print(f"[*] Generando nivel procedural {args.size}x{args.size} (Seed: {args.seed})...")
            level_text = generate_level(
                n=args.size,
                seed=args.seed,
                scramble_steps=scramble_value
            )
            level_source_info = f"Procedural {args.size}x{args.size}"

        # Si se piden obstáculos extra, los inyectamos sin romper la solución base
        if args.obstacles > 0:
            # Resolvemos primero el nivel base para saber por dónde NO poner paredes
            temp_path = "_generated_temp_base.txt"
            with open(temp_path, "w", encoding="utf-8") as f: f.write(level_text)
            base_st = load_level(temp_path)
            # Solución rápida con A* para proteger el camino
            base_sol, _ = a_star_solve(base_st)
            
            if base_sol:
                level_text = inject_obstacles_preserving_solution(
                    level_text, base_sol, k=args.obstacles, seed=args.seed
                )

        print("\n=== Vista Previa del Nivel Generado ===")
        print(level_text)
        print("=======================================\n")

        # Guardado opcional
        if args.save:
            with open(args.save, "w", encoding="utf-8") as f:
                f.write(level_text)
            print(f"[*] Nivel guardado en: {args.save}")

        # Guardamos en temporal para cargarlo uniformemente
        temp_path = "_generated_level_final.txt"
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(level_text)
        state = load_level(temp_path)
        level_source_info = f"Procedural {args.size}x{args.size}"

    # -------------------------------------------------------------------------
    # 3. Ejecución de Algoritmos (Solvers)
    # -------------------------------------------------------------------------
    
    # Determinar qué solvers ejecutar
    targets = []
    if args.solver == "all":
        targets = list(SOLVER_REGISTRY.keys())
    else:
        targets = [args.solver]

    results = {} # Almacena (camino, nodos_expandidos) por solver
    best_solution = None
    target_solver_for_viz = args.solver if args.solver != "all" else "astar" # Default visualizer for 'all'

    for name in targets:
        func, desc = SOLVER_REGISTRY[name]
        print(f"\n>>> Ejecutando Solver: {desc}")
        
        # Invocación polimórfica del solver
        # Todos cumplen la firma: (GameState) -> (List[str] | None, int)
        sol_path, nodes = func(state)
        
        results[name] = (sol_path, nodes)
        print(f"    Resultado: {'SOLUCIÓN ENCONTRADA' if sol_path else 'SIN SOLUCIÓN'}")
        print(f"    Nodos Expandidos: {nodes}")
        if sol_path:
            print(f"    Longitud Camino: {len(sol_path)}")
        
        # Guardamos la solución seleccionada para visualizar
        if name == target_solver_for_viz and sol_path:
            best_solution = sol_path

    # -------------------------------------------------------------------------
    # 4. Visualización de Resultados
    # -------------------------------------------------------------------------
    
    if args.render == "none":
        print("\n[*] Renderizado omitido (--render none).")
        return

    if not best_solution:
        print(f"\n[!] No hay solución disponible para visualizar (Solver seleccionado: {target_solver_for_viz}).")
        return

    window_title = f"Sokoban DAA - {target_solver_for_viz.upper()} - {level_source_info}"

    if args.render == "interactive":
        print(f"\n[*] Iniciando modo interactivo con solución de {target_solver_for_viz}...")
        print("    CONTROLES: [ESPACIO] Avanzar | [R] Reiniciar | [Q] Salir")
        play_solution_interactive(
            state, 
            best_solution, 
            window_title=window_title
        )

    elif args.render == "record":
        print(f"\n[*] Grabando video de la solución en: {args.output_video}")
        play_solution_recorded(
            state, 
            best_solution, 
            output_path=args.output_video,
            window_title=window_title
        )

        print("    Grabación completada.")

    elif args.render == "auto":
        print(f"\n[*] Iniciando modo automático...")
        play_solution_auto(
            state,
            best_solution,
            window_title=window_title
        )

if __name__ == "__main__":
    main()
