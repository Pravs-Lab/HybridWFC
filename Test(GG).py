import csv
import time
import pygame
import importlib.util  # Import the library to load your file
import sys

# --- Configuration ---
NUM_RUNS = 1000
OUTPUT_FILE = 'wfc_GG.csv'
USER_SCRIPT_NAME = 'Standard(GlobalReset).py'  # The exact name of your file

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
    # The 'adjacency_rules' variable here will correctly hold the
    # dictionary of NetworkX graphs returned by the new function.
    unique_tiles, adjacency_rules = wfc_model.create_procedural_tiles_and_rules()
    
    # Get a sorted list of tile names for consistent CSV column order
    tile_names = sorted(list(unique_tiles.keys()))
    
    # 4. Prepare the CSV file and write headers
    print(f"Starting {NUM_RUNS} simulations. Writing results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Create headers (these metrics are all still present)
        headers = ['run_id', 'completion_time_s', 'contradiction_count', 'total_decisions']
        tile_headers = [f'count_{name}' for name in tile_names]
        headers.extend(tile_headers)
        writer.writerow(headers)

        # 5. Run the simulations
        for i in range(NUM_RUNS):
            run_id = i + 1
            print(f"--- Starting Run {run_id}/{NUM_RUNS} ---")

            # Create a new WFC instance for each run
            # The 'adjacency_rules' (graph dict) is passed to the
            # constructor, which now expects it as 'adjacency_graphs'.
            # This works perfectly.
            wfc = wfc_model.WaveFunctionCollapse(
                wfc_model.GRID_WIDTH,
                wfc_model.GRID_HEIGHT,
                unique_tiles,
                adjacency_rules,
                wfc_model.TILE_WEIGHTS
            )

            # Run the simulation loop until complete
            while not wfc.generation_complete:
                wfc.step()
            
            # 6. Simulation is complete, collect metrics
            # All these attributes are unchanged in your new script.
            completion_time = wfc.end_time - wfc.start_time
            contradictions = wfc.contradiction_count
            total_decisions = wfc.total_steps_taken
            
            # Get the tile distribution dictionary
            # This method is unchanged.
            tile_counts_dict = wfc.get_tile_distribution()
            
            # Order the counts to match the CSV headers
            tile_counts_list = [tile_counts_dict[name] for name in tile_names]
            
            # 7. Write data row to CSV
            row_data = [run_id, completion_time, contradictions, total_decisions]
            row_data.extend(tile_counts_list)
            writer.writerow(row_data)

            # This print statement from your code will appear for each run
            # when print_tile_distribution() is called.
            print(f"Run {run_id} complete. Time: {completion_time:.2f}s, Contradictions: {contradictions}")

    # 8. Clean up
    pygame.quit()
    print(f"\nAll {NUM_RUNS} simulations finished. Data saved to {OUTPUT_FILE}.")

if __name__ == '__main__':
    run_headless_simulation()