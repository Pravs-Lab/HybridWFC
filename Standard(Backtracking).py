import pygame
import random
import sys
import time
import copy

# --- Configuration ---
GRID_WIDTH = 30
GRID_HEIGHT = 30
TILE_SIZE = 15 # Increased for better visibility of the effect
WINDOW_WIDTH = GRID_WIDTH * TILE_SIZE
WINDOW_HEIGHT = GRID_HEIGHT * TILE_SIZE
FPS = 2000 # Controls the speed of visualization
MAX_BACKTRACKS_BEFORE_RESET = 2000 # Max backtracks *per grid attempt*

# --- Colors ---
UNCOLLAPSED_COLOR = (50, 50, 50)
ENTROPY_TEXT_COLOR = (200, 200, 200)
WHITE = (255, 255, 255)
RED = (255, 0, 0) # For backtrack visualization

# --- New Visualization Setting ---
BACKTRACK_FLASH_DURATION = 15 # How many frames the red flash lasts

# --- Tileset Definition ---
TILE_DEFINITIONS = {
    "Water": (24, 92, 157), "Shore": (218, 193, 111), "Grassland": (87, 164, 58),
    "Hill": (136, 118, 83), "Mountain": (90, 85, 80), "Forest_Edge": (58, 118, 48),
    "Forest_Core": (34, 85, 30), "Village": (184, 137, 81), "Road_NS": (127, 127, 127),
    "Road_EW": (127, 127, 127), "Crossroad": (127, 127, 127), "Road_Turn_NE": (127, 127, 127),
    "Road_Turn_NW": (127, 127, 127), "Road_Turn_SE": (127, 127, 127), "Road_Turn_SW": (127, 127, 127),
    "Road_T_End_N": (127, 127, 127), "Road_T_End_E": (127, 127, 127), "Road_T_End_S": (127, 127, 127),
    "Road_T_End_W": (127, 127, 127),
}

# --- Tile Weights ---
TILE_WEIGHTS = {
    "Water": 25.50, "Shore": 0.50, "Grassland": 100.0, "Hill": 30.0, "Mountain": 20.0,
    "Forest_Edge": 0.50, "Forest_Core": 15.0, "Village": 1.0, "Road_NS": 10.50, "Road_EW": 10.50,
    "Road_Turn_NE": 5.0, "Road_Turn_NW": 5.0, "Road_Turn_SE": 5.0, "Road_Turn_SW": 5.0,
    "Crossroad": 1.0, "Road_T_End_N": 0.5, "Road_T_End_E": 0.5, "Road_T_End_S": 0.5, "Road_T_End_W": 0.5,
}

