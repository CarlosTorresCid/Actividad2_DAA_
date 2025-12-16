"""
========================================================================================
 ASIGNATURA: Diseño Avanzado de Algoritmos
 ACTIVIDAD:  Sokoban - Visualización (Pygame)
========================================================================================

Este módulo gestiona la representación gráfica del juego utilizando la biblioteca Pygame.
Es responsable de:
 1. Dibujar el estado el juego (Grid, Jugador, Cajas, Objetivos).
 2. Gestionar la carga de recursos gráficos (Sprites).
 3. Proveer modos de visualización:
    - Interactivo: El usuario puede avanzar paso a paso.
    - Grabación: Genera un video MP4 de la solución (requiere OpenCV).

DISEÑO ROBUSTO:
 - Si no se encuentran los archivos de imagen (sprites), el sistema hace 'fallback'
   automático a dibujo de formas geométricas simples (Rectángulos/Círculos), asegurando
   que el programa no falle por falta de 'assets'.
"""

import sys
import os
from typing import List, Tuple, Optional, Any

# Intentamos importar pygame y cv2, gestionando errores si no están instalados
try:
    import pygame
except ImportError:
    print("[ERROR] Pygame no está instalado. Ejecute 'pip install pygame'")
    sys.exit(1)

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None
    print("[WARN] OpenCV no está instalado. La grabación de video no estará disponible.")

from sokoban.game_state import GameState
from sokoban.sokoban_rules import apply_move

# Paleta de Colores de Fallback (Si no hay sprites)
COLOR_FLOOR = (230, 230, 230)
COLOR_WALL = (60, 60, 60)
COLOR_GOAL = (255, 215, 0)       # Dorado
COLOR_BOX = (139, 69, 19)        # Marrón Madera
COLOR_BOX_GOAL = (50, 205, 50)   # Verde Éxito
COLOR_PLAYER = (30, 144, 255)    # Azul
COLOR_BG = (20, 20, 20)
COLOR_OBSTACLE = (128, 0, 0)     # Rojo Oscuro

# Directorio de recuros
SPRITE_DIR = os.path.join(os.path.dirname(__file__), "sprites")

class AssetManager:
    """Clase auxiliar para gestionar la carga de sprites con fallback."""
    
    def __init__(self, cell_size: int):
        self.cell_size = cell_size
        self.sprites = {}
        
        # Mapa: nombre lógico -> nombre archivo
        self.mapping = {
            "wall": "wall.png",
            "floor": "floor.png",
            "goal": "goal.png",
            "box": "box.png",
            "box_on_goal": "box_on_goal.png",
            "player": "player.png",
            "obstacle": "obstacle.png"
        }
        
    def load_sprites(self):
        """Intenta cargar imágenes. Si falla, guarda None para usar vectoriales."""
        for key, filename in self.mapping.items():
            path = os.path.join(SPRITE_DIR, filename)
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    self.sprites[key] = pygame.transform.scale(img, (self.cell_size, self.cell_size))
                except pygame.error:
                    print(f"[WARN] Error cargando imagen: {path}. Se usará color plano.")
                    self.sprites[key] = None
            else:
                self.sprites[key] = None

    def get(self, key: str) -> Optional[Any]:
        return self.sprites.get(key)


def move_symbol_to_delta(symbol: str) -> Tuple[int, int, str]:
    """Decodifica un símbolo de movimiento string a delta (dFila, dCol, sim)."""
    base = symbol[0]
    mapping = {
        '↑': (-1, 0, '↑'),
        '↓': (1, 0, '↓'),
        '←': (0, -1, '←'),
        '→': (0, 1, '→')
    }
    if base not in mapping:
        # Fallback para notación letras si fuera necesario
        return 0, 0, '?' 
    return mapping[base]


