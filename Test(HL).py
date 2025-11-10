import csv
import time
import pygame
import importlib.util  # Import the library to load your file
import sys

# --- Configuration ---
NUM_RUNS = 1000
# --- MODIFIED: Changed output file name ---
OUTPUT_FILE = 'wfc_HL.csv'
# --- MODIFIED: Changed script name to your hybrid model ---
USER_SCRIPT_NAME = 'Hybrid(Graph and local reset).py'

def load_wfc_module(filename):
    """
    Dynamically loads the user's WFC script as a module
    using its file path.
    """
    try:
        spec = importlib.util.spec_from_file_location("wfc_model", filename)
        if spec is None:
            print(f"Error: Could not load spec for {filename}.")
            print("Please make sure the file is in the same directory as this script.")
            sys.exit(1)
            
        wfc_model = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wfc_model)
        return wfc_model
    except FileNotFoundError:
        print(f"Error: File not found: {filename}")
        print("Please make sure your script is named exactly that and is in the same folder.")
        sys.exit(1)

def run_headless_simulation():
    """
    Runs a single WFC simulation without any visualization
    and returns the key metrics.
    """
    # 1. Load your script dynamically
    print(f"Loading WFC model from {USER_SCRIPT_NAME}...")
    wfc_model = load_wfc_module(USER_SCRIPT_NAME)

    # 2. Initialize Pygame (required by create_procedural_tiles_and_rules)
    pygame.init()

    # 3. Load tiles and rules
    # This print statement from your code will appear once.
    unique_tiles, adjacency_graphs = wfc_model.create_procedural_tiles_and_rules()
    
    # Get a sorted list of tile names for consistent CSV column order
    tile_names = sorted(list(unique_tiles.keys()))
    
    # 4. Prepare the CSV file and write headers
    print(f"Starting {NUM_RUNS} simulations. Writing results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # --- MODIFIED: Changed 'total_backtracks' to 'total_local_resets' ---
        headers = ['run_id', 'completion_time_s', 'total_local_resets', 'total_decisions']
        tile_headers = [f'count_{name}' for name in tile_names]
        headers.extend(tile_headers)
        writer.writerow(headers)

        # 5. Run the simulations
        for i in range(NUM_RUNS):
            run_id = i + 1
            print(f"--- Starting Run {run_id}/{NUM_RUNS} ---")

            # Create a new WFC instance for each run
            # The hybrid model's __init__ calls full_reset() automatically
            # --- MODIFIED: Updated constructor to match the hybrid script ---
            wfc = wfc_model.WaveFunctionCollapse(
                wfc_model.GRID_WIDTH,
                wfc_model.GRID_HEIGHT,
                unique_tiles,
                adjacency_graphs,
                wfc_model.TILE_WEIGHTS,
                wfc_model.MAX_RESETS_BEFORE_FULL_RESET # <-- Added this argument
            )

            # --- MODIFIED: Simplified simulation loop ---
            # The hybrid script's wfc.step() and wfc.local_reset()
            # handle all the reset logic internally. We just need to
            # call step() until it's done.
            while not wfc.generation_complete:
                wfc.step()
            
            # 6. Simulation is complete, collect metrics
            # --- MODIFIED: Metrics now come from the hybrid script's properties ---
            
            # The hybrid script resets 'start_time' on a full_reset,
            # so this correctly measures the time for the final successful run.
            completion_time = wfc.end_time - wfc.start_time
            total_local_resets = wfc.reset_count # Use reset_count
            total_decisions = wfc.steps_taken   # Use steps_taken
            
            # --- MODIFIED: Manually get tile distribution ---
            # The hybrid script does not have a 'get_tile_distribution' method.
            # We add the logic for it here.
            tile_counts_dict = {name: 0 for name in tile_names}
            for y in range(wfc.height):
                for x in range(wfc.width):
                    if wfc.grid[y][x].collapsed:
                        tile_name = wfc.grid[y][x].options[0]
                        if tile_name in tile_counts_dict:
                            tile_counts_dict[tile_name] += 1
            
            # Order the counts to match the CSV headers
            tile_counts_list = [tile_counts_dict[name] for name in tile_names]
            
            # 7. Write data row to CSV
            # --- MODIFIED: Use the new metric variables ---
            row_data = [run_id, completion_time, total_local_resets, total_decisions]
            row_data.extend(tile_counts_list)
            writer.writerow(row_data)

            # --- MODIFIED: Updated print statement ---
            print(f"Run {run_id} complete. Time: {completion_time:.2f}s, Resets: {total_local_resets}")

    # 8. Clean up
    pygame.quit()
    print(f"\nAll {NUM_RUNS} simulations finished. Data saved to {OUTPUT_FILE}.")

if __name__ == '__main__':
    run_headless_simulation()