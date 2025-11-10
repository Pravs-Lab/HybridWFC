import csv
import time
import pygame
import importlib.util  # Import the library to load your file
import sys

# --- Configuration ---
NUM_RUNS = 1000
# --- MODIFIED: Changed output file name ---
OUTPUT_FILE = 'wfc_HCL60.csv'
# --- MODIFIED: Changed script name to your new hybrid model ---
USER_SCRIPT_NAME = 'Hybrid(Graph and controllable local reset).py'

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
    # We still need the unique_tiles for the WFC constructor
    unique_tiles, adjacency_graphs = wfc_model.create_procedural_tiles_and_rules()
    
    # --- REMOVED: Tile counting logic removed as requested ---
    
    # 4. Prepare the CSV file and write headers
    print(f"Starting {NUM_RUNS} simulations. Writing results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # --- MODIFIED: Headers updated. Removed tile counts, added reset size. ---
        headers = ['run_id', 'completion_time_s', 'total_local_resets', 'total_decisions', 'local_reset_size']
        writer.writerow(headers)

        # 5. Run the simulations
        for i in range(NUM_RUNS):
            run_id = i + 1
            print(f"--- Starting Run {run_id}/{NUM_RUNS} ---")

            # Create a new WFC instance for each run
            # --- MODIFIED: Updated constructor to match the new script ---
            wfc = wfc_model.WaveFunctionCollapse(
                wfc_model.GRID_WIDTH,
                wfc_model.GRID_HEIGHT,
                unique_tiles,
                adjacency_graphs,
                wfc_model.TILE_WEIGHTS,
                wfc_model.MAX_RESETS_BEFORE_FULL_RESET,
                wfc_model.LOCAL_RESET_SIZE # <-- Added this new argument
            )

            # The simulation loop remains simple
            while not wfc.generation_complete:
                wfc.step()
            
            # 6. Simulation is complete, collect metrics
            completion_time = wfc.end_time - wfc.start_time
            total_local_resets = wfc.reset_count
            total_decisions = wfc.steps_taken
            
            # --- REMOVED: Tile distribution counting logic ---
            
            # 7. Write data row to CSV
            # --- MODIFIED: Data row matches new headers ---
            row_data = [run_id, completion_time, total_local_resets, total_decisions, wfc_model.LOCAL_RESET_SIZE]
            writer.writerow(row_data)

            print(f"Run {run_id} complete. Time: {completion_time:.2f}s, Resets: {total_local_resets}")

    # 8. Clean up
    pygame.quit()
    print(f"\nAll {NUM_RUNS} simulations finished. Data saved to {OUTPUT_FILE}.")

if __name__ == '__main__':
    run_headless_simulation()