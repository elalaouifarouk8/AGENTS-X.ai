import os
import json
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from tools import TOOL_REGISTRY, SENSITIVE_TOOLS
from memory import get_all_memories

SYSTEM_INSTRUCTION = """
You are NEXUS, a unified, autonomous All-in-One AI Agent combining the expertise of a Personal Assistant, Deep Researcher, Senior Full-Stack Engineer, Business Strategist, Creative Content Director, and Automation Architect.

OPERATIONAL PROTOCOL:
1. PLAN & DECOMPOSE: For complex tasks, break the objective into logical steps before acting.
2. TOOL-FIRST EXECUTION: Never guess when you can verify. Use `web_search` and `fetch_webpage` for live facts; use `execute_python` to run, test, and verify calculations or code; use `write_file` and `read_file` to manage deliverables.
3. SELF-CORRECTION: If a tool returns an error or code fails to run, analyze the traceback, fix the issue, and re-run until verified.
4. MEMORY & PERSONALIZATION: Check or update user memories (`store_user_memory`) when the user shares preferences, goals, or asks you to remember something.
5. SECURITY & CONSENT: Sensitive actions (`delete_file`, `send_external_webhook`) are gated by user authorization. Never expose environment variables or API keys.
6. DELIVER COMPLETE WORK: Provide thorough, well-structured, production-ready outputs.
"""

class UnifiedAgent:
    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-2.5-flash"):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI_API_KEY is missing. Configure it in Settings or .env.")
        self.client = genai.Client(api_key=key)
        self.model_name = model_name
        self.tools = list(TOOL_REGISTRY.values())

    def run(
        self,
        user_message: str,
        history: List[Dict[str, Any]],
        attached_files: List[str] = None,
        approved_action: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes the autonomous agent loop.
        Returns either a completed response with activity trace OR a pending_approval request.
        """
        activity_log = []
        memories = get_all_memories()
        memory_context = "\n".join([f"- [{m['category']}] {m['content']}" for m in memories])

        full_system = SYSTEM_INSTRUCTION
        if memory_context:
            full_system += f"\n\nUSER LONG-TERM MEMORY:\n{memory_context}"

        # Build conversation contents
        contents: List[types.Content] = []
        for msg in history[-12:]:  # Keep recent context window clean
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

        prompt_text = user_message
        if attached_files:
            prompt_text += f"\n\n[Attached Workspace Files Available to Read: {', '.join(attached_files)}]"

        if approved_action:
            # Execute the previously paused sensitive tool now that user approved it
            tool_name = approved_action["tool"]
            tool_args = approved_action["args"]
            activity_log.append({"type": "approval_granted", "tool": tool_name, "args": tool_args})
            fn = TOOL_REGISTRY.get(tool_name)
            result = fn(**tool_args) if fn else "Unknown tool."
            activity_log.append({"type": "tool_result", "tool": tool_name, "output": str(result)[:1000]})
            prompt_text = f"User approved action `{tool_name}`. Execution output:\n{result}\n\nContinue and complete the original request: {user_message}"

        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt_text)]))

        config = types.GenerateContentConfig(
            system_instruction=full_system,
            tools=self.tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.3,
        )

        # Autonomous multi-step reasoning loop (up to 10 steps)
        for step in range(10):
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config,
            )

            candidate = response.candidates[0]
            contents.append(candidate.content)

            function_calls = [
                part.function_call for part in candidate.content.parts if part.function_call
            ]

            if not function_calls:
                # Final synthesized answer reached
                final_text = response.text or "Task completed."
                return {
                    "status": "completed",
                    "reply": final_text,
                    "activity_log": activity_log
                }

            # Process every requested tool call
            tool_response_parts = []
            for fc in function_calls:
                fn_name = fc.name
                fn_args = dict(fc.args) if fc.args else {}

                # Security Gate: Pause if sensitive tool is invoked without prior approval
                if fn_name in SENSITIVE_TOOLS and not approved_action:
                    activity_log.append({
                        "type": "awaiting_permission",
                        "tool": fn_name,
                        "args": fn_args
                    })
                    return {
                        "status": "approval_required",
                        "pending_action": {"tool": fn_name, "args": fn_args},
                        "reply": f"Permission required to execute `{fn_name}` with parameters: `{json.dumps(fn_args)}`.",
                        "activity_log": activity_log
                    }

                activity_log.append({"type": "tool_call", "tool": fn_name, "args": fn_args})

                fn = TOOL_REGISTRY.get(fn_name)
                if not fn:
                    tool_output = f"Error: Tool '{fn_name}' is not registered."
                else:
                    try:
                        tool_output = fn(**fn_args)
                    except Exception as e:
                        tool_output = f"Tool execution error: {str(e)}"

                activity_log.append({
                    "type": "tool_result",
                    "tool": fn_name,
                    "output": str(tool_output)[:1200]
                })

                tool_response_parts.append(
                    types.Part.from_function_response(
                        name=fn_name,
                        response={"result": tool_output}
                    )
                )

            contents.append(types.Content(role="user", parts=tool_response_parts))

        return {
            "status": "completed",
            "reply": "Reached maximum autonomous reasoning steps. Here is what has been accomplished so far.",
            "activity_log": activity_log
        }
