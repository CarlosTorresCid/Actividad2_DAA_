# Sokoban Solver - DAA Actividad 2

**Asignatura:** Diseño Avanzado de Algoritmos  
**Grado:** Ingeniería Informática  
**Actividad:** Algoritmos para problemas NP

Este proyecto implementa un sistema para la resolución automática del juego Sokoban, explorando diferentes técnicas de exploración de espacios de estados (no informadas e informadas) y analizando su complejidad.

---

## 📋 Descripción

El objetivo es resolver niveles de Sokoban modelados como problemas de búsqueda. El proyecto incluye:

1.  **Motor de Sokoban**: Reglas completas, parseador de niveles y generador procedural (Reverse Walk).
2.  **Algoritmos de Resolución (Solvers)**:
    *   **BFS (Breadth-First Search)**: Óptimo en pasos, alto consumo de memoria.
    *   **DFS (Depth-First Search)**: Bajo consumo de memoria, no óptimo, profundizado iterativo.
    *   **DFS con Poda**: Detección de ciclos y cortes por profundidad.
    *   **A\* (A-Star)**: Algoritmo informado con heurística de distancia Manhattan.
    *   **Reward Solver (Experimental)**: Enfoque inspirado en Reinforcement Learning (maximización de recompensas).
3.  **Visualización**: Interfaz gráfica basada en Pygame con modo interactivo y exportación a video (MP4).
4.  **Experimentación**: Scripts para comparar el rendimiento (Nodos expandidos vs Tiempo).

---

## 🚀 Instalación

Requisitos previos: Python 3.8+

1.  Clonar o descomprimir el proyecto.
2.  Instalar las dependencias:

```bash
pip install -r requirements.txt
```

*(Dependencias principales: `pygame`, `opencv-python`, `numpy`, `matplotlib`)*

---

## 💻 Uso

El punto de entrada principal es `main.py`.

### 1. Resolver un nivel específico
Cargar un archivo de texto con el mapa:

```bash
python main.py --level niveles/nivel1.txt --solver astar
```

### 2. Generar y resolver un nivel aleatorio (Procedural)
Si no se especifica nivel, se genera uno automáticamente:

```bash
python main.py --size 8 --scramble 15 --solver bfs
```

### 3. Comparar todos los algoritmos
Ejecuta todos los solvers sobre el mismo nivel generado:

```bash
python main.py --solver all
```

### 4. Modos de Visualización
*   **Interactivo (Por defecto)**: Jugar la solución pulsando ESPACIO.
*   **Grabación**: Generar un video MP4.
*   **Texto**: Solo salida por consola.

```bash
python main.py --render record --output-video demo.mp4
```

---

## 📊 Experimentos y Gráficas

El proyecto incluye scripts en la carpeta `experiments/` para generar las gráficas de la memoria:

1.  **Comparativa de Solvers**:
    ```bash
    python experiments/multisolver_experiment.py
    ```
    Genera `multisolver_classic_comparison.png` y `astar_vs_reward_comparison.png`.

2.  **Complejidad P vs NP (Búsqueda vs Verificación)**:
    ```bash
    python experiments/astar_np_experiment.py
    ```
    Muestra la asimetría entre el coste de *encontrar* la solución (exponencial) y *verificarla* (lineal).

---

## 📁 Estructura del Proyecto

*   `sokoban/`: Lógica del juego (Estado, Reglas, Generador).
*   `solver/`: Implementación de algoritmos (BFS, DFS, A*, Heurísticas).
*   `visualization/`: Renderizado con Pygame y exportación de video.
*   `experiments/`: Scripts de análisis de rendimiento.
*   `main.py`: CLI principal de la aplicación.

---

## 👥 Autores
*   Grupo de Trabajo - DAA
