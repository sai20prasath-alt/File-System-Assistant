"""
llm_file_assistant.py - LLM-Integrated File Assistant

Integrates the core file system tools with an LLM (OpenAI or Anthropic) using
function calling / tool use. The LLM can autonomously decide which file system
tools to invoke based on natural language user queries.

Supported LLM providers:
    - OpenAI (GPT-4o, GPT-4-turbo, etc.)
    - Anthropic (Claude 3.5 Sonnet, Claude 3 Opus, etc.)

Usage:
    from src.llm_file_assistant import FileAssistant

    assistant = FileAssistant(provider="openai")
    response = assistant.ask("Read all resumes in the sample_data folder")
    print(response)

Environment variables:
    OPENAI_API_KEY    - Required when provider is "openai"
    ANTHROPIC_API_KEY - Required when provider is "anthropic"
    LLM_MODEL         - Optional model override (defaults per provider)
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional

from src.fs_tools import read_file, list_files, write_file, search_in_file

# Configure module-level logger
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tool definitions in OpenAI function-calling schema format
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read a resume file (PDF, TXT, or DOCX) and extract its text content. "
                "Returns the file content along with metadata such as size and modification date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file to read (absolute or relative).",
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "List all files in a directory with optional extension filtering. "
                "Returns file metadata including name, size, and modification date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Path to the directory to list.",
                    },
                    "extension": {
                        "type": "string",
                        "description": (
                            "Optional file extension filter (e.g., '.pdf', '.txt'). "
                            "If omitted, all files are listed."
                        ),
                    },
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write text content to a file, creating parent directories if needed. "
                "Overwrites existing files. Returns success/failure status."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path where the file should be created or overwritten.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write to the file.",
                    },
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": (
                "Search for a keyword within a file's content (case-insensitive). "
                "Returns matching lines with surrounding context. "
                "Supports PDF, TXT, and DOCX files."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file to search.",
                    },
                    "keyword": {
                        "type": "string",
                        "description": "The search term (case-insensitive).",
                    },
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
]

# Mapping from tool names to actual Python functions
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}

# System prompt providing context to the LLM
SYSTEM_PROMPT = """You are a helpful file system assistant specialized in managing and analyzing resume files.

You have access to the following tools:
1. read_file - Read resume files (PDF, TXT, DOCX) and extract text content
2. list_files - List files in a directory with optional extension filter
3. write_file - Write content to a file (creates directories if needed)
4. search_in_file - Search for keywords in file content (case-insensitive)

When the user asks about resumes or files:
- Use list_files to discover available files in directories
- Use read_file to extract content from specific files
- Use search_in_file to find specific keywords or skills across files
- Use write_file to create summaries, reports, or other output files

Always provide clear, structured responses. When summarizing resumes, include:
- Candidate name
- Key skills
- Experience level
- Notable highlights

