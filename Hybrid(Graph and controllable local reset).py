import pygame
import random
import sys
import time
import copy
import networkx as nx

# --- Configuration ---
GRID_WIDTH = 30
GRID_HEIGHT = 30
TILE_SIZE = 15
WINDOW_WIDTH = GRID_WIDTH * TILE_SIZE
WINDOW_HEIGHT = GRID_HEIGHT * TILE_SIZE
FPS = 2000
# --- NEW: Global parameter to control the auto-reset threshold ---
MAX_RESETS_BEFORE_FULL_RESET = 150
# --- NEW: Hyperparameter to control the size of the local reset ---
# Must be an odd number (e.g., 3 for 3x3, 5 for 5x5)
LOCAL_RESET_SIZE = 60


# --- Colors ---
UNCOLLAPSED_COLOR = (50, 50, 50) # Dark gray for the background/uncollapsed cells
ENTROPY_TEXT_COLOR = (200, 200, 200) # Light gray for the entropy numbers
WHITE = (255, 255, 255)
# --- NEW: Colors for reset visualization ---
CONFLICT_COLOR = (255, 50, 50)   # Bright red for the cell that caused a contradiction
RESET_AREA_COLOR = (180, 50, 50) # Darker red for the reset area

# --- NEW: Visual indicator duration ---
RESET_VIZ_DURATION = 0.25 # in seconds

# --- Tileset Definition ---
TILE_DEFINITIONS = {
    # Biome Hierarchy
    "Water": (24, 92, 157),
    "Shore": (218, 193, 111),
    "Grassland": (87, 164, 58),
    "Hill": (136, 118, 83),
    "Mountain": (90, 85, 80),

    # Clumping Forest Tiles
    "Forest_Edge": (58, 118, 48),
    "Forest_Core": (34, 85, 30),

    # Feature Tile
    "Village": (184, 137, 81), # A light brown/wood color

    # Roads
    "Road_NS": (127, 127, 127), "Road_EW": (127, 127, 127),
    "Crossroad": (127, 127, 127),
    "Road_Turn_NE": (127, 127, 127), "Road_Turn_NW": (127, 127, 127),
    "Road_Turn_SE": (127, 127, 127), "Road_Turn_SW": (127, 127, 127),
    "Road_T_End_N": (127, 127, 127), "Road_T_End_E": (127, 127, 127), # Renamed for clarity
    "Road_T_End_S": (127, 127, 127), "Road_T_End_W": (127, 127, 127),
}
# --- Tile Weights ---
# Higher values are more common. This guides the generation to create more natural-looking maps.
TILE_WEIGHTS = {
    # Biomes
    "Water": 25.50,
    "Shore": 0.50,
    "Grassland": 100.0, # Make grassland the most common biome
    "Hill": 30.0,
    "Mountain": 20.0,

    # Forests: Core is common, edge is less common to keep forests large.
    "Forest_Edge": 0.50,
    "Forest_Core": 15.0,

    # Features: Villages should be rare to feel special.
    "Village": 100.0,

    # Roads: Straight roads are overwhelmingly favored. Other pieces are rare.
    "Road_NS": 10.50,
    "Road_EW": 10.50,
    "Road_Turn_NE": 5.0, "Road_Turn_NW": 5.0, "Road_Turn_SE": 5.0, "Road_Turn_SW": 5.0,
    "Crossroad": 1.0,
    "Road_T_End_N": 0.5, "Road_T_End_E": 0.5, "Road_T_End_S": 0.5, "Road_T_End_W": 0.5,
}

