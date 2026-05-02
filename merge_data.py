#!/usr/bin/env python3
"""
JSON Data Merge Script with Duplicate Detection
Merges all data files in artifacts/raw, identifies duplicates,
and reports inter/intra duplicate statistics
"""

import json
import os
from pathlib import Path
from collections import defaultdict

# Configuration
DATA_DIR = r"d:\desktop\2025-2026\RL\RL project\artifacts\raw"
OUTPUT_FILE = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\data_merged.json"

def load_json_file(filepath):
    """Load and parse a JSON file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"  ✗ Error loading {filepath}: {e}")
        return []

def create_entry_key(entry):
    """Create a unique key for an entry: (instruction, output, lang)"""
    if isinstance(entry, dict):
        instruction = entry.get('instruction', '').strip()
        output = entry.get('output', '').strip()
        lang = entry.get('lang', '').strip()
        return (instruction, output, lang)
    return None

def merge_data_files():
    """
    Merge all JSON data files with duplicate detection
    """
    print("=" * 70)
    print("JSON Data Merge Script with Duplicate Detection")
    print("=" * 70)
    print()
    
    # Find all JSON files in data directory
    json_files = sorted(Path(DATA_DIR).glob("*.json"))
    json_files = [f for f in json_files if f.name != "data_merged.json"]  # Exclude output file
    
    if not json_files:
        print("✗ No JSON files found in the directory")
        return False
    
    print(f"Found {len(json_files)} JSON files to merge:")
    for f in json_files:
        print(f"  • {f.name}")
    print()
    
    # Statistics tracking
    stats = {
        'total_entries': 0,
        'total_unique': 0,
        'files': {},
        'duplicates': defaultdict(list),  # {key: [file1, file2, ...]}
        'intra_duplicates': defaultdict(int),  # {filename: count}
        'inter_duplicates': defaultdict(list),  # {key: [file1, file2, ...]}
    }
    
    all_entries = []
    seen_entries = {}  # {key: (entry, first_file, count)}
    
    # Process each file
    for filepath in json_files:
        filename = filepath.name
        print(f"Processing: {filename}...")
        
        data = load_json_file(filepath)
        
        if not isinstance(data, list):
            print(f"  ✗ File is not a JSON array, skipping")
            continue
        
        file_intra_dupes = 0
        file_entries_before = len(all_entries)
        
        # Track entries within this file
        file_seen = {}
        
        for entry in data:
            key = create_entry_key(entry)
            if not key or not key[0]:  # Skip invalid entries
                continue
            
            stats['total_entries'] += 1
            
            # Check for intra-file duplicates
            if key in file_seen:
                file_intra_dupes += 1
                stats['intra_duplicates'][filename] += 1
                print(f"  ⚠ Intra-duplicate found in {filename}")
                continue
            
            file_seen[key] = True
            
            # Check for inter-file duplicates
            if key in seen_entries:
                prev_entry, prev_file, count = seen_entries[key]
                stats['duplicates'][key].append((prev_file, filename))
                stats['inter_duplicates'][key].append((prev_file, filename))
                seen_entries[key] = (prev_entry, prev_file, count + 1)
                print(f"  ⚠ Inter-duplicate found (previously in {prev_file})")
                continue
            
            # New unique entry
            all_entries.append(entry)
            seen_entries[key] = (entry, filename, 1)
        
        file_entries_added = len(all_entries) - file_entries_before
        stats['files'][filename] = {
            'total': len(data),
            'unique': file_entries_added,
            'intra_dupes': file_intra_dupes
        }
        
        print(f"  ✓ Loaded {file_entries_added} unique entries (out of {len(data)} total)")
        print()
    
    stats['total_unique'] = len(all_entries)
    
    # Write merged file
    print(f"Writing merged file: {OUTPUT_FILE}...")
    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_entries, f, ensure_ascii=False, indent=2)
        print(f"✓ Merged file written successfully")
    except Exception as e:
        print(f"✗ Error writing file: {e}")
        return False
    
    # Verify output
    try:
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            verify = json.load(f)
        print(f"✓ Output verified: {len(verify)} entries")
    except Exception as e:
        print(f"✗ Verification failed: {e}")
        return False
    
    # Print comprehensive statistics
    print()
    print("=" * 70)
    print("MERGE STATISTICS")
    print("=" * 70)
    print()
    
    print("FILE SUMMARY:")
    print("-" * 70)
    for filename in sorted(stats['files'].keys()):
        info = stats['files'][filename]
        print(f"  {filename}:")
        print(f"    Total entries:     {info['total']}")
        print(f"    Unique entries:    {info['unique']}")
        print(f"    Intra-duplicates:  {info['intra_dupes']}")
    
    print()
    print("OVERALL STATISTICS:")
    print("-" * 70)
    print(f"  Total entries processed: {stats['total_entries']}")
    print(f"  Total unique entries:    {stats['total_unique']}")
    print(f"  Total duplicates removed: {stats['total_entries'] - stats['total_unique']}")
    
    # Intra-file duplicates
    intra_dup_count = sum(stats['intra_duplicates'].values())
    if intra_dup_count > 0:
        print()
        print("INTRA-FILE DUPLICATES (within same file):")
        print("-" * 70)
        for filename, count in sorted(stats['intra_duplicates'].items()):
            if count > 0:
                print(f"  {filename}: {count} duplicate(s)")
    
    # Inter-file duplicates
    inter_dup_count = len(stats['inter_duplicates'])
    if inter_dup_count > 0:
        print()
        print("INTER-FILE DUPLICATES (across different files):")
        print("-" * 70)
        print(f"  Total unique entries appearing in multiple files: {inter_dup_count}")
        
        # Group by file pair
        file_pairs = defaultdict(int)
        for key, files in stats['inter_duplicates'].items():
            for prev_file, curr_file in files:
                pair = tuple(sorted([prev_file, curr_file]))
                file_pairs[pair] += 1
        
        for (file1, file2), count in sorted(file_pairs.items()):
            print(f"  Between {file1} and {file2}: {count} duplicate(s)")
    
    print()
    print("=" * 70)
    if intra_dup_count == 0 and inter_dup_count == 0:
        print("✓ No duplicates found - all entries are unique!")
    else:
        print(f"⚠ Duplicates found: {intra_dup_count} intra + {inter_dup_count} inter")
    print("=" * 70)
    
    return True

if __name__ == "__main__":
    success = merge_data_files()
    print()
    if success:
        print("✓ Merge completed successfully!")
    else:
        print("✗ Merge failed. Check errors above.")