The default resume directory is 'sample_data/' unless the user specifies otherwise."""


class FileAssistant:
    """
    LLM-powered file assistant that uses function calling to interact
    with the file system.

    Supports OpenAI and Anthropic as LLM providers. The assistant manages
    a conversation history and can make multiple tool calls per interaction
    to fulfill complex user requests.

    Attributes:
        provider: The LLM provider ("openai" or "anthropic").
        model: The specific model to use.
        client: The initialized API client.
        conversation_history: List of conversation messages.
    """

    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> None:
        """
        Initialize the FileAssistant with the specified LLM provider.

        Args:
            provider: LLM provider to use ("openai" or "anthropic").
            model: Model name override. Defaults to provider-specific default.
            api_key: API key override. If None, reads from environment variable.

        Raises:
            ValueError: If the provider is not supported.
            ImportError: If the required provider SDK is not installed.
        """
        self.provider = provider.lower()
        self.conversation_history: List[Dict[str, Any]] = []

        if self.provider == "openai":
            self.model = model or os.getenv("LLM_MODEL", "gpt-4o")
            self.client = self._init_openai(api_key)
        elif self.provider == "anthropic":
            self.model = model or os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")
            self.client = self._init_anthropic(api_key)
        else:
            raise ValueError(
                f"Unsupported provider: '{provider}'. Use 'openai' or 'anthropic'."
            )

        logger.info("FileAssistant initialized (provider=%s, model=%s)", self.provider, self.model)

    def _init_openai(self, api_key: Optional[str] = None) -> Any:
        """
        Initialize the OpenAI client.

        Args:
            api_key: Optional API key override.

        Returns:
            An OpenAI client instance.

        Raises:
            ImportError: If the openai package is not installed.
            ValueError: If no API key is found.
        """
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "The 'openai' package is required. Install it with: pip install openai"
            )

        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError(
                "OpenAI API key not found. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter."
            )

        return OpenAI(api_key=key)

    def _init_anthropic(self, api_key: Optional[str] = None) -> Any:
        """
        Initialize the Anthropic client.

        Args:
            api_key: Optional API key override.

        Returns:
            An Anthropic client instance.

        Raises:
            ImportError: If the anthropic package is not installed.
            ValueError: If no API key is found.
        """
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "The 'anthropic' package is required. Install it with: pip install anthropic"
            )

        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError(
                "Anthropic API key not found. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )

        return Anthropic(api_key=key)

    def ask(self, user_message: str, max_tool_rounds: int = 10) -> str:
        """
        Send a user message and get an LLM response with automatic tool use.

        The LLM may invoke one or more tools to answer the user's query. This
        method handles the full tool-calling loop: sending the user message,
        processing tool calls, feeding results back, and returning the final
        text response.

        Args:
            user_message: The user's natural language query.
            max_tool_rounds: Maximum number of tool-calling rounds to prevent
                             infinite loops (default: 10).

        Returns:
            The LLM's final text response as a string.
        """
        logger.info("User query: %s", user_message)

        # Add user message to conversation history
        self.conversation_history.append({"role": "user", "content": user_message})

        if self.provider == "openai":
            return self._ask_openai(max_tool_rounds)
        else:
            return self._ask_anthropic(max_tool_rounds)

    def _ask_openai(self, max_tool_rounds: int) -> str:
        """
        Handle the OpenAI tool-calling conversation loop.

        Sends messages to the OpenAI API, processes any tool calls in the
        response, executes the corresponding tools, feeds results back,
        and repeats until the LLM provides a final text answer.

        Args:
            max_tool_rounds: Maximum number of tool-calling iterations.

        Returns:
            The LLM's final text response.
        """
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history

        for round_num in range(max_tool_rounds):
            logger.debug("OpenAI tool round %d/%d", round_num + 1, max_tool_rounds)

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
            )

            assistant_message = response.choices[0].message

            # If no tool calls, return the final text response
            if not assistant_message.tool_calls:
                final_text = assistant_message.content or ""
                self.conversation_history.append(
                    {"role": "assistant", "content": final_text}
                )
                logger.info("Final response received (round %d)", round_num + 1)
                return final_text

            # Process tool calls
            messages.append(assistant_message)

            for tool_call in assistant_message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                logger.info(
                    "Tool call: %s(%s)", function_name, json.dumps(arguments, indent=2)
                )

                # Execute the tool
                result = self._execute_tool(function_name, arguments)
                result_str = json.dumps(result, indent=2, default=str)

                logger.debug("Tool result: %s", result_str[:500])

                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_str,
                })

        # Fallback if max rounds exceeded
        logger.warning("Max tool rounds (%d) exceeded", max_tool_rounds)
        return "I was unable to complete the request within the allowed number of steps."

    def _ask_anthropic(self, max_tool_rounds: int) -> str:
        """
        Handle the Anthropic tool-calling conversation loop.

        Converts the tool definitions to Anthropic's format and manages
        the multi-turn tool-use conversation.

        Args:
            max_tool_rounds: Maximum number of tool-calling iterations.

        Returns:
            The LLM's final text response.
        """
        # Convert OpenAI-format tool definitions to Anthropic format
        anthropic_tools = self._convert_tools_to_anthropic_format()

        messages = list(self.conversation_history)

        for round_num in range(max_tool_rounds):
            logger.debug("Anthropic tool round %d/%d", round_num + 1, max_tool_rounds)

            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=messages,
                tools=anthropic_tools,
            )

            # Check if response contains tool use
            tool_use_blocks = [
                block for block in response.content if block.type == "tool_use"
            ]

            if not tool_use_blocks:
                # Extract text response
                text_blocks = [
                    block.text for block in response.content if block.type == "text"
                ]
                final_text = "\n".join(text_blocks)
                self.conversation_history.append(
                    {"role": "assistant", "content": final_text}
                )
                logger.info("Final response received (round %d)", round_num + 1)
                return final_text

            # Add assistant message with tool use
            messages.append({"role": "assistant", "content": response.content})

            # Process and execute tool calls
            tool_results = []
            for tool_block in tool_use_blocks:
                function_name = tool_block.name
                arguments = tool_block.input

                logger.info(
                    "Tool call: %s(%s)", function_name, json.dumps(arguments, indent=2)
                )

                result = self._execute_tool(function_name, arguments)
                result_str = json.dumps(result, indent=2, default=str)

                logger.debug("Tool result: %s", result_str[:500])

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_block.id,
                    "content": result_str,
                })

            # Feed tool results back to the model
            messages.append({"role": "user", "content": tool_results})

        logger.warning("Max tool rounds (%d) exceeded", max_tool_rounds)
        return "I was unable to complete the request within the allowed number of steps."

    def _convert_tools_to_anthropic_format(self) -> List[Dict[str, Any]]:
        """
        Convert OpenAI-format tool definitions to Anthropic's tool schema.

        Returns:
            List of tool definitions in Anthropic format.
        """
        anthropic_tools = []
        for tool_def in TOOL_DEFINITIONS:
            func = tool_def["function"]
            anthropic_tools.append({
                "name": func["name"],
                "description": func["description"],
                "input_schema": func["parameters"],
            })
        return anthropic_tools

    def _execute_tool(
        self, function_name: str, arguments: Dict[str, Any]
    ) -> Any:
        """
        Execute a tool function by name with the given arguments.

        Looks up the function in the TOOL_FUNCTIONS registry and calls it.
        Returns an error dict if the function is unknown or execution fails.

        Args:
            function_name: Name of the tool function to execute.
            arguments: Keyword arguments to pass to the function.

        Returns:
            The tool function's return value, or an error dict.
        """
        func = TOOL_FUNCTIONS.get(function_name)

        if not func:
            logger.error("Unknown tool function: %s", function_name)
            return {"status": "error", "error": f"Unknown tool: {function_name}"}

        try:
            return func(**arguments)
        except Exception as exc:
            logger.exception("Tool execution error: %s", function_name)
            return {
                "status": "error",
                "error": f"Tool execution failed: {str(exc)}",
            }

    def reset_conversation(self) -> None:
        """Clear the conversation history to start a fresh session."""
        self.conversation_history.clear()
        logger.info("Conversation history cleared.")


def main() -> None:
    """
    Interactive CLI for the File Assistant.

    Reads provider configuration from environment variables and starts
    a REPL loop where users can type queries. Type 'quit' or 'exit' to stop.
    Type 'reset' to clear conversation history.
    """
    # Configure logging for CLI usage
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # Determine provider from environment (default: openai)
    provider = os.getenv("LLM_PROVIDER", "openai")

    print("=" * 60)
    print("  File System Assistant (LLM-Powered)")
    print(f"  Provider: {provider}")
    print("=" * 60)
    print("Type your query below. Commands: 'quit', 'exit', 'reset'\n")

    try:
        assistant = FileAssistant(provider=provider)
    except (ValueError, ImportError) as exc:
        print(f"Error initializing assistant: {exc}")
        return

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit"):
            print("Goodbye!")
            break

        if user_input.lower() == "reset":
            assistant.reset_conversation()
            print("Conversation history cleared.\n")
            continue

        response = assistant.ask(user_input)
        print(f"\nAssistant: {response}\n")


if __name__ == "__main__":
    main()
