import pygame
import random
import sys
import time
import networkx as nx # <-- ADDED for graph-based rules

# --- Configuration ---
GRID_WIDTH = 30
GRID_HEIGHT = 30
TILE_SIZE = 15
WINDOW_WIDTH = GRID_WIDTH * TILE_SIZE
WINDOW_HEIGHT = GRID_HEIGHT * TILE_SIZE
FPS = 2000 # Controls the speed of visualization

# --- Colors ---
UNCOLLAPSED_COLOR = (50, 50, 50)
ENTROPY_TEXT_COLOR = (200, 200, 200)
WHITE = (255, 255, 255)
RED = (255, 0, 0) # For reset visualization

# --- Visualization Setting ---
RESET_FLASH_DURATION = 15 # How many frames the red flash lasts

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

# --- MODIFIED: This function is now from the Graph-Based script ---
def create_procedural_tiles_and_rules():
    """Generates tile surfaces and adjacency rules using NetworkX graphs."""
    print("Generating procedural tiles and building NetworkX adjacency graphs...")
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
    HAS_NORTH_SOCKET, HAS_SOUTH_SOCKET = {"Road_NS", "Crossroad", "Road_Turn_NE", "Road_Turn_NW", "Road_T_End_S"}, {"Road_NS", "Crossroad", "Road_Turn_SE", "Road_Turn_SW", "Road_T_End_N"}
    HAS_EAST_SOCKET, HAS_WEST_SOCKET = {"Road_EW", "Crossroad", "Road_Turn_NE", "Road_Turn_SE", "Road_T_End_W"}, {"Road_EW", "Crossroad", "Road_Turn_NW", "Road_Turn_SW", "Road_T_End_E"}
    NEIGHBORS_ABOVE, NEIGHBORS_BELOW, NEIGHBORS_LEFT, NEIGHBORS_RIGHT = HAS_SOUTH_SOCKET, HAS_NORTH_SOCKET, HAS_EAST_SOCKET, HAS_WEST_SOCKET
    ALL_ROADS, NON_ROAD_BIOMES = HAS_NORTH_SOCKET | HAS_SOUTH_SOCKET | HAS_EAST_SOCKET | HAS_WEST_SOCKET, {"Shore", "Grassland", "Hill", "Forest_Edge"}
    ROAD_SIDE_TERRAIN, ROAD_TERMINUS = {"Grassland"}, {"Grassland", "Village"}
    GRASS_NEIGHBORS_UP, GRASS_NEIGHBORS_DOWN = NON_ROAD_BIOMES | (ALL_ROADS - HAS_SOUTH_SOCKET), NON_ROAD_BIOMES | (ALL_ROADS - HAS_NORTH_SOCKET)
    GRASS_NEIGHBORS_LEFT, GRASS_NEIGHBORS_RIGHT = NON_ROAD_BIOMES | (ALL_ROADS - HAS_EAST_SOCKET), NON_ROAD_BIOMES | (ALL_ROADS - HAS_WEST_SOCKET)

    adjacency_rules = {
        "Water": [WATER_EDGE] * 4, "Shore": [WATER_EDGE | {"Grassland"}] * 4, "Grassland": [GRASS_NEIGHBORS_UP, GRASS_NEIGHBORS_RIGHT, GRASS_NEIGHBORS_DOWN, GRASS_NEIGHBORS_LEFT],
        "Hill": [LAND | MOUNTAIN_BASE] * 4, "Mountain": [MOUNTAIN_BASE] * 4, "Forest_Core": [FOREST] * 4, "Forest_Edge": [FOREST | {"Grassland", "Hill"}] * 4,
        "Village": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, NEIGHBORS_LEFT], "Road_NS": [NEIGHBORS_ABOVE, ROAD_SIDE_TERRAIN, NEIGHBORS_BELOW, ROAD_SIDE_TERRAIN],
        "Road_EW": [ROAD_SIDE_TERRAIN, NEIGHBORS_RIGHT, ROAD_SIDE_TERRAIN, NEIGHBORS_LEFT], "Crossroad": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_Turn_NE": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN], "Road_Turn_NW": [NEIGHBORS_ABOVE, ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN, NEIGHBORS_LEFT],
        "Road_Turn_SE": [ROAD_SIDE_TERRAIN, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, ROAD_SIDE_TERRAIN], "Road_Turn_SW": [ROAD_SIDE_TERRAIN, ROAD_SIDE_TERRAIN, NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_T_End_N": [NEIGHBORS_ABOVE, ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS], "Road_T_End_S": [ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_BELOW, ROAD_TERMINUS],
        "Road_T_End_E": [ROAD_TERMINUS, NEIGHBORS_RIGHT, ROAD_TERMINUS, ROAD_TERMINUS], "Road_T_End_W": [ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_LEFT],
    }

    # Build the graphs
    G_up, G_right, G_down, G_left = nx.DiGraph(), nx.DiGraph(), nx.DiGraph(), nx.DiGraph()
    all_tile_names = list(unique_tiles.keys())
    for g in [G_up, G_right, G_down, G_left]: g.add_nodes_from(all_tile_names)
    for tile_name, rules in adjacency_rules.items():
        for neighbor in rules[0]: G_up.add_edge(tile_name, neighbor)
        for neighbor in rules[1]: G_right.add_edge(tile_name, neighbor)
        for neighbor in rules[2]: G_down.add_edge(tile_name, neighbor)
        for neighbor in rules[3]: G_left.add_edge(tile_name, neighbor)

    print(f"Created {len(unique_tiles)} unique tiles and built graph-based rules.")
    # Return the dictionary of graphs
    return unique_tiles, {'up': G_up, 'right': G_right, 'down': G_down, 'left': G_left}
