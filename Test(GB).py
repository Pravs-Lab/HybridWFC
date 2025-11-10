import csv
import time
import pygame
import importlib.util  # Import the library to load your file
import sys

# --- Configuration ---
NUM_RUNS = 1000
OUTPUT_FILE = 'wfc_GB.csv'
USER_SCRIPT_NAME = 'Standard(Backtracking).py'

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
    # --- MODIFIED ---
    unique_tiles, adjacency_graphs = wfc_model.create_procedural_tiles_and_rules()
    
    # Get a sorted list of tile names for consistent CSV column order
    tile_names = sorted(list(unique_tiles.keys()))
    
    # 4. Prepare the CSV file and write headers
    print(f"Starting {NUM_RUNS} simulations. Writing results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Create headers
        headers = ['run_id', 'completion_time_s', 'total_backtracks', 'total_decisions']
        tile_headers = [f'count_{name}' for name in tile_names]
        headers.extend(tile_headers)
        writer.writerow(headers)

        # 5. Run the simulations
        for i in range(NUM_RUNS):
            run_id = i + 1
            print(f"--- Starting Run {run_id}/{NUM_RUNS} ---")

            # Create a new WFC instance for each run
            # This automatically calls full_reset(preserve_totals=False)
            # and sets the wfc.total_start_time
            # --- MODIFIED ---
            wfc = wfc_model.WaveFunctionCollapse(
                wfc_model.GRID_WIDTH,
                wfc_model.GRID_HEIGHT,
                unique_tiles,
                adjacency_graphs, # <-- Changed from adjacency_rules
                wfc_model.TILE_WEIGHTS
            )

            # Run the simulation loop until complete
            # This logic correctly matches Standard(Backtracking).py
            while not wfc.generation_complete:
                # Check for automatic grid reset, mimicking the visual script's main loop
                backtracks_this_run = wfc.total_backtrack_count - wfc.last_reset_backtrack_count
                
                if backtracks_this_run > wfc.current_backtrack_limit:
                    print(f"  [Run {run_id}]: Hit {wfc.current_backtrack_limit} backtracks. Resetting grid, preserving totals.")
                    # Increase the limit for this instance, just like in the visual script
                    wfc.current_backtrack_limit += wfc_model.MAX_BACKTRACKS_BEFORE_RESET 
                    
                    # Reset the grid but KEEP the total metrics (time, total backtracks, etc.)
                    wfc.full_reset(preserve_totals=True) 

                wfc.step()
            
            # 6. Simulation is complete, collect metrics
            # These metrics correctly match Standard(Backtracking).py
            completion_time = wfc.end_time - wfc.total_start_time
            contradictions = wfc.total_backtrack_count # Use the total backtrack count
            total_decisions = wfc.total_steps_taken
            
            # Get the tile distribution dictionary
            tile_counts_dict = wfc.get_tile_distribution()
            
            # Order the counts to match the CSV headers
            tile_counts_list = [tile_counts_dict[name] for name in tile_names]
            
            # 7. Write data row to CSV
            row_data = [run_id, completion_time, contradictions, total_decisions]
            row_data.extend(tile_counts_list)
            writer.writerow(row_data)

            # This print statement from your code will appear for each run
            # when print_tile_distribution() is called.
            print(f"Run {run_id} complete. Time: {completion_time:.2f}s, Backtracks: {contradictions}")

    # 8. Clean up
    pygame.quit()
    print(f"\nAll {NUM_RUNS} simulations finished. Data saved to {OUTPUT_FILE}.")

if __name__ == '__main__':
    run_headless_simulation()