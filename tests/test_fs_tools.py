"""
test_fs_tools.py - Unit tests for the core file system tools module.

Tests cover all four public functions: read_file, list_files, write_file,
and search_in_file, including success paths, error handling, and edge cases.

Run with:
    pytest tests/test_fs_tools.py -v
"""

import os
import tempfile
import shutil
import pytest
from src.fs_tools import read_file, list_files, write_file, search_in_file


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files; cleaned up after test."""
    dirpath = tempfile.mkdtemp(prefix="fsa_test_")
    yield dirpath
    shutil.rmtree(dirpath, ignore_errors=True)


@pytest.fixture
def sample_txt_file(temp_dir):
    """Create a sample TXT file with resume-like content."""
    filepath = os.path.join(temp_dir, "test_resume.txt")
    content = (
        "Name: Jane Doe\n"
        "Email: jane.doe@email.com\n"
        "\n"
        "PROFESSIONAL SUMMARY\n"
        "Software Engineer with 5 years of Python experience.\n"
        "Skilled in Django, Flask, and FastAPI frameworks.\n"
        "\n"
        "SKILLS\n"
        "Python, JavaScript, SQL, Docker, Kubernetes\n"
        "\n"
        "EXPERIENCE\n"
        "Senior Developer at TechCorp (2022-Present)\n"
        "Junior Developer at StartupXYZ (2019-2022)\n"
    )
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


@pytest.fixture
def multiple_files(temp_dir):
    """Create multiple files of different types in the temp directory."""
    files = {
        "resume_a.txt": "Alice - Python Developer",
        "resume_b.txt": "Bob - Java Developer",
        "resume_c.txt": "Charlie - Go Developer",
        "notes.md": "Some markdown notes",
        "data.csv": "name,skill\nAlice,Python",
    }
    for name, content in files.items():
        with open(os.path.join(temp_dir, name), "w", encoding="utf-8") as f:
            f.write(content)
    return temp_dir


# ---------------------------------------------------------------------------
# Tests for read_file
# ---------------------------------------------------------------------------

class TestReadFile:
    """Tests for the read_file function."""

    def test_read_txt_file_success(self, sample_txt_file):
        """Test reading a valid TXT file returns content and metadata."""
        result = read_file(sample_txt_file)

        assert result["status"] == "success"
        assert "Jane Doe" in result["content"]
        assert "Python" in result["content"]
        assert result["metadata"]["extension"] == ".txt"
        assert result["metadata"]["size_bytes"] > 0
        assert result["metadata"]["name"] == "test_resume.txt"

    def test_read_nonexistent_file(self):
        """Test reading a file that doesn't exist returns an error."""
        result = read_file("/nonexistent/path/file.txt")

        assert result["status"] == "error"
        assert "not found" in result["error"].lower()

    def test_read_unsupported_extension(self, temp_dir):
        """Test reading a file with unsupported extension returns an error."""
        filepath = os.path.join(temp_dir, "file.xyz")
        with open(filepath, "w") as f:
            f.write("test content")

        result = read_file(filepath)

        assert result["status"] == "error"
        assert "unsupported" in result["error"].lower()

    def test_read_directory_path(self, temp_dir):
        """Test reading a directory path returns an error."""
        result = read_file(temp_dir)

        assert result["status"] == "error"
        assert "not a file" in result["error"].lower()

    def test_read_file_returns_filepath(self, sample_txt_file):
        """Test that the response includes the resolved file path."""
        result = read_file(sample_txt_file)

        assert result["filepath"] == os.path.abspath(sample_txt_file)


# ---------------------------------------------------------------------------
# Tests for list_files
# ---------------------------------------------------------------------------

class TestListFiles:
    """Tests for the list_files function."""

    def test_list_all_files(self, multiple_files):
        """Test listing all files in a directory."""
        result = list_files(multiple_files)

        assert len(result) == 5
        names = [f["name"] for f in result]
        assert "resume_a.txt" in names
        assert "notes.md" in names

    def test_list_files_with_extension_filter(self, multiple_files):
        """Test listing files filtered by extension."""
        result = list_files(multiple_files, extension=".txt")

        assert len(result) == 3
        for f in result:
            assert f["extension"] == ".txt"

    def test_list_files_extension_without_dot(self, multiple_files):
        """Test that extension filter works without leading dot."""
        result = list_files(multiple_files, extension="txt")

        assert len(result) == 3

    def test_list_files_nonexistent_directory(self):
        """Test listing files in a nonexistent directory returns empty list."""
        result = list_files("/nonexistent/directory")

        assert result == []

    def test_list_files_empty_directory(self, temp_dir):
        """Test listing files in an empty directory returns empty list."""
        empty_dir = os.path.join(temp_dir, "empty")
        os.makedirs(empty_dir)

        result = list_files(empty_dir)

        assert result == []

    def test_list_files_metadata_fields(self, multiple_files):
        """Test that file metadata contains all expected fields."""
        result = list_files(multiple_files)

        for f in result:
            assert "name" in f
            assert "path" in f
            assert "size_bytes" in f
            assert "size_human" in f
            assert "modified" in f
            assert "extension" in f

    def test_list_files_no_matching_extension(self, multiple_files):
        """Test filtering by extension with no matches returns empty list."""
        result = list_files(multiple_files, extension=".pdf")

        assert result == []