# --- END MODIFIED FUNCTION ---


class Cell:
    """A grid cell that holds a set of possible tiles."""
    def __init__(self, all_tile_names):
        self.collapsed = False
        self.options = set(all_tile_names)
    def entropy(self):
        return len(self.options)

class WaveFunctionCollapse:
    # --- MODIFIED: __init__ now accepts adjacency_graphs ---
    def __init__(self, width, height, unique_tiles, adjacency_graphs, tile_weights):
        self.width, self.height = width, height
        # Store graphs instead of rules dict
        self.unique_tiles, self.adjacency_graphs = unique_tiles, adjacency_graphs 
        self.all_tile_names = list(unique_tiles.keys())
        self.weights_map = {name: tile_weights.get(name, 1.0) for name in self.all_tile_names}
        
        # --- ALL METRICS AND TIMERS BELOW ARE UNCHANGED FROM STANDARD SCRIPT ---
        self.grid = []
        self.start_time = 0
        self.end_time = None
        self.generation_complete = False
        self.collapsed_count = 0
        self.steps_taken = 0
        self.total_steps_taken = 0
        self.contradiction_count = 0
        self.global_reset_flash_timer = 0
        
        self.full_reset() # This sets all metrics to their initial state

    # --- UNCHANGED: This reset logic is from the Standard script ---
    def full_reset(self, preserve_flash=False): 
        """Resets the entire grid and all metrics to a blank state."""
        print("\nPerforming a full grid reset...")
        self.grid = [[Cell(self.all_tile_names) for _ in range(self.width)] for _ in range(self.height)]
        self.collapsed_count, self.steps_taken = 0, 0
        self.end_time, self.generation_complete = None, False

        if not preserve_flash:
            # This is a manual reset (or first run), reset ALL metrics
            self.start_time = time.time()
            self.total_steps_taken = 0
            self.contradiction_count = 0
            self.global_reset_flash_timer = 0
        # If preserve_flash is True, it's a contradiction, so we DON'T reset
        # start_time, total_steps_taken, or contradiction_count.

    # --- UNCHANGED: This contradiction logic is from the Standard script ---
    def handle_contradiction(self):
        """Triggers a global red flash and resets the entire grid."""
        print("Contradiction detected! Performing global reset.")
        self.contradiction_count += 1 
        self.global_reset_flash_timer = RESET_FLASH_DURATION
        self.full_reset(preserve_flash=True) # Tells the reset not to cancel the flash

    # --- UNCHANGED: This entropy logic is from the Standard script ---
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

    # --- MODIFIED: This propagate method is from the Graph-Based script ---
    def propagate(self, initial_coords):
        stack = [initial_coords]
        # Map directions to their corresponding adjacency graph
        dir_map = {
            (0, -1): self.adjacency_graphs['up'], 
            (1, 0): self.adjacency_graphs['right'],
            (0, 1): self.adjacency_graphs['down'], 
            (-1, 0): self.adjacency_graphs['left']
        }
        while stack:
            x, y = stack.pop()
            current_cell_options = self.grid[y][x].options
            if not current_cell_options: continue # Should not happen, but good check

            for dx, dy in [(0, -1), (1, 0), (0, 1), (-1, 0)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    neighbor = self.grid[ny][nx]
                    if neighbor.collapsed: continue
                    
                    # Get the correct graph for this direction
                    graph = dir_map[(dx, dy)]
                    
                    # Find all valid neighbors using graph successors
                    valid_neighbor_options = set()
                    for option_name in current_cell_options:
                        valid_neighbor_options.update(graph.successors(option_name))
                    
                    initial_option_count = len(neighbor.options)
                    neighbor.options.intersection_update(valid_neighbor_options)
                    
                    # If no options left, a contradiction occurred
                    if not neighbor.options: return False 
                    if len(neighbor.options) < initial_option_count and (nx, ny) not in stack:
                        stack.append((nx, ny))
        return True # Propagation was successful
    # --- END MODIFIED METHOD ---

    # --- UNCHANGED: This step logic is from the Standard script ---
    def step(self): 
        if self.generation_complete: return
        coords = self.find_lowest_entropy_cell()
        if coords is None:
            self.end_time = time.time()
            self.generation_complete = True
            print("\nMap generation successful!")
            self.print_tile_distribution() 
            return

        self.steps_taken += 1
        self.total_steps_taken += 1 
        x, y = coords
        cell_to_collapse = self.grid[y][x]
        
        options = list(cell_to_collapse.options)
        if not options:
            self.handle_contradiction() # Calls standard contradiction logic
            return
            
        option_weights = [self.weights_map[opt] for opt in options]
        chosen_option = random.choices(options, weights=option_weights, k=1)[0]
        
        cell_to_collapse.options = {chosen_option}
        cell_to_collapse.collapsed = True
        self.collapsed_count += 1

        # Calls the *new* graph-based propagate method.
        # If it returns False, call the *standard* contradiction handler.
        if not self.propagate((x, y)):
            self.handle_contradiction()

    # --- UNCHANGED: This metric function is from the Standard script ---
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

    # --- UNCHANGED: This metric function is from the Standard script ---
    def print_tile_distribution(self):
        """Prints the final tile distribution to the console."""
        print("--- Final Tile Distribution ---")
        counts = self.get_tile_distribution()
        total_tiles = self.width * self.height
        
        # Sort by count, descending
        sorted_counts = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        
        for name, count in sorted_counts:
            if count > 0:
                percentage = (count / total_tiles) * 100
                print(f"{name:<15}: {count:>4} tiles ({percentage:.1f}%)")
        print("---------------------------------")
    # --- END UNCHANGED METRIC FUNCTIONS ---


# --- UNCHANGED: This drawing function is from the Standard script ---
def draw_grid(screen, wfc_instance, font):
    if wfc_instance.global_reset_flash_timer > 0:
        screen.fill(RED)
        return

    screen.fill(UNCOLLAPSED_COLOR)
    for y in range(wfc_instance.height):
        for x in range(wfc_instance.width):
            cell = wfc_instance.grid[y][x]
            cell_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

            if cell.collapsed:
                tile_name = next(iter(cell.options))
                screen.blit(wfc_instance.unique_tiles[tile_name], cell_rect.topleft)
            elif font:
                text_surface = font.render(str(cell.entropy()), True, ENTROPY_TEXT_COLOR)
                screen.blit(text_surface, text_surface.get_rect(center=cell_rect.center))

# --- UNCHANGED: This metrics function is from the Standard script ---
def draw_metrics(screen, wfc_instance, font): 
    if not wfc_instance.generation_complete: return

    overlay_height = 200 
    overlay = pygame.Surface((380, overlay_height), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    
    completion_time = wfc_instance.end_time - wfc_instance.start_time
    
    lines = [
        ("Generation Complete!", (255, 255, 255)),
        f"Total Time (inc. resets): {completion_time:.2f} s",
        f"Contradictions (Resets): {wfc_instance.contradiction_count}",
        f"Total Decisions (inc. resets): {wfc_instance.total_steps_taken}",
        f"Decisions (this run): {wfc_instance.steps_taken}",
        f"Cells Collapsed: {wfc_instance.collapsed_count} / {wfc_instance.width * wfc_instance.height}",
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
    # --- MODIFIED: Caption updated to reflect change ---
    pygame.display.set_caption("WFC with Graph Propagation & Global Reset")
    clock = pygame.time.Clock()
    metrics_font = pygame.font.Font(None, 28)
    entropy_font = pygame.font.Font(None, TILE_SIZE - 2) if TILE_SIZE >= 10 else None

    # --- MODIFIED: Variable name changed to ..._graphs ---
    unique_tiles, adjacency_graphs = create_procedural_tiles_and_rules()
    
    # --- MODIFIED: ..._graphs variable passed to constructor ---
    wfc = WaveFunctionCollapse(GRID_WIDTH, GRID_HEIGHT, unique_tiles, adjacency_graphs, TILE_WEIGHTS)
    
    # full_reset() is already called inside the WFC __init__,
    # so no need to call it again here.

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            # --- UNCHANGED: Standard 'R' key reset logic ---
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                wfc.full_reset() # This will correctly clear any existing flash

        # --- UNCHANGED: Standard step logic ---
        if not wfc.generation_complete:
            wfc.step()
        
        # --- UNCHANGED: Standard flash timer logic ---
        if wfc.global_reset_flash_timer > 0:
            wfc.global_reset_flash_timer -= 1
        
        # --- UNCHANGED: Standard draw logic ---
        draw_grid(screen, wfc, entropy_font)
        draw_metrics(screen, wfc, metrics_font)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()