def create_procedural_tiles_and_rules():
    """Generates tile surfaces and adjacency rules, optimized with frozensets."""
    print("Generating procedural tiles and defining rules...")
    unique_tiles = {}
    center_x, center_y, road_width = TILE_SIZE // 2, TILE_SIZE // 2, max(2, TILE_SIZE // 8)
    for name, color in TILE_DEFINITIONS.items():
        surface = pygame.Surface((TILE_SIZE, TILE_SIZE))
        surface.fill(color)
        if name == "Village":
            pygame.draw.rect(surface, (101, 67, 33), (center_x-3, center_y, 6, 5))
            pygame.draw.polygon(surface, (215, 65, 65), [(center_x-5, center_y), (center_x, center_y-4), (center_x+5, center_y)])
        if "Road" in name or "Crossroad" in name:
            if name in {"Road_NS", "Crossroad", "Road_Turn_NE", "Road_Turn_NW", "Road_T_End_S"}: pygame.draw.line(surface, WHITE, (center_x, 0), (center_x, center_y), road_width)
            if name in {"Road_NS", "Crossroad", "Road_Turn_SE", "Road_Turn_SW", "Road_T_End_N"}: pygame.draw.line(surface, WHITE, (center_x, center_y), (center_x, TILE_SIZE), road_width)
            if name in {"Road_EW", "Crossroad", "Road_Turn_NW", "Road_Turn_SW", "Road_T_End_E"}: pygame.draw.line(surface, WHITE, (0, center_y), (center_x, center_y), road_width)
            if name in {"Road_EW", "Crossroad", "Road_Turn_NE", "Road_Turn_SE", "Road_T_End_W"}: pygame.draw.line(surface, WHITE, (center_x, center_y), (TILE_SIZE, center_y), road_width)
        unique_tiles[name] = surface

    LAND, WATER_EDGE, FOREST, MOUNTAIN_BASE = {"Grassland", "Hill", "Forest_Edge", "Village"}, {"Water", "Shore"}, {"Forest_Core", "Forest_Edge"}, {"Mountain", "Hill"}
    HAS_NORTH_SOCKET, HAS_SOUTH_SOCKET, HAS_EAST_SOCKET, HAS_WEST_SOCKET = {"Road_NS", "Crossroad", "Road_Turn_NE", "Road_Turn_NW", "Road_T_End_S"}, {"Road_NS", "Crossroad", "Road_Turn_SE", "Road_Turn_SW", "Road_T_End_N"}, {"Road_EW", "Crossroad", "Road_Turn_NE", "Road_Turn_SE", "Road_T_End_W"}, {"Road_EW", "Crossroad", "Road_Turn_NW", "Road_Turn_SW", "Road_T_End_E"}
    NEIGHBORS_ABOVE, NEIGHBORS_BELOW, NEIGHBORS_LEFT, NEIGHBORS_RIGHT = HAS_SOUTH_SOCKET, HAS_NORTH_SOCKET, HAS_EAST_SOCKET, HAS_WEST_SOCKET
    ALL_ROADS, NON_ROAD_BIOMES, ROAD_SIDE_TERRAIN, ROAD_TERMINUS = HAS_NORTH_SOCKET | HAS_SOUTH_SOCKET | HAS_EAST_SOCKET | HAS_WEST_SOCKET, {"Shore", "Grassland", "Hill", "Forest_Edge"}, {"Grassland"}, {"Grassland", "Village"}
    GRASS_NEIGHBORS_UP, GRASS_NEIGHBORS_DOWN, GRASS_NEIGHBORS_LEFT, GRASS_NEIGHBORS_RIGHT = NON_ROAD_BIOMES | (ALL_ROADS - HAS_SOUTH_SOCKET), NON_ROAD_BIOMES | (ALL_ROADS - HAS_NORTH_SOCKET), NON_ROAD_BIOMES | (ALL_ROADS - HAS_EAST_SOCKET), NON_ROAD_BIOMES | (ALL_ROADS - HAS_WEST_SOCKET)

    adjacency_rules = {
        "Water": [WATER_EDGE] * 4, "Shore": [WATER_EDGE | {"Grassland"}] * 4, "Grassland": [GRASS_NEIGHBORS_UP, GRASS_NEIGHBORS_RIGHT, GRASS_NEIGHBORS_DOWN, GRASS_NEIGHBORS_LEFT],
        "Hill": [LAND | MOUNTAIN_BASE] * 4, "Mountain": [MOUNTAIN_BASE] * 4, "Forest_Core": [FOREST] * 4, "Forest_Edge": [FOREST | {"Grassland", "Hill"}] * 4,
        "Village": [HAS_SOUTH_SOCKET, HAS_WEST_SOCKET, HAS_NORTH_SOCKET, HAS_EAST_SOCKET], "Road_NS": [NEIGHBORS_ABOVE, ROAD_SIDE_TERRAIN, NEIGHBORS_BELOW, ROAD_SIDE_TERRAIN],
        "Road_EW": [ROAD_SIDE_TERRAIN, NEIGHBORS_RIGHT, ROAD_SIDE_TERRAIN, NEIGHBORS_LEFT], "Crossroad": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_Turn_NE": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN], "Road_Turn_NW": [NEIGHBORS_ABOVE, ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN, NEIGHBORS_LEFT],
        "Road_Turn_SE": [ROAD_SIDE_TERRAIN, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, ROAD_SIDE_TERRAIN], "Road_Turn_SW": [ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN, NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_T_End_N": [NEIGHBORS_ABOVE, ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS], "Road_T_End_S": [ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_BELOW, ROAD_TERMINUS],
        "Road_T_End_E": [ROAD_TERMINUS, NEIGHBORS_RIGHT, ROAD_TERMINUS, ROAD_TERMINUS], "Road_T_End_W": [ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_LEFT],
    }

    final_rules = {tile: [frozenset(n) for n in neighbors] for tile, neighbors in adjacency_rules.items()}
    print(f"Created {len(unique_tiles)} unique tiles with optimized rules.")
    return unique_tiles, final_rules

class Cell:
    """A grid cell that holds a set of possible tiles."""
    def __init__(self, all_tile_names):
        self.collapsed = False
        self.options = set(all_tile_names)
    def entropy(self):
        return len(self.options)

class WaveFunctionCollapse:
    def __init__(self, width, height, unique_tiles, adjacency_rules, tile_weights):
        self.width, self.height = width, height
        self.unique_tiles, self.adjacency_rules = unique_tiles, adjacency_rules
        self.all_tile_names = list(unique_tiles.keys())
        self.weights_map = {name: tile_weights.get(name, 1.0) for name in self.all_tile_names}
        
        self.grid = []
        self.history = []
        
        # --- NEW METRIC STRUCTURE ---
        # Metrics for the *current successful run*
        self.steps_this_run = 0 # Replaces collapsed_count
        self.max_history_depth = 0

        # Metrics for the *total attempt* (since last 'R' press)
        self.total_start_time = 0
        self.total_steps_taken = 0
        self.total_backtrack_count = 0
        self.last_reset_backtrack_count = 0 # To track backtracks for MAX_BACKTRACKS check
        self.current_backtrack_limit = MAX_BACKTRACKS_BEFORE_RESET
        self.end_time = None
        self.generation_complete = False
        self.contradiction_cell_coords = None
        self.contradiction_cell_timer = 0
        
        self.full_reset(preserve_totals=False) # Sets up the first run

    def full_reset(self, preserve_totals=False):
        """
        Resets the grid. If preserve_totals is False, resets total metrics.
        """
        print(f"\nPerforming a grid reset (preserve_totals={preserve_totals})...")
        self.grid = [[Cell(self.all_tile_names) for _ in range(self.width)] for _ in range(self.height)]
        self.history, self.steps_this_run, self.max_history_depth = [], 0, 0
        self.end_time, self.generation_complete = None, False
        self.contradiction_cell_coords = None
        self.contradiction_cell_timer = 0
        # Mark when this grid reset happened
        self.last_reset_backtrack_count = self.total_backtrack_count 

        if not preserve_totals:
            # This is a manual reset (or first run), reset ALL metrics
            print("Resetting total metrics.")
            self.total_start_time = time.time()
            self.total_steps_taken = 0
            self.total_backtrack_count = 0
            self.last_reset_backtrack_count = 0
            self.current_backtrack_limit = MAX_BACKTRACKS_BEFORE_RESET

    def backtrack(self):
        """Restores the grid state by undoing the last set of changes."""
        self.total_backtrack_count += 1 # <-- This is the TOTAL counter
        
        if not self.history:
            print("ERROR: History is empty! A root contradiction occurred. Must perform a full reset.")
            self.full_reset(preserve_totals=True) # Preserve totals on root failure
            return

        # Pop the new history structure (decision + change log)
        # (x, y, failed_option, options_before_collapse, last_steps_this_run, prop_changes_to_undo)
        x, y, failed_option, options_before_collapse, last_steps_this_run, prop_changes_to_undo = self.history.pop()

        self.contradiction_cell_coords = (x, y)
        self.contradiction_cell_timer = BACKTRACK_FLASH_DURATION
        
        # Restore state by undoing changes
        self.steps_this_run = last_steps_this_run # <-- Restore run-specific step count
        
        # 1. Undo all changes from the propagation
        for (cx, cy, restored_option) in prop_changes_to_undo:
            self.grid[cy][cx].options.add(restored_option)
            
        # 2. Undo the decision itself
        cell = self.grid[y][x]
        cell.collapsed = False
        cell.options = options_before_collapse # This was saved as a copy
        
        # 3. Apply the new knowledge (remove the option that failed)
        if failed_option in cell.options:
            cell.options.remove(failed_option)

        # Check for a new contradiction
        if not cell.options or not self.propagate((x, y))[0]:
            self.backtrack() # Recursive backtrack if the removal caused a new contradiction

    def find_lowest_entropy_cell(self):
        min_entropy, lowest_entropy_cells, cells_with_entropy_one = len(self.all_tile_names) + 1, [], []
        for y in range(self.height):
            for x in range(self.width):
                cell = self.grid[y][x]
                if not cell.collapsed:
                    entropy = cell.entropy()
                    if entropy == 1: cells_with_entropy_one.append((x, y))
                    elif entropy < min_entropy: min_entropy, lowest_entropy_cells = entropy, [(x, y)]
                    elif entropy == min_entropy: lowest_entropy_cells.append((x, y))
        if cells_with_entropy_one: return random.choice(cells_with_entropy_one)
        return random.choice(lowest_entropy_cells) if lowest_entropy_cells else None

    def propagate(self, initial_coords):
        stack = [initial_coords]
        changes_log = [] # Log of (x, y, removed_option)
        
        while stack:
            x, y = stack.pop()
            current_cell_options = self.grid[y][x].options
            
            for i, (dx, dy) in enumerate([(0, -1), (1, 0), (0, 1), (-1, 0)]):
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    neighbor = self.grid[ny][nx]
                    if neighbor.collapsed: continue
                    
                    valid_neighbor_options = set()
                    for option_name in current_cell_options:
                        valid_neighbor_options.update(self.adjacency_rules[option_name][i])
                    
                    initial_options = neighbor.options.copy()
                    neighbor.options.intersection_update(valid_neighbor_options)
                    removed_options = initial_options - neighbor.options
                    
                    if not neighbor.options:
                        return False, changes_log # Return log on failure
                    
                    if removed_options:
                        for removed_opt in removed_options:
                            changes_log.append((nx, ny, removed_opt))
                        if (nx, ny) not in stack:
                            stack.append((nx, ny))
                            
        return True, changes_log # Return success and the log

    def step(self):
        if self.generation_complete: return
        coords = self.find_lowest_entropy_cell()
        if coords is None:
            self.end_time = time.time() # <-- Total time ends
            self.generation_complete = True
            print("\nMap generation successful!")
            self.print_tile_distribution() 
            return

        self.total_steps_taken += 1 # <-- This is the TOTAL counter
        x, y = coords
        cell_to_collapse = self.grid[y][x]
        
        options = list(cell_to_collapse.options)
        if not options: self.backtrack(); return
            
        option_weights = [self.weights_map[opt] for opt in options]
        
        # Save the state of the *one cell* we are changing
        steps_this_run_snapshot = self.steps_this_run # <-- Snapshot run-specific counter
        options_before_collapse = cell_to_collapse.options.copy() 
        
        chosen_option = random.choices(options, weights=option_weights, k=1)[0]
        
        cell_to_collapse.options = {chosen_option}
        cell_to_collapse.collapsed = True
        self.steps_this_run += 1 # <-- Increment run-specific counter

        success, propagation_changes = self.propagate((x, y))
        
        self.history.append((
            x, y, chosen_option, 
            options_before_collapse, 
            steps_this_run_snapshot, # <-- Save run-specific counter snapshot
            propagation_changes
        ))
        self.max_history_depth = max(self.max_history_depth, len(self.history))

        if not success:
            self.backtrack()

    # --- METRIC FUNCTIONS (from GlobalReset) ---
    def get_tile_distribution(self):
        """Counts the final number of each collapsed tile."""
        counts = {name: 0 for name in self.all_tile_names}
        if not self.generation_complete:
            return counts
            
        for y in range(self.height):
            for x in range(self.width):
                cell = self.grid[y][x]
                if cell.collapsed:
                    tile_name = next(iter(cell.options))
                    counts[tile_name] += 1
        return counts

    def print_tile_distribution(self):
        """Prints the final tile distribution to the console."""
        print("--- Final Tile Distribution ---")
        counts = self.get_tile_distribution()
        total_tiles = self.width * self.height
        
        sorted_counts = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        
        for name, count in sorted_counts:
            if count > 0:
                percentage = (count / total_tiles) * 100
                print(f"{name:<15}: {count:>4} tiles ({percentage:.1f}%)")
        print("---------------------------------")


def draw_grid(screen, wfc_instance, font):
    screen.fill(UNCOLLAPSED_COLOR)
    for y in range(wfc_instance.height):
        for x in range(wfc_instance.width):
            cell = wfc_instance.grid[y][x]
            cell_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

            if wfc_instance.contradiction_cell_timer > 0 and (x, y) == wfc_instance.contradiction_cell_coords:
                pygame.draw.rect(screen, RED, cell_rect)
            elif cell.collapsed:
                tile_name = next(iter(cell.options))
                screen.blit(wfc_instance.unique_tiles[tile_name], cell_rect.topleft)
            elif font:
                text_surface = font.render(str(cell.entropy()), True, ENTROPY_TEXT_COLOR)
                screen.blit(text_surface, text_surface.get_rect(center=cell_rect.center))

def draw_metrics(screen, wfc_instance, font): # <-- MODIFIED
    if not wfc_instance.generation_complete: return
    
    overlay_height = 250 # Increased height to fit all metrics
    overlay = pygame.Surface((400, overlay_height), pygame.SRCALPHA) 
    overlay.fill((0, 0, 0, 180))
    
    # Use the TOTAL start time
    completion_time = wfc_instance.end_time - wfc_instance.total_start_time 
    
    total_cells = wfc_instance.width * wfc_instance.height

    lines = [
        ("Generation Complete!", (255, 255, 255)),
        f"Total Time (inc. resets): {completion_time:.2f} s",
        f"Contradictions (Backtracks): {wfc_instance.total_backtrack_count}", # <-- Use total
        f"Total Decisions (inc. resets): {wfc_instance.total_steps_taken}", # <-- Use total
        f"Decisions (this run): {wfc_instance.steps_this_run}", # <-- Use run-specific
        f"Cells Collapsed: {wfc_instance.steps_this_run} / {total_cells}", # <-- Use run-specific
        f"Max Backtrack Depth: {wfc_instance.max_history_depth}",
        ("", (255, 255, 255)), # Spacer
        ("Press 'R' for a full reset", (255, 255, 0))
    ]
    
    for i, line in enumerate(lines):
        text, color = (line, (200, 200, 200)) if isinstance(line, str) else line
        overlay.blit(font.render(text, True, color), (15, 10 + i * 25))
        
    screen.blit(overlay, overlay.get_rect(center=screen.get_rect().center))

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Optimized WFC with Change-Logging Backtracking") 
    clock = pygame.time.Clock()
    metrics_font = pygame.font.Font(None, 28)
    entropy_font = pygame.font.Font(None, TILE_SIZE - 2) if TILE_SIZE >= 10 else None

    unique_tiles, adjacency_rules = create_procedural_tiles_and_rules()
    wfc = WaveFunctionCollapse(GRID_WIDTH, GRID_HEIGHT, unique_tiles, adjacency_rules, TILE_WEIGHTS)
    
    # wfc.full_reset(preserve_totals=False) is already called in __init__

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                wfc.full_reset(preserve_totals=False) # This correctly resets all metrics

        if not wfc.generation_complete:
                    # Check backtracks since *last grid reset*
                    backtracks_this_run = wfc.total_backtrack_count - wfc.last_reset_backtrack_count
                    
                    # Use the NEW adaptive limit
                    if backtracks_this_run > wfc.current_backtrack_limit:
                        print(f"Exceeded {wfc.current_backtrack_limit} backtracks. Resetting grid and increasing limit...")
                        wfc.current_backtrack_limit += 2000 # Or you could do *= 2
                        wfc.full_reset(preserve_totals=True) # <-- PRESERVES TOTALS
                    
                    wfc.step()
        
        if wfc.contradiction_cell_timer > 0:
            wfc.contradiction_cell_timer -= 1
        
        draw_grid(screen, wfc, entropy_font)
        draw_metrics(screen, wfc, metrics_font)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()

