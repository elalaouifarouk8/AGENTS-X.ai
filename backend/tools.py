import os
import subprocess
import sys
import json
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from memory import save_memory, get_all_memories, manage_task

WORKSPACE = os.path.abspath(os.getenv("WORKSPACE_DIR", "./agent_workspace"))
os.makedirs(WORKSPACE, exist_ok=True)

# Actions that require explicit user authorization before execution
SENSITIVE_TOOLS = {"delete_file", "send_external_webhook"}

def _safe_path(filename: str) -> str:
    """Prevents directory traversal outside the sandboxed workspace."""
    target = os.path.abspath(os.path.join(WORKSPACE, filename))
    if not target.startswith(WORKSPACE):
        raise PermissionError("Access denied: Path escapes agent workspace.")
    return target

def web_search(query: str, max_results: int = 5) -> str:
    """Searches the live web using DuckDuckGo and returns titles, URLs, and snippets."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "No search results found."
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Search error: {str(e)}"

def fetch_webpage(url: str) -> str:
    """Fetches and extracts clean text from a webpage URL for deep research."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = " ".join(soup.stripped_strings)
        return text[:8000]  # Cap context size
    except Exception as e:
        return f"Failed to fetch URL: {str(e)}"

def execute_python(code: str) -> str:
    """Executes Python code in the workspace to perform calculations, data analysis, or testing."""
    script_path = _safe_path("_temp_exec.py")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            cwd=WORKSPACE,
            capture_output=True,
            text=True,
            timeout=20
        )
        output = ""
        if result.stdout:
            output += f"STDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"STDERR:\n{result.stderr}\n"
        return output.strip() or "Code executed successfully with no stdout."
    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out after 20 seconds."
    except Exception as e:
        return f"Execution error: {str(e)}"

def write_file(filename: str, content: str) -> str:
    """Creates or overwrites a file inside the agent workspace."""
    path = _safe_path(filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Successfully wrote {len(content)} characters to '{filename}'."

def read_file(filename: str) -> str:
    """Reads the content of a file inside the agent workspace."""
    path = _safe_path(filename)
    if not os.path.exists(path):
        return f"Error: File '{filename}' does not exist."
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()[:12000]

def list_files() -> str:
    """Lists all files currently stored in the agent workspace."""
    files = []
    for root, _, filenames in os.walk(WORKSPACE):
        for fn in filenames:
            if fn == "_temp_exec.py":
                continue
            rel = os.path.relpath(os.path.join(root, fn), WORKSPACE)
            files.append(rel)
    return json.dumps(files) if files else "Workspace is empty."

def delete_file(filename: str) -> str:
    """[SENSITIVE] Deletes a file from the workspace. Requires user approval."""
    path = _safe_path(filename)
    if not os.path.exists(path):
        return f"File '{filename}' not found."
    os.remove(path)
    return f"Deleted '{filename}'."

def send_external_webhook(url: str, payload_json: str) -> str:
    """[SENSITIVE] Sends an HTTP POST request to an external API/webhook. Requires user approval."""
    try:
        data = json.loads(payload_json)
        resp = requests.post(url, json=data, timeout=10)
        return f"Webhook sent. Status: {resp.status_code}, Response: {resp.text[:500]}"
    except Exception as e:
        return f"Webhook failed: {str(e)}"

def store_user_memory(category: str, fact: str) -> str:
    """Saves user preferences, project facts, or rules to persistent long-term memory."""
    return save_memory(category, fact)

def retrieve_user_memories() -> str:
    """Retrieves all saved long-term memories about the user."""
    memories = get_all_memories()
    return json.dumps(memories, indent=2) if memories else "No saved memories yet."

def task_manager(action: str, title: str = "", task_id: int = 0, status: str = "completed", due_date: str = "") -> str:
    """Manages personal assistant tasks. action must be 'add', 'list', or 'update'."""
    return manage_task(action, title, task_id, status, due_date)

TOOL_REGISTRY = {
    "web_search": web_search,
    "fetch_webpage": fetch_webpage,
    "execute_python": execute_python,
    "write_file": write_file,
    "read_file": read_file,
    "list_files": list_files,
    "delete_file": delete_file,
    "send_external_webhook": send_external_webhook,
    "store_user_memory": store_user_memory,
    "retrieve_user_memories": retrieve_user_memories,
    "task_manager": task_manager,
}
