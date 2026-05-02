import json
import os

def create_chunks(input_file, output_dir, chunk_size=30):
    """
    Reads a large JSON file and splits it into smaller JSON files.

    Args:
        input_file (str): The path to the input JSON file.
        output_dir (str): The directory to save the chunk files.
        chunk_size (int): The number of samples per chunk file.
    """
    # Create the output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Read the large JSON file
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Split the data into chunks and write to files
    for i in range(0, len(data), chunk_size):
        chunk = data[i:i + chunk_size]
        chunk_number = (i // chunk_size) + 1
        output_file = os.path.join(output_dir, f"chunk{chunk_number:04d}.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(chunk, f, indent=2, ensure_ascii=False)
        print(f"Created {output_file}")

if __name__ == "__main__":
    create_chunks(
        input_file="artifacts/processed/data_merged.json",
        output_dir="artifacts/processed/chunks"
    )
