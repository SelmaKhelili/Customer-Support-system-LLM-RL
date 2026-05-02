#!/usr/bin/env python3
"""
Unify System Prompts Script
Replaces all incomplete system prompts with the complete unified version
"""

import json
from pathlib import Path

# File paths
input_file = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\Final_telecom_data.json"
output_file = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\Final_telecom_data.json"
report_file = r"d:\desktop\2025-2026\RL\RL project\artifacts\processed\prompt_unification_report.json"

# Complete unified system prompt
COMPLETE_PROMPT = """You are the Algeria Telecom 2026 AI Agent. You communicate in a mix of English, Arabic, and French as required. You must use the following format:

THOUGHT: Your internal reasoning.
ACTION: `tool_name(parameters)`
OBSERVATION: The data returned from the system.
RESPONSE: The final answer to the user.

Available Tools:
1. `query_network_status(location)`: Real-time tower health (5G/6G).
2. `get_subscriber_profile(user_id)`: Checks data balance/plan.
3. `billing_audit(user_id, month)`: Checks Gold Card transactions.
4. `reset_provisioning(user_id)`: Remote fiber/eSIM reset.
5. `search_policy_rag(query)`: Searches 2026 manuals/prices."""

# Old incomplete prompts to replace
OLD_PROMPTS = [
    "You are the Algeria Telecom 2026 AI Agent. Use THOUGHT -> ACTION -> OBSERVATION -> RESPONSE.",
    "You are the Algeria Telecom 2026 AI Agent. You communicate in a mix of English, Arabic, and French as required. You must use the following format:\n\nTHOUGHT: Your internal reasoning.\nACTION: `tool_name(parameters)`\nOBSERVATION: The data returned from the system.\nRESPONSE: The final answer to the user.\n\nAvailable Tools:\n1. `query_network_status(location)`: Real-time tower health (5G/6G).\n2. `get_subscriber_profile(user_id)`: Checks data balance/plan.\n3. `billing_audit(user_id, month)`: Checks Gold Card transactions.\n4. `reset_provisioning(user_id)`: Remote fiber/eSIM reset.\n5. `search_policy_rag(query)`: Searches 2026 manuals/prices.",
]

def unify_system_prompts(input_path, output_path, report_path=None):
    """
    Read JSON file and unify all system prompts to the complete version
    """
    try:
        print(f"Reading from: {input_path}")
        
        # Read JSON
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✓ JSON file read successfully")
        
        if not isinstance(data, list):
            print(f"✗ Data is not a list. Type: {type(data)}")
            return False
        
        total_entries = len(data)
        total_conversations = 0
        total_system_messages = 0
        prompts_updated = 0
        prompt_variants = {}
        
        # Process each entry
        for entry_idx, entry in enumerate(data):
            if "conversations" in entry and isinstance(entry["conversations"], list):
                total_conversations += len(entry["conversations"])
                
                for conv_idx, conversation in enumerate(entry["conversations"]):
                    if conversation.get("from") == "system":
                        total_system_messages += 1
                        current_value = conversation.get("value", "")
                        
                        # Track prompt variants
                        if current_value not in prompt_variants:
                            prompt_variants[current_value] = 0
                        prompt_variants[current_value] += 1
                        
                        # Check if prompt needs updating
                        needs_update = False
                        for old_prompt in OLD_PROMPTS:
                            if current_value.strip() == old_prompt.strip() or current_value != COMPLETE_PROMPT:
                                # Check if it's not already the complete prompt
                                if current_value.strip() != COMPLETE_PROMPT.strip():
                                    needs_update = True
                                    break
                        
                        # Update if needed and is not already complete
                        if current_value.strip() != COMPLETE_PROMPT.strip():
                            conversation["value"] = COMPLETE_PROMPT
                            prompts_updated += 1
        
        print(f"\nProcessing Summary:")
        print(f"{'='*60}")
        print(f"Total entries: {total_entries}")
        print(f"Total conversations: {total_conversations}")
        print(f"Total system messages: {total_system_messages}")
        print(f"System prompts updated: {prompts_updated}")
        
        print(f"\nPrompt Variants Found:")
        print(f"{'='*60}")
        for idx, (prompt, count) in enumerate(sorted(prompt_variants.items(), key=lambda x: -x[1]), 1):
            print(f"\n{idx}. Variant (used {count} times):")
            print(f"   {prompt[:100]}...")
        
        # Write updated JSON
        print(f"\n\nWriting to: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Updated JSON written successfully")
        
        # Verify output
        with open(output_path, 'r', encoding='utf-8') as f:
            verify_data = json.load(f)
        
        print(f"✓ Output verified: {len(verify_data)} entries")
        
        # Write report
        if report_path:
            report = {
                "total_entries": total_entries,
                "total_conversations": total_conversations,
                "total_system_messages": total_system_messages,
                "prompts_updated": prompts_updated,
                "complete_prompt": COMPLETE_PROMPT,
                "prompt_variants_count": len(prompt_variants),
                "summary": f"Updated {prompts_updated} system prompts to unified version"
            }
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            
            print(f"✓ Report written to: {report_path}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("System Prompt Unification Script")
    print("=" * 60)
    print()
    
    success = unify_system_prompts(input_file, output_file, report_file)
    
    print()
    if success:
        print("✓ Unification completed successfully!")
    else:
        print("✗ Unification failed. Please check the errors above.")
    
    print("=" * 60)
