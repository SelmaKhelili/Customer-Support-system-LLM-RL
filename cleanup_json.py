#!/usr/bin/env python3
"""
JSON Data Cleanup Script
Reads JSONL file, removes exact duplicates, and outputs clean JSON
"""

import json
import re
from pathlib import Path
from collections import defaultdict

# File paths
input_file = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\agentic_data_11k.jsonl"
output_file = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\Final_telecom_data.json"
duplicates_report = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\duplicates_report.json"

def find_exact_duplicates(data):
    """
    Find exact duplicates in the data
    Returns unique entries and duplicate information
    """
    seen = {}
    unique_data = []
    duplicates_info = defaultdict(list)
    
    for idx, item in enumerate(data):
        # Convert item to a hashable format (JSON string)
        try:
            item_str = json.dumps(item, sort_keys=True, ensure_ascii=False)
            
            if item_str in seen:
                # This is a duplicate
                duplicates_info[seen[item_str]].append(idx)
            else:
                # First occurrence
                seen[item_str] = idx
                unique_data.append(item)
        except (TypeError, ValueError) as e:
            print(f"⚠ Warning: Could not serialize item at index {idx}: {e}")
            unique_data.append(item)
    
    return unique_data, duplicates_info

def report_duplicates(duplicates_info, original_count, unique_count):
    """
    Generate a report of duplicates found
    """
    duplicate_count = original_count - unique_count
    
    print(f"\n{'='*60}")
    print(f"DUPLICATE ANALYSIS")
    print(f"{'='*60}")
    print(f"Original entries: {original_count}")
    print(f"Unique entries: {unique_count}")
    print(f"Exact duplicates removed: {duplicate_count}")
    
    if duplicates_info:
        print(f"\nDuplicate groups found: {len(duplicates_info)}")
        for original_idx, duplicate_indices in duplicates_info.items():
            print(f"  - Original at index {original_idx}, duplicated {len(duplicate_indices)} times (indices: {duplicate_indices[:5]}{'...' if len(duplicate_indices) > 5 else ''})")
    
    print(f"{'='*60}\n")
    
    return {
        "original_count": original_count,
        "unique_count": unique_count,
        "duplicates_removed": duplicate_count,
        "duplicate_groups": len(duplicates_info),
        "details": {str(k): v for k, v in duplicates_info.items()}
    }

def clean_json_file(input_path, output_path, report_path=None):
    """
    Read JSONL file, remove exact duplicates, and write clean JSON
    """
    try:
        print(f"Reading from: {input_path}")
        
        # Read JSONL file (one JSON object per line)
        data = []
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:
                        try:
                            obj = json.loads(line)
                            data.append(obj)
                        except json.JSONDecodeError as e:
                            print(f"⚠ Warning: Line {line_num} could not be parsed: {e}")
                            continue
            
            print(f"✓ JSONL file read successfully")
        except Exception as e:
            print(f"✗ Error reading JSONL: {e}")
            return False
        
        original_count = len(data)
        print(f"Loaded {original_count} entries")
        
        # Check for exact duplicates
        print("\nChecking for exact duplicates...")
        unique_data, duplicates_info = find_exact_duplicates(data)
        unique_count = len(unique_data)
        
        # Report duplicates
        report = report_duplicates(duplicates_info, original_count, unique_count)
        
        # Write clean JSON with proper formatting
        print(f"\nWriting to: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(unique_data, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Clean JSON written successfully")
        
        # Write duplicate report if path provided
        if report_path:
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            print(f"✓ Duplicate report written to: {report_path}")
        
        # Verify the output
        with open(output_path, 'r', encoding='utf-8') as f:
            verify_data = json.load(f)
        
        print(f"✓ Output verified: {len(verify_data)} entries")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def extract_objects_manually(content):
    """
    Fallback: Extract individual JSON objects from malformed file
    """
    objects = []
    
    # Find all JSON-like objects (starting with { and ending with })
    # This is a simple pattern - adjust if needed
    pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    
    matches = re.finditer(pattern, content, re.DOTALL)
    
    for match in matches:
        try:
            obj = json.loads(match.group())
            objects.append(obj)
        except json.JSONDecodeError:
            continue
    
    return objects

if __name__ == "__main__":
    print("=" * 60)
    print("JSON Data Cleanup Script")
    print("Processing JSONL → JSON with Duplicate Detection")
    print("=" * 60)
    print()
    
    success = clean_json_file(input_file, output_file, duplicates_report)
    
    print()
    if success:
        print("✓ Cleanup completed successfully!")
    else:
        print("✗ Cleanup failed. Please check the errors above.")
    
    print("=" * 60)