def draw_state(screen, state: GameState, cell_size: int, assets: AssetManager):
    """
    Renderiza un frame completo del estado actual.
    """
    rows, cols = state.rows, state.cols
    screen.fill(COLOR_BG)

    # Iterar sobre la cuadrícula
    for r in range(rows):
        for c in range(cols):
            x = c * cell_size
            y = r * cell_size
            rect = pygame.Rect(x, y, cell_size, cell_size)
            
            # --- Capa base: Suelo, Muro u Obstáculo ---
            cell_char = state.grid[r][c]
            
            # Suelo base (vacío) - Se dibuja siempre primero (salvo en muros, opcional)
            spr_floor = assets.get("floor")
            if spr_floor: screen.blit(spr_floor, (x, y))
            else:         pygame.draw.rect(screen, COLOR_FLOOR, rect)

            # --- Capa base: Muro u Obstáculo ---
            if cell_char == '#': # Muro
                spr = assets.get("wall")
                if spr: screen.blit(spr, (x, y))
                else:   pygame.draw.rect(screen, COLOR_WALL, rect)
                continue # El muro tapa todo (incluso suelo si queremos optimizar, pero suelo ya se dibujó)

            if cell_char == 'X': # Obstáculo
                spr = assets.get("obstacle")
                if spr: screen.blit(spr, (x, y))
                else:   pygame.draw.rect(screen, COLOR_OBSTACLE, rect)
                continue

            # --- Objetivos (Goals) ---
            if (r, c) in state.goals:
                spr_goal = assets.get("goal")
                if spr_goal: 
                    screen.blit(spr_goal, (x, y))
                else:
                    # Círculo pequeño para objetivo
                    center = (x + cell_size//2, y + cell_size//2)
                    pygame.draw.circle(screen, COLOR_GOAL, center, cell_size//4)

            # --- Cajas ---
            if (r, c) in state.boxes:
                # Determinar si está en objetivo (Box on Goal)
                on_goal = (r, c) in state.goals
                key = "box_on_goal" if on_goal else "box"
                
                spr_box = assets.get(key)
                if spr_box:
                    screen.blit(spr_box, (x, y))
                else:
                    color = COLOR_BOX_GOAL if on_goal else COLOR_BOX
                    # Caja un poco más pequeña que la celda
                    margin = int(cell_size * 0.1)
                    box_rect = pygame.Rect(x+margin, y+margin, cell_size-2*margin, cell_size-2*margin)
                    pygame.draw.rect(screen, color, box_rect)
                    pygame.draw.rect(screen, (0,0,0), box_rect, 2) # Borde negro

    # --- Jugador (Capa superior) ---
    pr, pc = state.player
    px, py = pc * cell_size, pr * cell_size
    
    spr_player = assets.get("player")
    if spr_player:
        screen.blit(spr_player, (px, py))
    else:
        center = (px + cell_size//2, py + cell_size//2)
        pygame.draw.circle(screen, COLOR_PLAYER, center, int(cell_size*0.35))
        pygame.draw.circle(screen, (255,255,255), center, int(cell_size*0.35), 2) # Borde blanco


def play_solution_interactive(initial_state: GameState, moves: List[str], cell_size: int = 64, window_title: str = "Sokoban"):
    """
    Modo Interactivo: Permite al usuario "reproducir" la solución pulsando teclas.
    Ideal para presentaciones.
    """
    pygame.init()
    clock = pygame.time.Clock()

    rows, cols = initial_state.rows, initial_state.cols
    width, height = cols * cell_size, rows * cell_size

    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption(window_title)

    assets = AssetManager(cell_size)
    assets.load_sprites()

    current_state = initial_state
    step_index = 0
    running = True
    
    # Estado de pausa visual (True = esperando tecla para avanzar)
    paused = True 

    # Función auxiliar para redibujar
    def refresh():
        draw_state(screen, current_state, cell_size, assets)
        # Info debug en título
        pygame.display.set_caption(f"{window_title} | Paso: {step_index}/{len(moves)} | ESPACIO: Avanzar | R: Reset")
        pygame.display.flip()

    refresh()

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    running = False
                    
                elif event.key == pygame.K_r: # Reset
                    current_state = initial_state
                    step_index = 0
                    paused = True
                    refresh()
                    
                elif event.key == pygame.K_SPACE:
                    paused = False

        if not paused and step_index < len(moves):
            # Procesar un paso de la solución
            sym = moves[step_index]
            dr, dc, base_sym = move_symbol_to_delta(sym)
            
            new_state = apply_move(current_state, (dr, dc, base_sym))
            if new_state:
                current_state = new_state
                step_index += 1
                paused = True # Pausar tras cada paso (step-by-step)
                refresh()
            else:
                print(f"[ERROR] Movimiento inválido en paso {step_index}: {sym}")
                paused = True

        clock.tick(30)

    pygame.quit()


def play_solution_auto(initial_state: GameState, moves: List[str], cell_size: int = 64, fps: int = 5, window_title: str = "Sokoban - Auto"):
    """
    Modo Automático: Reproduce la solución sin intervención del usuario.
    """
    pygame.init()
    clock = pygame.time.Clock()

    rows, cols = initial_state.rows, initial_state.cols
    width, height = cols * cell_size, rows * cell_size

    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption(window_title)

    assets = AssetManager(cell_size)
    assets.load_sprites()

    current_state = initial_state
    step_index = 0
    running = True

    # Dibujar estado inicial
    draw_state(screen, current_state, cell_size, assets)
    pygame.display.flip()
    
    # Pequeña pausa inicial
    pygame.time.wait(1000)

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                 if event.key == pygame.K_q:
                    running = False

        if step_index < len(moves):
            sym = moves[step_index]
            dr, dc, base_sym = move_symbol_to_delta(sym)
            
            new_state = apply_move(current_state, (dr, dc, base_sym))
            if new_state:
                current_state = new_state
                step_index += 1
                
                draw_state(screen, current_state, cell_size, assets)
                pygame.display.caption = f"{window_title} | Paso: {step_index}/{len(moves)}"
                pygame.display.flip()
            else:
                print(f"[ERROR] Movimiento inválido en paso {step_index}")
                running = False
        else:
            # Al terminar, esperar un poco antes de cerrar o esperar cierre manual
            pygame.time.wait(2000) 
            running = False

        clock.tick(fps)

    pygame.quit()


def play_solution_recorded(initial_state: GameState, moves: List[str], output_path: str = "output.mp4", cell_size: int = 64, fps: int = 5, window_title: str = "Sokoban Recording"):
    """
    Modo Grabación: Renderiza la solución completa y la guarda en disco.
    Utiliza OpenCV para escribir el buffer de frames.
    """
    if cv2 is None or np is None:
        print("[ERROR] No se puede grabar: faltan librerías (opencv-python).")
        return

    pygame.init()
    # Modo oculto (si el sistema lo permite) o ventana normal
    rows, cols = initial_state.rows, initial_state.cols
    width, height = cols * cell_size, rows * cell_size
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption(window_title + " (Grabando...)")

    assets = AssetManager(cell_size)
    assets.load_sprites()

    # Configuración de VideoWriter
    fourcc = cv2.VideoWriter_fourcc(*'mp4v') # Codec MP4
    video_out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    current_state = initial_state
    
    # Función para volcar frame
    def capture_frame():
        draw_state(screen, current_state, cell_size, assets)
        pygame.display.flip()
        
        # Obtener datos de la superficie Pygame
        view = pygame.surfarray.array3d(screen)
        # Transponer de (ancho, alto, rgb) -> (alto, ancho, rgb) para OpenCV
        view = view.transpose([1, 0, 2])
        # Convertir RGB a BGR
        frame = cv2.cvtColor(view, cv2.COLOR_RGB2BGR)
        video_out.write(frame)

    # Frame inicial
    capture_frame()

    for idx, sym in enumerate(moves):
        # Procesar eventos básicos para que la ventana no se congele ("No responde")
        pygame.event.pump() 
        
        dr, dc, base_sym = move_symbol_to_delta(sym)
        new_state = apply_move(current_state, (dr, dc, base_sym))
        
        if new_state:
            current_state = new_state
            capture_frame()
        else:
            print(f"[ERROR] Interrumpido en paso {idx}: movimiento ilegal.")
            break

    video_out.release()
    pygame.quit()
    print(f"[*] Grabación finalizada: {output_path}")
