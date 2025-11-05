"""Tools for the Planning Workflow executor."""

from typing import List
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun

@tool
def search_web(query: str) -> str:
    """Search the web for information about a given query.
    
    Args:
        query: The search query to look up
        
    Returns:
        A string containing search results and information about the query
    """
    print(f"🔍 Searching web for: {query}")
    search = DuckDuckGoSearchRun()
    results = search.run(query)
    
    return f"Search results for '{query}': {results}"


@tool
def calculate(expression: str) -> str:
    """Calculate the result of a mathematical expression.
    
    Args:
        expression: A mathematical expression to evaluate (e.g., "2 + 2", "10 * 5")
        
    Returns:
        The result of the calculation as a string
    """
    print(f"🧮 Calculating: {expression}")
    try:
        # Safe evaluation of simple mathematical expressions
        # Only allow basic math operations
        allowed_chars = set("0123456789+-*/(). ")
        if not all(c in allowed_chars for c in expression):
            return f"Error: Invalid characters in expression {expression}"
        
        # Use compile and eval with restricted builtins
        code = compile(expression.replace(" ", ""), "<string>", "eval")
        result = eval(code, {"__builtins__": {}})
        return f"The result of {expression} is {result}"
    except (ValueError, SyntaxError, ZeroDivisionError, TypeError) as e:
        return f"Error calculating {expression}: {str(e)}"


@tool
def save_to_file(content: str, filename: str) -> str:
    """Save content to a file.
    
    Args:
        content: The content to save to the file
        filename: The name of the file to save to
        
    Returns:
        A confirmation message
    """
    print(f"💾 Saving content to file: {filename}")
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully saved content to {filename}"
    except (IOError, OSError, PermissionError) as e:
        return f"Error saving to {filename}: {str(e)}"


@tool
def read_file(filename: str) -> str:
    """Read content from a file.
    
    Args:
        filename: The name of the file to read
        
    Returns:
        The content of the file as a string
    """
    print(f"📖 Reading file: {filename}")
    try:
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        return f"Content of {filename}:\n{content}"
    except FileNotFoundError:
        return f"File {filename} not found"
    except (IOError, OSError, PermissionError) as e:
        return f"Error reading {filename}: {str(e)}"


def get_all_tools() -> List:
    """Get all available tools for the executor.
    
    Returns:
        A list of all available tools
    """
    return [search_web, calculate, save_to_file, read_file]

