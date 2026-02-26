# File System Assistant

A Python-based file system interaction module with LLM integration for natural language file operations. Designed to read, search, and manage resume files using structured tool interfaces that integrate seamlessly with LLM function calling (OpenAI / Anthropic).

---

## Features

- **Read Resume Files** — Extract text from PDF, TXT, and DOCX files with metadata
- **List Directory Contents** — Scan directories with optional extension filtering
- **Write Files** — Create files with automatic directory creation
- **Keyword Search** — Case-insensitive search with contextual line matches
- **LLM Integration** — Natural language queries powered by OpenAI or Anthropic function calling
- **Interactive CLI** — Conversational interface for hands-free file operations
- **Comprehensive Tests** — Full test suite with pytest

---

## Project Structure

```
File_System_Assistant/
├── src/
│   ├── __init__.py                 # Package initialization
│   ├── fs_tools.py                 # Core file system tools (Part A)
│   └── llm_file_assistant.py       # LLM integration module (Part B)
├── tests/
│   ├── __init__.py                 # Test package initialization
│   ├── test_fs_tools.py            # Unit tests for fs_tools
│   └── test_llm_file_assistant.py  # Unit tests for LLM assistant
├── sample_data/
│   ├── resume_alice_chen.txt       # Senior Backend Engineer (Python/Go)
│   ├── resume_marcus_johnson.txt   # Mid Frontend Developer (React/TS)
│   ├── resume_priya_sharma.txt     # Mid Data Scientist (ML/Python)
│   ├── resume_james_nakamura.txt   # Senior DevOps Engineer (AWS/K8s)
│   ├── resume_emily_rodriguez.txt  # Junior Full-Stack Developer (JS)
│   ├── resume_daniel_okafor.txt    # Mid Backend Developer (Java)
│   ├── resume_sofia_petrov.txt     # Senior ML Engineer (Python/PyTorch)
│   ├── resume_raj_patel.pdf        # Senior Cloud Architect (AWS/Azure)
│   └── resume_lisa_kim.pdf         # Mid Mobile Developer (Swift/Kotlin)
├── generate_pdf_resumes.py         # Script to regenerate PDF samples
├── requirements.txt                # Python dependencies (pinned versions)
├── pytest.ini                      # Pytest configuration
├── package.json                    # Node.js package metadata
├── .env.example                    # Environment variable template
├── .gitignore                      # Git ignore rules
└── README.md                       # This file
```

---

## Setup Instructions

### Prerequisites

- **Python 3.9+** installed on your system
- **Node.js 18+** (for package.json / optional tooling)
- An API key for **OpenAI** or **Anthropic** (for LLM features)

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Src/File_System_Assistant
```

### 2. Create a Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your API key(s)
# OPENAI_API_KEY=sk-your-key-here
# or
# ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 5. Install Node.js Dependencies (Optional)

```bash
npm install
```

---

## How to Run

### Interactive CLI Mode

Start the interactive assistant for natural language file queries:

```bash
# Using OpenAI (default)
python -m src.llm_file_assistant

# Using Anthropic
LLM_PROVIDER=anthropic python -m src.llm_file_assistant
```

### Direct Tool Usage (Python API)

```python
from src.fs_tools import read_file, list_files, write_file, search_in_file

# Read a resume file
result = read_file("sample_data/resume_alice_chen.txt")
print(result["content"])

# List all TXT resumes
files = list_files("sample_data", extension=".txt")
for f in files:
    print(f"{f['name']} - {f['size_human']}")

# Search for Python skills across a resume
matches = search_in_file("sample_data/resume_alice_chen.txt", "Python")
print(f"Found {matches['match_count']} matches")

# Write a summary file
write_file("output/summary.txt", "Resume analysis complete.")
```

### Programmatic LLM Usage

```python
from src.llm_file_assistant import FileAssistant

assistant = FileAssistant(provider="openai")

# Natural language queries
response = assistant.ask("Read all resumes in the sample_data folder")
print(response)

response = assistant.ask("Find resumes mentioning Python experience")
print(response)

response = assistant.ask("Create a summary file for resume_alice_chen.txt")
print(response)
```

---

## How to Use Sample Data

The `sample_data/` directory contains 9 fictional resume files covering different:

| Resume | Level | Domain | Format |
|--------|-------|--------|--------|
| Alice Chen | Senior | Backend (Python/Go) | TXT |
| Marcus Johnson | Mid | Frontend (React/TS) | TXT |
| Priya Sharma | Mid | Data Science (ML) | TXT |
| James Nakamura | Senior | DevOps (AWS/K8s) | TXT |
| Emily Rodriguez | Junior | Full-Stack (JS) | TXT |
| Daniel Okafor | Mid | Backend (Java) | TXT |
| Sofia Petrov | Senior | ML Engineering | TXT |
| Raj Patel | Senior | Cloud Architecture | PDF |
| Lisa Kim | Mid | Mobile Development | PDF |

To regenerate the PDF samples (requires `reportlab`):

```bash
pip install reportlab
python generate_pdf_resumes.py
```

---

## Testing Instructions

Run the full test suite:

```bash
# Run all tests with verbose output
pytest -v

# Run only fs_tools tests
pytest tests/test_fs_tools.py -v

# Run only LLM assistant tests
pytest tests/test_llm_file_assistant.py -v

# Run with coverage report
pytest --cov=src --cov-report=html
```

### Expected Test Output

```
tests/test_fs_tools.py::TestReadFile::test_read_txt_file_success PASSED
tests/test_fs_tools.py::TestReadFile::test_read_nonexistent_file PASSED
tests/test_fs_tools.py::TestListFiles::test_list_all_files PASSED
tests/test_fs_tools.py::TestWriteFile::test_write_file_success PASSED
tests/test_fs_tools.py::TestSearchInFile::test_search_keyword_found PASSED
...
```

---

## Example Queries for the LLM Assistant

| Query | What Happens |
|-------|-------------|
| "Read all resumes in the sample_data folder" | Lists and reads all resume files |
| "Find resumes mentioning Python experience" | Searches each resume for "Python" keyword |
| "Create a summary file for resume_alice_chen.txt" | Reads the resume, generates summary, writes to file |
| "List all PDF files in sample_data" | Lists files filtered by `.pdf` extension |
| "Who has the most experience with Kubernetes?" | Searches resumes for Kubernetes mentions |

---

## Future Improvements

- [ ] Add DOCX sample resumes
- [ ] Implement recursive directory scanning
- [ ] Add resume comparison and ranking features
- [ ] Support for additional file formats (HTML, Markdown)
- [ ] Batch processing for large resume directories
- [ ] Structured resume parsing (extract name, skills, experience into JSON)
- [ ] Add streaming support for LLM responses
- [ ] Integration with vector databases for semantic resume search
- [ ] Web UI using FastAPI or Streamlit

---

## License

This project is provided as-is for educational and demonstration purposes. See the repository root for license details.
