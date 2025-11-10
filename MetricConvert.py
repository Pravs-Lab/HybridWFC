import csv

# Define the input and output filenames
# The user uploaded 'wfc_SG.csv'
input_filename = 'wfc_HL.csv'
output_filename = 'wfc_HL(Perf).csv'

try:
    # Open the input CSV file for reading
    with open(input_filename, mode='r', newline='', encoding='utf-8') as infile:
        # Open the output CSV file for writing
        with open(output_filename, mode='w', newline='', encoding='utf-8') as outfile:
            
            # Create a CSV reader and writer objects
            reader = csv.reader(infile)
            writer = csv.writer(outfile)
            
            print(f"Reading from {input_filename}...")
            print(f"Writing to {output_filename}...")
            
            # Iterate over each row in the input file
            for row in reader:
                # Check if the row has at least 3 columns
                if len(row) >= 4:
                    # Get only the first 3 columns (index 0, 1, and 2)
                    first_three_columns = row[:4]
                    
                    # Write the new row to the output file
                    writer.writerow(first_three_columns)
                else:
                    # If the row has fewer than 3 columns, write the whole row
                    # This handles rows that might be shorter than expected
                    writer.writerow(row)
            
            print("Processing complete.")
            print(f"The first 3 columns have been saved to {output_filename}.")

except FileNotFoundError:
    print(f"Error: The file '{input_filename}' was not found.")
    print("Please make sure the script is in the same directory as the CSV file.")
except Exception as e:
    print(f"An error occurred: {e}")