def create_procedural_tiles_and_rules():
    """
    Generates tile surfaces and encodes adjacency rules into directional graphs
    as specified by the research proposal for a graph-based WFC implementation.
    """
    print("Generating procedural tiles and building NetworkX adjacency graphs...")

    unique_tiles = {}
    # --- Procedural Drawing ---
    center_x, center_y = TILE_SIZE // 2, TILE_SIZE // 2
    road_width = max(2, TILE_SIZE // 8)
    for name, color in TILE_DEFINITIONS.items():
        surface = pygame.Surface((TILE_SIZE, TILE_SIZE))
        surface.fill(color)
        if name == "Village": # Draw a little house
            pygame.draw.rect(surface, (101, 67, 33), (center_x-3, center_y, 6, 5))
            pygame.draw.polygon(surface, (215, 65, 65), [(center_x-5, center_y), (center_x, center_y-4), (center_x+5, center_y)])
        if "Road" in name or "Crossroad" in name:
            if name in {"Road_NS", "Crossroad", "Road_Turn_NE", "Road_Turn_NW", "Road_T_End_S"}:
                pygame.draw.line(surface, WHITE, (center_x, 0), (center_x, center_y), road_width)
            if name in {"Road_NS", "Crossroad", "Road_Turn_SE", "Road_Turn_SW", "Road_T_End_N"}:
                pygame.draw.line(surface, WHITE, (center_x, center_y), (center_x, TILE_SIZE), road_width)
            if name in {"Road_EW", "Crossroad", "Road_Turn_NW", "Road_Turn_SW", "Road_T_End_E"}:
                pygame.draw.line(surface, WHITE, (0, center_y), (center_x, center_y), road_width)
            if name in {"Road_EW", "Crossroad", "Road_Turn_NE", "Road_Turn_SE", "Road_T_End_W"}:
                pygame.draw.line(surface, WHITE, (center_x, center_y), (TILE_SIZE, center_y), road_width)
        unique_tiles[name] = surface

    # --- Define Tile Groups for Rule Creation ---
    LAND = {"Grassland", "Hill", "Forest_Edge", "Village"}
    WATER_EDGE = {"Water", "Shore"}
    FOREST = {"Forest_Core", "Forest_Edge"}
    MOUNTAIN_BASE = {"Mountain", "Hill"}
    HAS_NORTH_SOCKET = {"Road_NS", "Crossroad", "Road_Turn_NE", "Road_Turn_NW", "Road_T_End_S"}
    HAS_SOUTH_SOCKET = {"Road_NS", "Crossroad", "Road_Turn_SE", "Road_Turn_SW", "Road_T_End_N"}
    HAS_EAST_SOCKET  = {"Road_EW", "Crossroad", "Road_Turn_NE", "Road_Turn_SE", "Road_T_End_W"}
    HAS_WEST_SOCKET  = {"Road_EW", "Crossroad", "Road_Turn_NW", "Road_Turn_SW", "Road_T_End_E"}
    NEIGHBORS_ABOVE = list(HAS_SOUTH_SOCKET)
    NEIGHBORS_BELOW = list(HAS_NORTH_SOCKET)
    NEIGHBORS_LEFT = list(HAS_EAST_SOCKET)
    NEIGHBORS_RIGHT = list(HAS_WEST_SOCKET)
    ALL_ROADS = HAS_NORTH_SOCKET | HAS_SOUTH_SOCKET | HAS_EAST_SOCKET | HAS_WEST_SOCKET
    NON_ROAD_BIOMES = {"Shore", "Grassland", "Hill", "Forest_Edge"}
    ROAD_SIDE_TERRAIN = {"Grassland"}
    GRASS_NEIGHBORS_UP = list(NON_ROAD_BIOMES | (ALL_ROADS - HAS_SOUTH_SOCKET))
    GRASS_NEIGHBORS_DOWN = list(NON_ROAD_BIOMES | (ALL_ROADS - HAS_NORTH_SOCKET))
    GRASS_NEIGHBORS_LEFT = list(NON_ROAD_BIOMES | (ALL_ROADS - HAS_EAST_SOCKET))
    GRASS_NEIGHBORS_RIGHT = list(NON_ROAD_BIOMES | (ALL_ROADS - HAS_WEST_SOCKET))
    ROAD_TERMINUS = ["Grassland", "Village"]

    # --- Build Adjacency Rules Dictionary (intermediate step) ---
    adjacency_rules = {
        "Water": [WATER_EDGE] * 4,
        "Shore": [["Water", "Shore", "Grassland"]] * 4,
        "Grassland": [GRASS_NEIGHBORS_UP, GRASS_NEIGHBORS_RIGHT, GRASS_NEIGHBORS_DOWN, GRASS_NEIGHBORS_LEFT],
        "Hill": [["Grassland", "Hill", "Mountain", "Forest_Edge"]] * 4,
        "Mountain": [MOUNTAIN_BASE] * 4,
        "Forest_Core": [FOREST, FOREST, FOREST, FOREST],
        "Forest_Edge": [list(FOREST | {"Grassland", "Hill"})]*4,
        "Village": [list(HAS_SOUTH_SOCKET), list(HAS_WEST_SOCKET), list(HAS_NORTH_SOCKET), list(HAS_EAST_SOCKET)],
        "Road_NS": [NEIGHBORS_ABOVE, list(ROAD_SIDE_TERRAIN), NEIGHBORS_BELOW, list(ROAD_SIDE_TERRAIN)],
        "Road_EW": [list(ROAD_SIDE_TERRAIN), NEIGHBORS_RIGHT, list(ROAD_SIDE_TERRAIN), NEIGHBORS_LEFT],
        "Crossroad": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_Turn_NE": [NEIGHBORS_ABOVE, NEIGHBORS_RIGHT, list(ROAD_SIDE_TERRAIN), list(ROAD_SIDE_TERRAIN)],
        "Road_Turn_NW": [NEIGHBORS_ABOVE, list(ROAD_SIDE_TERRAIN), list(ROAD_SIDE_TERRAIN), NEIGHBORS_LEFT],
        "Road_Turn_SE": [list(ROAD_SIDE_TERRAIN), NEIGHBORS_RIGHT, NEIGHBORS_BELOW, list(ROAD_SIDE_TERRAIN)],
        "Road_Turn_SW": [list(ROAD_SIDE_TERRAIN), list(ROAD_SIDE_TERRAIN), NEIGHBORS_BELOW, NEIGHBORS_LEFT],
        "Road_T_End_N": [NEIGHBORS_ABOVE, ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS],
        "Road_T_End_S": [ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_BELOW, ROAD_TERMINUS],
        "Road_T_End_E": [ROAD_TERMINUS, NEIGHBORS_RIGHT, ROAD_TERMINUS, ROAD_TERMINUS],
        "Road_T_End_W": [ROAD_TERMINUS, ROAD_TERMINUS, ROAD_TERMINUS, NEIGHBORS_LEFT],
    }

    # --- Create Graph-Based Adjacency Rules (as per RP spec) ---
    G_up = nx.DiGraph()
    G_right = nx.DiGraph()
    G_down = nx.DiGraph()
    G_left = nx.DiGraph()
    
    all_tile_names = list(unique_tiles.keys())
    for g in [G_up, G_right, G_down, G_left]:
        g.add_nodes_from(all_tile_names)

    # Directions: 0:Up, 1:Right, 2:Down, 3:Left
    for tile_name, rules in adjacency_rules.items():
        for neighbor in rules[0]: G_up.add_edge(tile_name, neighbor)
        for neighbor in rules[1]: G_right.add_edge(tile_name, neighbor)
        for neighbor in rules[2]: G_down.add_edge(tile_name, neighbor)
        for neighbor in rules[3]: G_left.add_edge(tile_name, neighbor)

    adjacency_graphs = {
        'up': G_up, 'right': G_right, 'down': G_down, 'left': G_left
    }
    
    print(f"Created {len(unique_tiles)} unique tiles and built graph-based rules.")
    return unique_tiles, adjacency_graphs


class Cell:
    def __init__(self, all_tile_names):
        self.collapsed = False
        self.options = all_tile_names[:]
    def entropy(self):
        return len(self.options)

class WaveFunctionCollapse:
    def __init__(self, width, height, unique_tiles, adjacency_graphs, tile_weights, max_local_resets, local_reset_size):
        self.width = width
        self.height = height
        self.unique_tiles = unique_tiles
        self.adjacency_graphs = adjacency_graphs
        self.tile_weights = tile_weights
        self.max_local_resets_threshold = max_local_resets
        self.local_reset_size = local_reset_size
        self.all_tile_names = list(unique_tiles.keys())
        self.weights_map = {name: self.tile_weights.get(name, 1.0) for name in self.all_tile_names}
        self.reset_visuals = [] # For visual feedback
        self.full_reset()

    def full_reset(self):
        """Resets the entire grid and all metrics to a blank state."""
        print("\nPerforming a full grid reset...")
        self.grid = [[Cell(self.all_tile_names) for _ in range(self.width)] for _ in range(self.height)]
        self.reset_visuals = [] # Clear visuals on full reset
        self.reset_count = 0
        self.collapsed_count = 0
        self.steps_taken = 0
        self.start_time = time.time()
        self.end_time = None
        self.generation_complete = False

    def local_reset(self, conflict_coords):
        """
        Performs a local reset around the conflict cell based on the configured size.
        If the reset limit is reached, it triggers a full grid reset. Also triggers a visual indicator.
        """
        self.reset_count += 1
        reset_dim = self.local_reset_size
        print(f"Conflict at {conflict_coords}. Performing {reset_dim}x{reset_dim} local reset... (Total Resets: {self.reset_count})")


        if self.reset_count >= self.max_local_resets_threshold:
            print(f"--- MAX LOCAL RESETS ({self.max_local_resets_threshold}) REACHED. TRIGGERING FULL RESET. ---")
            self.full_reset()
            return
        
        cx, cy = conflict_coords

        # --- MODIFIED: Use the hyperparameter for reset area calculation ---
        offset_range = self.local_reset_size // 2
        reset_area_coords = set()
        for y_offset in range(-offset_range, offset_range + 1):
            for x_offset in range(-offset_range, offset_range + 1):
                reset_x, reset_y = cx + x_offset, cy + y_offset
                if 0 <= reset_x < self.width and 0 <= reset_y < self.height:
                    reset_area_coords.add((reset_x, reset_y))
        
        self.reset_visuals.append({
            "conflict_cell": conflict_coords,
            "reset_area": reset_area_coords,
            "timestamp": time.time()
        })
        # --- END MODIFIED ---

        for (reset_x, reset_y) in reset_area_coords:
            cell_to_reset = self.grid[reset_y][reset_x]
            if cell_to_reset.collapsed:
                self.collapsed_count -= 1
            cell_to_reset.collapsed = False
            cell_to_reset.options = self.all_tile_names[:]

    def find_lowest_entropy_cell(self):
        min_entropy = len(self.all_tile_names) + 1
        lowest_entropy_cells = []
        for y in range(self.height):
            for x in range(self.width):
                cell = self.grid[y][x]
                if not cell.collapsed:
                    entropy = cell.entropy()
                    if entropy < min_entropy:
                        min_entropy = entropy
                        lowest_entropy_cells = [(x, y)]
                    elif entropy == min_entropy:
                        lowest_entropy_cells.append((x, y))
        if lowest_entropy_cells:
            return random.choice(lowest_entropy_cells)
        return None

    def propagate(self, initial_coords):
        """
        Propagates constraints using the pre-built directional graphs.
        Returns conflict coordinates on failure, otherwise None.
        """
        stack = [initial_coords]
        dir_map = {
            (0, -1): self.adjacency_graphs['up'],
            (1, 0):  self.adjacency_graphs['right'],
            (0, 1):  self.adjacency_graphs['down'],
            (-1, 0): self.adjacency_graphs['left']
        }

        while stack:
            x, y = stack.pop()
            current_cell_options = self.grid[y][x].options
            if not current_cell_options: continue

            for i, (dx, dy) in enumerate([(0, -1), (1, 0), (0, 1), (-1, 0)]):
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    neighbor = self.grid[ny][nx]
                    if neighbor.collapsed: continue

                    graph = dir_map[(dx, dy)]
                    valid_neighbor_options = set()
                    for option_name in current_cell_options:
                        valid_neighbor_options.update(graph.successors(option_name))
                    
                    initial_option_count = len(neighbor.options)
                    neighbor.options = [opt for opt in neighbor.options if opt in valid_neighbor_options]
                    
                    if not neighbor.options:
                        return (nx, ny) # Return conflict coordinates
                    
                    if len(neighbor.options) < initial_option_count and (nx, ny) not in stack:
                        stack.append((nx, ny))
        return None # No conflict

    def step(self):
        """
        Performs one step of the WFC algorithm: observe, collapse, and propagate.
        If a conflict occurs, it triggers a local reset instead of backtracking.
        """
        if self.generation_complete:
            return

        coords = self.find_lowest_entropy_cell()
        if coords is None:
            self.end_time = time.time()
            self.generation_complete = True
            print("\nMap generation successful!")
            return

        self.steps_taken += 1
        x, y = coords
        cell_to_collapse = self.grid[y][x]
        
        options = cell_to_collapse.options
        if not options:
            self.local_reset((x, y))
            return

        option_weights = [self.weights_map.get(opt, 1.0) for opt in options]
        chosen_option = random.choices(options, weights=option_weights, k=1)[0]
        
        cell_to_collapse.options = [chosen_option]
        cell_to_collapse.collapsed = True
        self.collapsed_count += 1

        conflict_coords = self.propagate((x, y))
        
        if conflict_coords:
            self.local_reset(conflict_coords)

def draw_grid(screen, wfc_instance, font):
    screen.fill(UNCOLLAPSED_COLOR)

    # --- NEW: Handle reset visualization ---
    current_time = time.time()
    # Filter out old visuals
    wfc_instance.reset_visuals = [
        viz for viz in wfc_instance.reset_visuals
        if current_time - viz["timestamp"] < RESET_VIZ_DURATION
    ]

    # Create sets of coordinates to color for quick lookups
    conflict_cells_to_draw = {viz["conflict_cell"] for viz in wfc_instance.reset_visuals}
    reset_areas_to_draw = set()
    for viz in wfc_instance.reset_visuals:
        reset_areas_to_draw.update(viz["reset_area"])
    # --- END NEW ---

    for y in range(wfc_instance.height):
        for x in range(wfc_instance.width):
            cell_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

            # --- NEW: Check if this cell should be highlighted and draw it ---
            pos = (x, y)
            if pos in conflict_cells_to_draw:
                pygame.draw.rect(screen, CONFLICT_COLOR, cell_rect)
                continue # Skip to the next cell to avoid drawing over the highlight
            elif pos in reset_areas_to_draw:
                pygame.draw.rect(screen, RESET_AREA_COLOR, cell_rect)
                continue # Skip to the next cell
            # --- END NEW ---
            
            # If not highlighted, use original drawing logic
            cell = wfc_instance.grid[y][x]
            if cell.collapsed:
                tile_name = cell.options[0]
                tile_surface = wfc_instance.unique_tiles[tile_name]
                screen.blit(tile_surface, cell_rect.topleft)
            elif font:
                entropy = cell.entropy()
                text_surface = font.render(str(entropy), True, ENTROPY_TEXT_COLOR)
                text_rect = text_surface.get_rect(center=cell_rect.center)
                screen.blit(text_surface, text_rect)

def draw_metrics(screen, wfc_instance, font):
    if not wfc_instance.generation_complete: return
    
    overlay = pygame.Surface((380, 175), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    
    total_cells = wfc_instance.width * wfc_instance.height
    completion_time = wfc_instance.end_time - wfc_instance.start_time

    lines = [
        ("Generation Complete!", (255, 255, 255)),
        (f"Time Elapsed: {completion_time:.2f} seconds", (200, 200, 200)),
        (f"Cells Collapsed: {wfc_instance.collapsed_count} / {total_cells}", (200, 200, 200)),
        (f"Decisions Made: {wfc_instance.steps_taken}", (200, 200, 200)),
        (f"Local Resets ({wfc_instance.local_reset_size}x{wfc_instance.local_reset_size}): {wfc_instance.reset_count}", (200, 200, 200)),
        ("Press 'R' for a full reset", (255, 255, 0))
    ]
    
    for i, (text, color) in enumerate(lines):
        text_surface = font.render(text, True, color)
        overlay.blit(text_surface, (15, 10 + i * 25))

    screen.blit(overlay, overlay.get_rect(center=screen.get_rect().center))

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("WFC with Graph Propagation & Local Reset")
    clock = pygame.time.Clock()
    metrics_font = pygame.font.Font(None, 28)
    entropy_font = pygame.font.Font(None, 14) if TILE_SIZE >= 16 else None

    unique_tiles, adjacency_graphs = create_procedural_tiles_and_rules()
    
    wfc = WaveFunctionCollapse(
        GRID_WIDTH, 
        GRID_HEIGHT, 
        unique_tiles, 
        adjacency_graphs, 
        TILE_WEIGHTS, 
        MAX_RESETS_BEFORE_FULL_RESET,
        LOCAL_RESET_SIZE
    )

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                wfc.full_reset()

        if not wfc.generation_complete:
            steps_per_frame = 20
            for _ in range(steps_per_frame):
                 if not wfc.generation_complete:
                    wfc.step()

        draw_grid(screen, wfc, entropy_font)
        draw_metrics(screen, wfc, metrics_font)
        pygame.display.flip()
        
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()
