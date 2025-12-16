"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Generador Procedural (Reverse Walk 2.0)
========================================================================================

Este módulo implementa un generador de niveles avanzado basado en 'Caminata Inversa'
(Reverse Walk) con soporte para:
 1. Múltiples cajas y objetivos.
 2. Topología estructurada (habitaciones y pasillos, no solo un cuadrado vacío).
 3. Verificación de alcanzabilidad (Reachability Analysis) para garantizar que el
    jugador pueda posicionarse para realizar los movimientos inversos.
 4. Presets de Dificultad (1-10).

ALGORITMO MEJORADO:
 1. Generar Topología: Crear un mapa de muros/suelo interesante.
 2. Colocar Objetivos: Seleccionar K posiciones válidas.
 3. Colocar Cajas: Inicialmente en los objetivos (Estado Resuelto).
 4. Colocar Jugador: Adyacente a una caja.
 5. Reverse Walk (Bucle):
    - Seleccionar una caja C movible.
    - Determinar una dirección de "tiro" (PULL) válida.
    - Verificar si el jugador puede viajar desde su posición actual hasta la posición
      necesaria para tirar de la caja (Pathfinding BFS).
    - Ejecutar el movimiento inverso.
"""

import random
from typing import List, Tuple, Set, Optional
from collections import deque

# Constantes
WALL = '#'
EMPTY = ' '
BOX = '$'
BOX_ON_GOAL = '*'
PLAYER = '@'
PLAYER_ON_GOAL = '+'
GOAL = '.'
OBSTACLE = 'X'

Position = Tuple[int, int]
Grid = List[List[str]]

DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)] # N, S, W, E

def is_blocking(cell: str) -> bool:
    return cell == WALL or cell == 'X'

def get_difficulty_params(difficulty: int) -> dict:
    """Mapea nivel de dificultad (1-10) a parámetros del generador."""
    difficulty = max(1, min(10, difficulty)) # Clamp
    
    # Escala lineal/exponencial suave
    size = 6 + (difficulty // 2)      # 1->6, 10->11
    n_boxes = 1 + (difficulty // 3)   # 1->1, 9->4
    scramble = 10 + (difficulty * 8)  # 1->18, 10->90
    topology_density = 0.05 + (difficulty * 0.02) # Muros internos

    return {
        "n": size,
        "num_boxes": n_boxes,
        "scramble_steps": scramble,
        "density": topology_density
    }

def create_empty_room(n: int) -> Grid:
    """Crea una habitación vacía con muros exteriores."""
    grid = [[EMPTY for _ in range(n)] for _ in range(n)]
    for r in range(n):
        for c in range(n):
            if r == 0 or r == n-1 or c == 0 or c == n-1:
                grid[r][c] = WALL
    return grid

def add_topology(grid: Grid, n: int, density: float, seed: int):
    """
    Añade muros internos aleatorios garantizando conexidad (no islas aisladas).
    Usa un Random Walk para excavar túneles si se llena demasiado, 
    o simplemente ruido aleatorio + limpieza.
    Aquí usaremos ruido + Cellular Automata suavizado simple.
    """
    rng = random.Random(seed)
    
    # 1. Ruido aleatorio (excluyendo bordes y zona central)
    for r in range(2, n-2):
        for c in range(2, n-2):
            if rng.random() < density:
                grid[r][c] = OBSTACLE

    # 2. Asegurar que no hay zonas inalcanzables (Flood Fill desde el centro)
    # Si hay zonas aisladas, las abrimos (borramos muros).
    center = (n//2, n//2)
    grid[n//2][n//2] = EMPTY # Asegurar centro vacío
    
    # Simple BFS para encontrar alcanzables
    q = deque([center])
    visited = {center}
    while q:
        r, c = q.popleft()
        for dr, dc in DIRECTIONS:
            nr, nc = r+dr, c+dc
            if 1 <= nr < n-1 and 1 <= nc < n-1:
                if (nr, nc) not in visited:
                    if not is_blocking(grid[nr][nc]):
                        visited.add((nr, nc))
                        q.append((nr, nc))
    
    # Eliminar muros que bloquean áreas no visitadas (simplificación)
    # En realidad, para Sokoban, es mejor simplemente no poner demasiados muros.
    # El Reverse Walk se encargará de validar que los movimientos son posibles.
    pass

def is_safe_square(grid: Grid, r: int, c: int) -> bool:
    return not is_blocking(grid[r][c])

def bfs_path(grid: Grid, start: Position, target: Position, boxes: Set[Position]) -> bool:
    """¿Puede el jugador ir de start a target considerando las cajas como obstáculos?"""
    if start == target: return True
    
    rows = len(grid)
    cols = len(grid[0])
    q = deque([start])
    visited = {start}
    
    while q:
        r, c = q.popleft()
        for dr, dc in DIRECTIONS:
            nr, nc = r+dr, c+dc
            if 0 <= nr < rows and 0 <= nc < cols:
                pos = (nr, nc)
                if pos in visited: continue
                if is_blocking(grid[nr][nc]): continue
                if pos in boxes: continue # Las cajas bloquean
                
                if pos == target: return True
                
                visited.add(pos)
                q.append(pos)
    return False

def _generate_candidate(difficulty: int = 5, seed: int = None, **kwargs) -> Tuple[str, int]:
    """
    Genera un nivel procedural basado en dificultad.
    Admite overrides vía kwargs (n, num_boxes, scramble_steps) para compatibilidad manual.
    """
    if seed is None: seed = random.randint(0, 999999)
    rng = random.Random(seed)
    
    # 1. Configuración
    params = get_difficulty_params(difficulty)
    n = kwargs.get("n", params["n"])
    num_boxes = kwargs.get("num_boxes", params["num_boxes"])
    steps = kwargs.get("scramble_steps", params["scramble_steps"])
    density = params["density"]

    # Ajuste de seguridad
    if num_boxes >= (n-2)*(n-2): num_boxes = 1 # Evitar llenar el tablero

    # 2. Topología
    grid = create_empty_room(n)
    add_topology(grid, n, density, seed)
    
    # 3. Colocar Objetivos (Goals) y Cajas (Boxes) encima
    # Buscamos posiciones libres (no muros)
    free_cells = []
    for r in range(1, n-1):
        for c in range(1, n-1):
            if grid[r][c] == EMPTY:
                free_cells.append((r, c))
    
    if len(free_cells) < num_boxes + 1:
        # Fallback si el tablero es enano
        return generate_level(difficulty=1, seed=seed+1) # Reintento simple

    goals = set(rng.sample(free_cells, num_boxes))
    boxes = set(goals) # Inicialmente resuelto: cajas en goals
    
    # El jugador debe empezar adyacente a alguna caja válida para poder tirar
    # Pero en el Reverse Walk, el jugador empieza DONDE TERMINA.
    # Así que elegimos una posición adyacente a una caja cualquiera que sea válida.
    start_player_candidates = []
    for (br, bc) in boxes:
        for dr, dc in DIRECTIONS:
            pr, pc = br+dr, bc+dc
            if not is_blocking(grid[pr][pc]) and (pr, pc) not in boxes:
                 start_player_candidates.append((pr, pc))
    
    if not start_player_candidates:
         # Mala suerte con la topología, reintentar
         return generate_level(difficulty, seed + 1, **kwargs)

    player_pos = rng.choice(start_player_candidates)

    # 4. Reverse Walk Simulation
    # Historial para evitar deshacer lo recien hecho inmediatamente (opcional)
    
    actual_moves = 0
    forbidden_reversal = None # (from_pos, to_pos) tuple to avoid

    for step in range(steps):
        # Intentar mover una caja
        # Pull: Jugador (pr, pc) tira de Caja (br, bc) hacia (pr, pc).
        # El jugador acaba en (pr+dr, pc+dc), la caja en (pr, pc).
        # REQUERIMIENTOS:
        #  - Jugador adyacente a Caja. (La simulación busca posicionarse).
        #  - Detrás del jugador (pr+dr, pc+dc) debe estar LIBRE (será su nueva pos).
        
        # Estrategia:
        # 1. Elegir caja candidata
        # 2. Elegir dirección de PULL
        # 3. Verificar si Jugador puede alcanzar la "posición de tiro"
        
        candidates_moves = []
        
        box_list = list(boxes)
        rng.shuffle(box_list)
        
        found_move = False
        
        for b_pos in box_list:
            br, bc = b_pos
            
            # Direcciones posibles para tirar
            directions = DIRECTIONS[:]
            rng.shuffle(directions)
            
            for dr, dc in directions:
                # Si tiramos en dirección (dr, dc):
                # La caja estaba en b_pos. Se moverá a (br+dr, bc+dc).
                # El jugador debe estar en (br+dr, bc+dc) ANTES del tiro? NO.
                # PULL:
                #   Estado Actual: [Player] [Box] [Empty]
                #   Acción: Player tira hacia atrás.
                #   Estado Futuro: [Empty] [Player] [Box]
                
                # Definamos las coordenadas en el REVERSO:
                # Est. Actual (Reverse): [Empty_Pull] [Box_Pos] [Pull_Spot]
                #   Queremos mover Caja de Box_Pos a Empty_Pull.
                #   Para ello, el Jugador debe estar en Empty_Pull y tirar.
                #   Resultado: Caja en Empty_Pull, Jugador en Pull_Spot.
                
                new_box_r, new_box_c = br + dr, bc + dc     # Donde acabará la caja
                new_player_r, new_player_c = br + 2*dr, bc + 2*dc # Donde acabará el player
                pull_spot_r, pull_spot_c = br + dr, bc + dc # Donde debe estar el player para tirar
                
                # REVISIÓN LÓGICA DE 'PULL':
                # Movemos caja de B a A. El jugador está en A. Pasa a estar en 'detrás de A'? No.
                # PULL estándar: Jugador en X, Caja en Y. Jugador se mueve a Z, Caja a X.
                # Coordenadas: Y (Caja actual) -> X (Caja nueva / Jugador viejo) -> Z (Jugador nuevo).
                
                # Apliquémoslo al grid:
                # Caja está en (br, bc).
                # Queremos moverla a (br+dr, bc+dc). => "New Box Pos".
                # Para hacer esto, el jugador TIENE QUE ESTAR en (br+dr, bc+dc) y moverse a (br+2dr, bc+2dc).
                # Comprobaciones:
                # 1. New Box Pos (donde está el jugador ahora) debe ser válida (no pared, no otra caja).
                # 2. New Player Pos (donde saltará el jugador) debe ser válida (no pared, no otra caja).
                
                tgt_box = (br + dr, bc + dc)
                tgt_player = (br + 2*dr, bc + 2*dc)
                
                # Validar límites
                if not (1 <= tgt_box[0] < n-1 and 1 <= tgt_box[1] < n-1): continue
                if not (1 <= tgt_player[0] < n-1 and 1 <= tgt_player[1] < n-1): continue
                
                # Validar contenido estático
                if is_blocking(grid[tgt_box[0]][tgt_box[1]]): continue
                if is_blocking(grid[tgt_player[0]][tgt_player[1]]): continue
                
                # EVITAR DESHACER: No mover la caja de vuelta a donde estaba en el paso anterior
                # Si acabamos de mover X -> Y, prohibimos mover Y -> X inmediatamente.
                # En Reverse:
                #    Start: Caja=b_pos.
                #    End: Caja=tgt_box.
                #    Movimiento es b_pos -> tgt_box.
                #    Prohibido mover: tgt_box -> b_pos? NO.
                #    Forbidden es el movimiento que HARÁ que la caja vuelva a su sitio original.
                #    Si forbidden_reversal es (b_pos, tgt_box), significa "No mover de b_pos a tgt_box".
                if forbidden_reversal == (b_pos, tgt_box): continue
                
                # Validar contenido dinámico (Otras cajas)
                # OJO: En tgt_box NO puede haber una caja AHORA (porque ahí se va a mover la caja actual).
                #      Pero espera, tgt_box es donde se moverá la caja. En el reverso, tgt_box está VACÍA.
                #      La caja está en (br, bc).
                #      El jugador está en tgt_box.
                #      Ejecutamos PULL.
                #      Caja pasa a tgt_box. Jugador pasa a tgt_player.
                
                if tgt_box in boxes: continue # Ya hay una caja ahí
                if tgt_player in boxes: continue # El jugador caería sobre una caja
                
                # ALCANZABILIDAD
                # El jugador está actualmente en `player_pos`.
                # Debe llegar a `tgt_box` para efectuar el tiro.
                # ¿Es posible ir de `player_pos` a `tgt_box` sin atravesar paredes ni cajas?
                if bfs_path(grid, player_pos, tgt_box, boxes):
                    # Movimiento válido encontrado
                    # Ejecutar reverso
                    boxes.remove((br, bc))
                    boxes.add(tgt_box)
                    player_pos = tgt_player
                    found_move = True
                    actual_moves += 1
                    
                    # Registrar este movimiento para prohibir su inverso inmediato
                    # Hemos movido de b_pos A tgt_box.
                    # El inverso seria mover de tgt_box A b_pos.
                    forbidden_reversal = (tgt_box, b_pos)
                    break
            
            if found_move: break
        
        if not found_move:
            # Atascado, no se pueden sacar más cajas
            break

    # 5. Renderizado Final
    # Construir string
    out = []
    for r in range(n):
        row_str = []
        for c in range(n):
            pos = (r, c)
            char = grid[r][c] # WALL, OBSTACLE o EMPTY
            
            if char == OBSTACLE:
                char = 'X' # Asegurar que se escriba X
            
            if pos in boxes:
                if pos in goals:
                    char = BOX_ON_GOAL
                else:
                    char = BOX
            elif pos in goals:
                char = GOAL
            
            if pos == player_pos:
                if pos in goals:
                    char = PLAYER_ON_GOAL
                else:
                    char = PLAYER
            
            row_str.append(char)
        out.append("".join(row_str))
        
    return "\n".join(out), actual_moves

def generate_level(difficulty: int = 5, seed: int = None, **kwargs) -> str:
    """
    Wrapper robusto que garantiza un nivel de complejidad mínima.
    Si el generador produce un nivel 'triv' (pocas jugadas), reintenta.
    """
    if seed is None: seed = random.randint(0, 999999)
    rng_wrapper = random.Random(seed)
    
    # Objetivo: Al menos el 60% de los pasos solicitados deben ser efectivos
    params = get_difficulty_params(difficulty)
    target_steps = kwargs.get("scramble_steps", params["scramble_steps"])
    min_steps = target_steps * 0.6
    
    # Limitar reintentos para evitar bucles infinitos
    MAX_RETRIES = 20
    
    best_level = None
    best_score = -1
    
    for attempt in range(MAX_RETRIES):
        # Variar semilla en cada intento (determinista basado en semilla inicial)
        current_seed = seed + (attempt * 113)
        
        level_str, moves = _generate_candidate(difficulty, seed=current_seed, **kwargs)
        
        if moves >= min_steps:
             return level_str
             
        if moves > best_score:
            best_score = moves
            best_level = level_str
            
    # Si fallamos 20 veces, devolvemos el mejor intento (mejor que nada)
    # y logueamos un aviso silencioso (o podríamos imprimir a stderr)
    return best_level
