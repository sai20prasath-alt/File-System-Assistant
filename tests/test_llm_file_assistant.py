"""
test_llm_file_assistant.py - Unit tests for the LLM File Assistant module.

Tests cover tool execution, tool definition format, conversation management,
and error handling. LLM API calls are not tested directly (would require
mocking or integration tests).

Run with:
    pytest tests/test_llm_file_assistant.py -v
"""

import os
import json
import tempfile
import shutil
import pytest
from unittest.mock import patch, MagicMock

from src.llm_file_assistant import (
    FileAssistant,
    TOOL_DEFINITIONS,
    TOOL_FUNCTIONS,
    SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files; cleaned up after test."""
    dirpath = tempfile.mkdtemp(prefix="fsa_llm_test_")
    yield dirpath
    shutil.rmtree(dirpath, ignore_errors=True)


@pytest.fixture
def sample_file(temp_dir):
    """Create a sample resume file for testing."""
    filepath = os.path.join(temp_dir, "test_resume.txt")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("Name: Test User\nSkills: Python, Java, SQL\n")
    return filepath


# ---------------------------------------------------------------------------
# Tests for Tool Definitions
# ---------------------------------------------------------------------------

class TestToolDefinitions:
    """Tests for the tool definition schemas."""

    def test_all_tools_defined(self):
        """Test that all four tools are defined."""
        tool_names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
        assert "read_file" in tool_names
        assert "list_files" in tool_names
        assert "write_file" in tool_names
        assert "search_in_file" in tool_names

    def test_tool_definitions_valid_schema(self):
        """Test that tool definitions follow the expected schema."""
        for tool_def in TOOL_DEFINITIONS:
            assert tool_def["type"] == "function"
            func = tool_def["function"]
            assert "name" in func
            assert "description" in func
            assert "parameters" in func
            assert func["parameters"]["type"] == "object"
            assert "properties" in func["parameters"]
            assert "required" in func["parameters"]

    def test_tool_functions_registered(self):
        """Test that all tool functions are properly registered."""
        assert len(TOOL_FUNCTIONS) == 4
        for name in ["read_file", "list_files", "write_file", "search_in_file"]:
            assert name in TOOL_FUNCTIONS
            assert callable(TOOL_FUNCTIONS[name])

    def test_system_prompt_exists(self):
        """Test that the system prompt is defined and non-empty."""
        assert SYSTEM_PROMPT
        assert len(SYSTEM_PROMPT) > 100


# ---------------------------------------------------------------------------
# Tests for Tool Execution
# ---------------------------------------------------------------------------

class TestToolExecution:
    """Tests for direct tool execution through the assistant."""

    def test_execute_read_file(self, sample_file):
        """Test executing read_file tool directly."""
        result = TOOL_FUNCTIONS["read_file"](filepath=sample_file)

        assert result["status"] == "success"
        assert "Test User" in result["content"]

    def test_execute_list_files(self, temp_dir, sample_file):
        """Test executing list_files tool directly."""
        result = TOOL_FUNCTIONS["list_files"](directory=temp_dir)

        assert len(result) == 1
        assert result[0]["name"] == "test_resume.txt"

    def test_execute_write_file(self, temp_dir):
        """Test executing write_file tool directly."""
        filepath = os.path.join(temp_dir, "output.txt")
        result = TOOL_FUNCTIONS["write_file"](
            filepath=filepath, content="Test output"
        )

        assert result["status"] == "success"
        assert os.path.exists(filepath)

    def test_execute_search_in_file(self, sample_file):
        """Test executing search_in_file tool directly."""
        result = TOOL_FUNCTIONS["search_in_file"](
            filepath=sample_file, keyword="Python"
        )

        assert result["status"] == "success"
        assert result["match_count"] >= 1


# ---------------------------------------------------------------------------
# Tests for FileAssistant Initialization
# ---------------------------------------------------------------------------

class TestFileAssistantInit:
    """Tests for FileAssistant initialization."""

    def test_unsupported_provider_raises_error(self):
        """Test that an unsupported provider raises ValueError."""
        with pytest.raises(ValueError, match="Unsupported provider"):
            FileAssistant(provider="unsupported_provider")

    def test_openai_missing_key_raises_error(self):
        """Test that missing OpenAI API key raises ValueError."""
        with patch.dict(os.environ, {}, clear=True):
            # Remove any existing key from environment
            env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
            with patch.dict(os.environ, env, clear=True):
                with pytest.raises((ValueError, ImportError)):
                    FileAssistant(provider="openai")

    def test_anthropic_missing_key_raises_error(self):
        """Test that missing Anthropic API key raises ValueError."""
        with patch.dict(os.environ, {}, clear=True):
            env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
            with patch.dict(os.environ, env, clear=True):
                with pytest.raises((ValueError, ImportError)):
                    FileAssistant(provider="anthropic")


# ---------------------------------------------------------------------------
# Tests for FileAssistant._execute_tool
# ---------------------------------------------------------------------------

class TestExecuteTool:
    """Tests for the _execute_tool method."""

    @patch("src.llm_file_assistant.FileAssistant._init_openai")
    def test_execute_known_tool(self, mock_init, sample_file):
        """Test executing a known tool function."""
        mock_init.return_value = MagicMock()
        assistant = FileAssistant.__new__(FileAssistant)
        assistant.provider = "openai"
        assistant.model = "gpt-4o"
        assistant.client = MagicMock()
        assistant.conversation_history = []

        result = assistant._execute_tool("read_file", {"filepath": sample_file})

        assert result["status"] == "success"

    @patch("src.llm_file_assistant.FileAssistant._init_openai")
    def test_execute_unknown_tool(self, mock_init):
        """Test executing an unknown tool returns error."""
        mock_init.return_value = MagicMock()
        assistant = FileAssistant.__new__(FileAssistant)
        assistant.provider = "openai"
        assistant.model = "gpt-4o"
        assistant.client = MagicMock()
        assistant.conversation_history = []

        result = assistant._execute_tool("nonexistent_tool", {})

        assert result["status"] == "error"
        assert "Unknown tool" in result["error"]


# ---------------------------------------------------------------------------
# Tests for Conversation Management
# ---------------------------------------------------------------------------

class TestConversationManagement:
    """Tests for conversation history management."""

    def test_reset_conversation(self):
        """Test that reset_conversation clears history."""
        assistant = FileAssistant.__new__(FileAssistant)
        assistant.provider = "openai"
        assistant.conversation_history = [
            {"role": "user", "content": "test"},
            {"role": "assistant", "content": "response"},
        ]

        assistant.reset_conversation()

        assert len(assistant.conversation_history) == 0


# ---------------------------------------------------------------------------
# Tests for Anthropic Tool Conversion
# ---------------------------------------------------------------------------

class TestAnthropicConversion:
    """Tests for converting tool definitions to Anthropic format."""

    def test_convert_tools_to_anthropic_format(self):
        """Test tool definition conversion produces valid Anthropic schema."""
        assistant = FileAssistant.__new__(FileAssistant)
        assistant.provider = "anthropic"

        tools = assistant._convert_tools_to_anthropic_format()

        assert len(tools) == 4
        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "input_schema" in tool
            assert tool["input_schema"]["type"] == "object"
