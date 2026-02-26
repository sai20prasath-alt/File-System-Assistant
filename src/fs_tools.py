"""
fs_tools.py - Core File System Tools Module

Provides structured tool interfaces for file system operations including:
- Reading resume files (PDF, TXT, DOCX)
- Listing files in directories with optional filtering
- Writing content to files with directory creation
- Searching for keywords within file content

Each function returns structured dictionaries suitable for LLM tool integration.

Usage:
    from src.fs_tools import read_file, list_files, write_file, search_in_file
"""

import os
import re
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

# Configure module-level logger
logger = logging.getLogger(__name__)


def read_file(filepath: str) -> Dict[str, Any]:
    """
    Read a resume file and extract its text content.

    Supports PDF, TXT, and DOCX file formats. Extracts text content and returns
    a structured response with the content and file metadata.

    Args:
        filepath: Absolute or relative path to the file to read.

    Returns:
        A dictionary containing:
            - status (str): "success" or "error"
            - filepath (str): The resolved file path
            - content (str): Extracted text content (on success)
            - metadata (dict): File metadata including name, size, extension,
              and last modified date (on success)
            - error (str): Error description (on failure)

    Raises:
        No exceptions are raised; all errors are captured in the return dict.

    Example:
        >>> result = read_file("sample_data/resume_alice_chen.txt")
        >>> print(result["status"])
        "success"
        >>> print(result["metadata"]["extension"])
        ".txt"
    """
    filepath = os.path.abspath(filepath)
    logger.info("Reading file: %s", filepath)

    # Validate file existence
    if not os.path.exists(filepath):
        logger.error("File not found: %s", filepath)
        return {
            "status": "error",
            "filepath": filepath,
            "error": f"File not found: {filepath}",
        }

    # Validate that it's a file (not a directory)
    if not os.path.isfile(filepath):
        logger.error("Path is not a file: %s", filepath)
        return {
            "status": "error",
            "filepath": filepath,
            "error": f"Path is not a file: {filepath}",
        }

    extension = os.path.splitext(filepath)[1].lower()
    supported_extensions = {".pdf", ".txt", ".docx"}

    if extension not in supported_extensions:
        logger.warning("Unsupported file extension: %s", extension)
        return {
            "status": "error",
            "filepath": filepath,
            "error": (
                f"Unsupported file extension '{extension}'. "
                f"Supported: {', '.join(sorted(supported_extensions))}"
            ),
        }

    try:
        content = _extract_content(filepath, extension)
        metadata = _get_file_metadata(filepath)

        logger.info("Successfully read file: %s (%d chars)", filepath, len(content))
        return {
            "status": "success",
            "filepath": filepath,
            "content": content,
            "metadata": metadata,
        }

    except Exception as exc:
        logger.exception("Error reading file: %s", filepath)
        return {
            "status": "error",
            "filepath": filepath,
            "error": f"Failed to read file: {str(exc)}",
        }