# ---------------------------------------------------------------------------
# Tests for write_file
# ---------------------------------------------------------------------------

class TestWriteFile:
    """Tests for the write_file function."""

    def test_write_file_success(self, temp_dir):
        """Test writing content to a new file."""
        filepath = os.path.join(temp_dir, "output.txt")
        content = "This is a test summary."

        result = write_file(filepath, content)

        assert result["status"] == "success"
        assert result["bytes_written"] > 0
        assert os.path.exists(filepath)

        # Verify content was written correctly
        with open(filepath, "r", encoding="utf-8") as f:
            assert f.read() == content

    def test_write_file_creates_directories(self, temp_dir):
        """Test that missing parent directories are created automatically."""
        filepath = os.path.join(temp_dir, "sub", "dir", "output.txt")
        content = "Nested directory test"

        result = write_file(filepath, content)

        assert result["status"] == "success"
        assert os.path.exists(filepath)

    def test_write_file_overwrites_existing(self, temp_dir):
        """Test that writing to an existing file overwrites it."""
        filepath = os.path.join(temp_dir, "existing.txt")

        write_file(filepath, "original content")
        result = write_file(filepath, "new content")

        assert result["status"] == "success"
        with open(filepath, "r", encoding="utf-8") as f:
            assert f.read() == "new content"

    def test_write_file_empty_content(self, temp_dir):
        """Test writing empty content creates an empty file."""
        filepath = os.path.join(temp_dir, "empty.txt")

        result = write_file(filepath, "")

        assert result["status"] == "success"
        assert os.path.getsize(filepath) == 0

    def test_write_file_unicode_content(self, temp_dir):
        """Test writing Unicode content."""
        filepath = os.path.join(temp_dir, "unicode.txt")
        content = "Hello, 世界! Привет! こんにちは!"

        result = write_file(filepath, content)

        assert result["status"] == "success"
        with open(filepath, "r", encoding="utf-8") as f:
            assert f.read() == content


# ---------------------------------------------------------------------------
# Tests for search_in_file
# ---------------------------------------------------------------------------

class TestSearchInFile:
    """Tests for the search_in_file function."""

    def test_search_keyword_found(self, sample_txt_file):
        """Test searching for a keyword that exists in the file."""
        result = search_in_file(sample_txt_file, "Python")

        assert result["status"] == "success"
        assert result["match_count"] >= 1
        assert len(result["matches"]) >= 1
        assert result["keyword"] == "Python"

    def test_search_case_insensitive(self, sample_txt_file):
        """Test that search is case-insensitive."""
        result_lower = search_in_file(sample_txt_file, "python")
        result_upper = search_in_file(sample_txt_file, "PYTHON")

        assert result_lower["match_count"] == result_upper["match_count"]

    def test_search_keyword_not_found(self, sample_txt_file):
        """Test searching for a keyword that doesn't exist."""
        result = search_in_file(sample_txt_file, "Haskell")

        assert result["status"] == "success"
        assert result["match_count"] == 0
        assert result["matches"] == []

    def test_search_empty_keyword(self, sample_txt_file):
        """Test searching with an empty keyword returns an error."""
        result = search_in_file(sample_txt_file, "")

        assert result["status"] == "error"
        assert "empty" in result["error"].lower()

    def test_search_nonexistent_file(self):
        """Test searching in a nonexistent file returns an error."""
        result = search_in_file("/nonexistent/file.txt", "keyword")

        assert result["status"] == "error"
        assert "not found" in result["error"].lower()

    def test_search_match_contains_context(self, sample_txt_file):
        """Test that matches include context lines."""
        result = search_in_file(sample_txt_file, "Django")

        assert result["status"] == "success"
        assert result["match_count"] >= 1

        match = result["matches"][0]
        assert "line_number" in match
        assert "line" in match
        assert "context" in match
        # Context should be multi-line (includes surrounding lines)
        assert "\n" in match["context"]

    def test_search_match_line_number(self, sample_txt_file):
        """Test that match line numbers are correct (1-based)."""
        result = search_in_file(sample_txt_file, "Jane Doe")

        assert result["status"] == "success"
        assert result["matches"][0]["line_number"] == 1

    def test_search_multiple_matches(self, sample_txt_file):
        """Test finding multiple keyword occurrences."""
        result = search_in_file(sample_txt_file, "Developer")

        assert result["status"] == "success"
        # "Senior Developer" and "Junior Developer" should both match
        assert result["match_count"] >= 2
