# VicRaptors - Autonomous CI/CD Repair System

An intelligent autonomous system that automatically detects, analyzes, and repairs code failures in GitHub repositories.

## 🎯 Overview

This system uses a multi-agent architecture to:
1. **Stage 0**: Clone repos, run tests, collect failure data
2. **Agent 1**: Analyze failures and create prioritized repair tasks
3. **Agent 2**: Generate AI-powered code fixes using OpenAI

## 🚀 Quick Start

### Prerequisites
- Docker
- Python 3.11+
- OpenAI API Key

### Setup

1. Clone this repository:
```bash
git clone https://github.com/Amikumarsingh/VicRaptors.git
cd VicRaptors
```

2. Create `.env` file with your OpenAI API key:
```
OPENAI_API_KEY=your_key_here
```

3. Build Docker image:
```bash
docker build -t autonomous-ci:latest .
```

4. Run the system:
```bash
python main.py
```

Enter a GitHub repository URL when prompted.

## 📁 Project Structure

```
.
├── main.py                          # Entry point
├── docker_executor.py               # Orchestrates Docker execution
├── stage_0_data_collection.py       # Data collection & test execution
├── agent_1_failure_intelligence.py  # Failure analysis & prioritization
├── agent_2_repair_generation.py     # AI-powered code repair
├── check_repair.py                  # Verification utility
├── Dockerfile                       # Container configuration
└── run_state/                       # Execution results (generated)
```

## 🧠 Architecture

### Stage 0 - Data Collection
- Clones repository
- Installs dependencies
- Builds file structure, symbol index, dependency map
- Runs pytest with JSON reporting
- Parses failures with detailed trace analysis

### Agent 1 - Failure Intelligence
- Normalizes bug types (SYNTAX, IMPORT, TYPE_ERROR, LOGIC, INDENTATION)
- Groups failures by root cause
- Extracts code context
- Analyzes dependencies
- Prioritizes by impact (fan-out + dependency degree)
- Outputs: `repair_tasks.json`

### Agent 2 - Repair Generation
- Takes highest priority task
- Uses OpenAI GPT-4o-mini for context-aware fixes
- Applies minimal patches
- Preserves code structure
- Outputs: `last_patch_result.json`

## 📊 Output Files

All results are stored in `run_state/`:
- `metadata.json` - Test run summary
- `failures.json` - Detailed failure information
- `repair_tasks.json` - Prioritized repair queue
- `last_patch_result.json` - Latest repair attempt
- `file_structure.json` - Repository structure
- `dependency_map.json` - Import relationships
- `symbol_index.json` - Functions and classes
- `raw_logs.txt` - Full pytest output

## 🔍 Verification

Check repair results:
```bash
python check_repair.py
```

## 🛠️ Technologies

- **Python 3.11**
- **Docker** - Isolated execution environment
- **OpenAI GPT-4o-mini** - Code repair generation
- **pytest** - Test execution
- **pytest-json-report** - Structured test results

## 📝 License

MIT License

## 👥 Team

VicRaptors