def list_files(directory: str, extension: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    List all files in a directory with optional extension filtering.

    Scans the specified directory (non-recursively) and returns metadata
    for each file found. Can optionally filter by file extension.

    Args:
        directory: Path to the directory to scan.
        extension: Optional file extension filter (e.g., ".pdf", ".txt").
                   The dot prefix is added automatically if missing.

    Returns:
        A list of dictionaries, each containing:
            - name (str): File name
            - path (str): Full file path
            - size_bytes (int): File size in bytes
            - size_human (str): Human-readable file size
            - modified (str): Last modified date in ISO format
            - extension (str): File extension

        Returns an empty list if the directory doesn't exist or contains no
        matching files.

    Example:
        >>> files = list_files("sample_data", extension=".txt")
        >>> for f in files:
        ...     print(f["name"], f["size_human"])
    """
    directory = os.path.abspath(directory)
    logger.info("Listing files in: %s (filter: %s)", directory, extension)

    # Validate directory existence
    if not os.path.exists(directory):
        logger.error("Directory not found: %s", directory)
        return []

    if not os.path.isdir(directory):
        logger.error("Path is not a directory: %s", directory)
        return []

    # Normalize extension filter (ensure it starts with a dot)
    if extension and not extension.startswith("."):
        extension = f".{extension}"

    result: List[Dict[str, Any]] = []

    try:
        for entry in sorted(os.listdir(directory)):
            full_path = os.path.join(directory, entry)

            # Skip directories
            if not os.path.isfile(full_path):
                continue

            file_ext = os.path.splitext(entry)[1].lower()

            # Apply extension filter if provided
            if extension and file_ext != extension.lower():
                continue

            metadata = _get_file_metadata(full_path)
            result.append(metadata)

        logger.info("Found %d file(s) in %s", len(result), directory)

    except PermissionError:
        logger.error("Permission denied accessing directory: %s", directory)
    except OSError as exc:
        logger.exception("OS error listing directory: %s", directory)

    return result


def write_file(filepath: str, content: str) -> Dict[str, Any]:
    """
    Write content to a file, creating directories if needed.

    Creates any missing parent directories before writing. Overwrites existing
    files. Returns a structured response indicating success or failure.

    Args:
        filepath: Path where the file should be written.
        content: Text content to write to the file.

    Returns:
        A dictionary containing:
            - status (str): "success" or "error"
            - filepath (str): The resolved file path
            - bytes_written (int): Number of bytes written (on success)
            - error (str): Error description (on failure)

    Example:
        >>> result = write_file("output/summary.txt", "Resume summary...")
        >>> print(result["status"])
        "success"
    """
    filepath = os.path.abspath(filepath)
    logger.info("Writing file: %s", filepath)

    try:
        # Create parent directories if they don't exist
        parent_dir = os.path.dirname(filepath)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
            logger.debug("Ensured directory exists: %s", parent_dir)

        # Write content to file
        with open(filepath, "w", encoding="utf-8") as file_handle:
            file_handle.write(content)

        bytes_written = os.path.getsize(filepath)
        logger.info("Successfully wrote %d bytes to: %s", bytes_written, filepath)

        return {
            "status": "success",
            "filepath": filepath,
            "bytes_written": bytes_written,
        }

    except PermissionError:
        logger.error("Permission denied writing to: %s", filepath)
        return {
            "status": "error",
            "filepath": filepath,
            "error": f"Permission denied: {filepath}",
        }
    except OSError as exc:
        logger.exception("OS error writing file: %s", filepath)
        return {
            "status": "error",
            "filepath": filepath,
            "error": f"Failed to write file: {str(exc)}",
        }


def search_in_file(filepath: str, keyword: str) -> Dict[str, Any]:
    """
    Search for a keyword in a file's content (case-insensitive).

    Reads the file content and searches for occurrences of the specified
    keyword. Returns matches with surrounding context lines for reference.

    Args:
        filepath: Path to the file to search.
        keyword: The search term (case-insensitive).

    Returns:
        A dictionary containing:
            - status (str): "success" or "error"
            - filepath (str): The resolved file path
            - keyword (str): The search term used
            - match_count (int): Number of matches found (on success)
            - matches (list): List of dicts with line_number, line, and
              context (on success)
            - error (str): Error description (on failure)

    Example:
        >>> result = search_in_file("sample_data/resume_alice_chen.txt", "python")
        >>> print(result["match_count"])
        3
    """
    filepath = os.path.abspath(filepath)
    logger.info("Searching for '%s' in: %s", keyword, filepath)

    if not keyword or not keyword.strip():
        return {
            "status": "error",
            "filepath": filepath,
            "keyword": keyword,
            "error": "Keyword cannot be empty.",
        }

    # First, read the file content using our read_file function
    read_result = read_file(filepath)

    if read_result["status"] == "error":
        return {
            "status": "error",
            "filepath": filepath,
            "keyword": keyword,
            "error": read_result["error"],
        }

    content = read_result["content"]
    lines = content.splitlines()
    matches: List[Dict[str, Any]] = []

    # Compile case-insensitive regex pattern for the keyword
    pattern = re.compile(re.escape(keyword), re.IGNORECASE)

    # Context window: number of lines before/after a match to include
    context_window = 2

    for line_num, line in enumerate(lines, start=1):
        if pattern.search(line):
            # Gather surrounding context lines
            start_idx = max(0, line_num - 1 - context_window)
            end_idx = min(len(lines), line_num + context_window)
            context_lines = lines[start_idx:end_idx]

            matches.append({
                "line_number": line_num,
                "line": line.strip(),
                "context": "\n".join(context_lines),
            })

    logger.info("Found %d match(es) for '%s' in %s", len(matches), keyword, filepath)

    return {
        "status": "success",
        "filepath": filepath,
        "keyword": keyword,
        "match_count": len(matches),
        "matches": matches,
    }


# ---------------------------------------------------------------------------
# Private helper functions
# ---------------------------------------------------------------------------


def _extract_content(filepath: str, extension: str) -> str:
    """
    Extract text content from a file based on its extension.

    Dispatches to the appropriate extraction function depending on the
    file type (TXT, PDF, or DOCX).

    Args:
        filepath: Path to the file.
        extension: Lowercase file extension (e.g., ".pdf").

    Returns:
        Extracted text content as a string.
    """
    if extension == ".txt":
        return _read_text_file(filepath)
    elif extension == ".pdf":
        return _read_pdf_file(filepath)
    elif extension == ".docx":
        return _read_docx_file(filepath)
    else:
        raise ValueError(f"Unsupported extension: {extension}")


def _read_text_file(filepath: str) -> str:
    """
    Read a plain text file and return its content.

    Args:
        filepath: Path to the text file.

    Returns:
        File content as a string.
    """
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _read_pdf_file(filepath: str) -> str:
    """
    Extract text content from a PDF file using PyPDF2.

    Iterates over all pages and concatenates the extracted text.

    Args:
        filepath: Path to the PDF file.

    Returns:
        Concatenated text from all pages.
    """
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        logger.warning("PyPDF2 not installed. Attempting fallback text extraction.")
        # Fallback: try to read raw bytes and extract printable text
        return _fallback_pdf_read(filepath)

    reader = PdfReader(filepath)
    text_parts: List[str] = []

    for page_num, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
        else:
            logger.debug("No text extracted from page %d of %s", page_num, filepath)

    return "\n".join(text_parts)


def _fallback_pdf_read(filepath: str) -> str:
    """
    Fallback PDF reader that extracts ASCII text from raw PDF bytes.

    This is a best-effort extraction when PyPDF2 is not available.

    Args:
        filepath: Path to the PDF file.

    Returns:
        Extracted printable text (may be incomplete).
    """
    with open(filepath, "rb") as f:
        raw = f.read()
    # Extract printable ASCII sequences of length >= 4
    text_chunks = re.findall(rb"[\x20-\x7E]{4,}", raw)
    return "\n".join(chunk.decode("ascii", errors="replace") for chunk in text_chunks)


def _read_docx_file(filepath: str) -> str:
    """
    Extract text content from a DOCX file using python-docx.

    Reads all paragraphs from the document and joins them with newlines.

    Args:
        filepath: Path to the DOCX file.

    Returns:
        Concatenated paragraph text from the document.
    """
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is required to read DOCX files. "
            "Install it with: pip install python-docx"
        )

    doc = Document(filepath)
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    return "\n".join(paragraphs)


def _get_file_metadata(filepath: str) -> Dict[str, Any]:
    """
    Collect metadata for a file.

    Args:
        filepath: Path to the file.

    Returns:
        Dictionary with file metadata: name, path, size_bytes,
        size_human, modified (ISO format), and extension.
    """
    stat = os.stat(filepath)
    return {
        "name": os.path.basename(filepath),
        "path": filepath,
        "size_bytes": stat.st_size,
        "size_human": _human_readable_size(stat.st_size),
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "extension": os.path.splitext(filepath)[1].lower(),
    }


def _human_readable_size(size_bytes: int) -> str:
    """
    Convert a byte count to a human-readable string (e.g., '1.5 KB').

    Args:
        size_bytes: File size in bytes.

    Returns:
        Human-readable size string.
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.1f} GB"
