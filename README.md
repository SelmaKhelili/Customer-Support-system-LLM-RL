# RL Project - Algeria Telecom 2026 AI Agent

A fine-tuning and inference framework for the Qwen model tailored to support Algeria Telecom customer service operations. This project processes conversation data, prepares training datasets, and enables deployment of an intelligent telecom support agent.

## Project Overview

This project develops an AI agent capable of:
- Multi-language support (English, Arabic, French)
- Structured reasoning (THOUGHT -> ACTION -> OBSERVATION -> RESPONSE)
- Integration with telecom-specific tools (network status, billing, provisioning, policy search)
- Training on real customer service interactions
- Inference capabilities for production deployment

## Directory Structure

```
RL project/
├── README.md                          # This file
├── cleanup_json.py                   # JSON data cleanup and duplicate removal
├── create_chunks.py                  # Chunk data into manageable sizes
├── format.py                         # Format and standardize data
├── merge_data.py                     # Merge multiple data sources
├── qwen.py                           # Qwen model fine-tuning and inference
├── notebook1_finetuning.ipynb        # Fine-tuning workflow notebook
├── notebook2_inference.ipynb         # Inference testing notebook
├── artifacts/
│   ├── raw/                          # Original data files
│   │   ├── data.json
│   │   ├── data1.json
│   │   ├── data2_clean.json
│   │   └── dataset.json
│   └── processed/                    # Processed and cleaned data
│       ├── 294_converted.jsonl       # Converted dataset
│       ├── agentic_data_11k.jsonl    # Original JSONL input (11k conversations)
│       ├── Final_telecom_data.json   # Final cleaned output (deduplicated)
│       ├── data_merged.json          # Merged data file
│       ├── duplicates_report.json    # Duplicate analysis report
│       ├── prompt_unification_report.json  # System prompt unification report
│       ├── checkpoint.txt            # Processing checkpoint
│       └── chunks/                   # Chunked data (100+ files)
│           ├── chunk0001.jsonl
│           ├── chunk0002.json
│           └── ... (continues to chunk0100+)
└── venv/                             # Python virtual environment
```

## Data Pipeline

### 1. Data Cleaning (`cleanup_json.py`)
Processes JSONL files and removes exact duplicates:
- Reads JSONL format (one JSON object per line)
- Detects and removes exact duplicate entries
- Outputs clean JSON with proper formatting
- Generates detailed duplicate analysis report

**Usage:**
```bash
python cleanup_json.py
```

**Input:** `artifacts/processed/agentic_data_11k.jsonl`
**Outputs:**
- `Final_telecom_data.json` - Cleaned dataset
- `duplicates_report.json` - Duplicate statistics

### 2. Data Formatting (`format.py`)
Standardizes conversation format and system prompts across all entries.

**Usage:**
```bash
python format.py
```

### 3. Data Merging (`merge_data.py`)
Combines multiple data sources into unified datasets.

**Usage:**
```bash
python merge_data.py
```

### 4. Data Chunking (`create_chunks.py`)
Splits large datasets into smaller chunks for efficient processing and training.

**Usage:**
```bash
python create_chunks.py
```

### 5. Prompt Unification (`unify_system_prompts.py`)
Ensures all conversations use the unified system prompt format.

**Input:** Final_telecom_data.json (2,091 entries, 6,270 conversations)
**Processing:**
- Identifies 5 prompt variants
- Unifies 1,945 system messages to standard format
- Output: Consistent system prompts across all entries

**Generated Report:** `prompt_unification_report.json`

## System Prompt

All conversations use the standardized system prompt:

```
You are the Algeria Telecom 2026 AI Agent. You communicate in a mix of English, Arabic, and French as required. You must use the following format:

THOUGHT: Your internal reasoning.
ACTION: `tool_name(parameters)`
OBSERVATION: The data returned from the system.
RESPONSE: The final answer to the user.

Available Tools:
1. `query_network_status(location)`: Real-time tower health (5G/6G).
2. `get_subscriber_profile(user_id)`: Checks data balance/plan.
3. `billing_audit(user_id, month)`: Checks Gold Card transactions.
4. `reset_provisioning(user_id)`: Remote fiber/eSIM reset.
5. `search_policy_rag(query)`: Searches 2026 manuals/prices.
```

## Model: Qwen (`qwen.py`)

Main script for:
- Loading pre-trained Qwen models
- Fine-tuning on telecom conversation data
- Running inference on customer queries
- Model deployment configuration

**Usage:**
```bash
python qwen.py
```

## Notebooks

### Notebook 1: Fine-Tuning (`notebook1_finetuning.ipynb`)
Complete workflow for fine-tuning the Qwen model:
- Data loading and preprocessing
- Training configuration
- Fine-tuning process
- Model evaluation
- Checkpoint management

### Notebook 2: Inference (`notebook2_inference.ipynb`)
Testing and inference workflow:
- Model loading
- Query processing
- Response generation
- Multi-language testing
- Tool integration testing

## Setup Instructions

### Prerequisites
- Python 3.8+
- GPU (recommended for fine-tuning)
- 16GB+ RAM

### Installation

1. Clone or navigate to the project:
```bash
cd "d:\desktop\2025-2026\RL\RL project"
```

2. Create and activate virtual environment:
```bash
python -m venv venv
venv\Scripts\Activate.ps1
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

Required packages typically include:
- transformers (Qwen model loading)
- torch (or pytorch)
- datasets
- peft (parameter-efficient fine-tuning)
- pandas
- jupyter

## Data Statistics

- Total entries: 2,091
- Total conversations: 6,270
- Original JSONL entries: ~11,000
- After deduplication: Confirmed unique entries
- Languages: English, Arabic, French
- Topics: Network issues, billing, provisioning, policies

## Processing Workflow

1. Load raw JSONL from `artifacts/raw/`
2. Merge and consolidate data
3. Clean JSON and remove duplicates (`cleanup_json.py`)
4. Unify system prompts across all entries
5. Chunk data for training (`create_chunks.py`)
6. Fine-tune Qwen model on processed data
7. Deploy inference endpoint

## Key Features

- Multi-language conversation support
- Structured reasoning with explicit thought process
- Tool-based action execution framework
- Duplicate detection and removal
- Comprehensive data validation and reporting
- Production-ready checkpoint management

## Development Notes

- Data is processed from JSONL to JSON format for compatibility
- All system prompts are unified to ensure consistency
- Duplicate detection uses JSON string comparison (sorted keys)
- Chunk files support parallel processing and distributed training
- Checkpoint files track processing progress

## Troubleshooting

**Issue: JSONL parsing errors**
- Ensure each line in JSONL is valid JSON
- Check for encoding issues (UTF-8)
- Verify no trailing commas or incomplete objects

**Issue: Out of memory during fine-tuning**
- Reduce batch size in training config
- Use smaller chunks from `artifacts/processed/chunks/`
- Enable gradient checkpointing in Qwen config

**Issue: Prompt unification incomplete**
- Run `unify_system_prompts.py` to ensure all entries are standardized
- Check `prompt_unification_report.json` for details

## Future Enhancements

- Support for additional languages
- Real-time tool integration with actual telecom systems
- Advanced prompt optimization
- Model quantization for deployment
- API endpoint for production use
- Monitoring and logging infrastructure

## License

Internal project - Algeria Telecom 2026

## Contact

For questions or issues, refer to project documentation or contact the development team.