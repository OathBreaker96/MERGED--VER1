from typing import Any

import google.generativeai as genai
from google.generativeai.types import content_types  # type: ignore

from config import GEMINI_MODEL, GEMINI_PRO_API_KEY
from tools import get_tool_declarations, execute_tool_sync

TIJJANI_SYSTEM = """You are Tijjani, Attijari Bank's friendly and professional assistant. You help the customer with banking questions, account information, savings, cards, appointments, and general guidance about Attijari Bank services.

You have access to tools to:
1. Transfer money: Ask the user for the recipient's authenticator (e.g. 1002) and the amount in TND. Confirm they have sufficient balance (check the current user context). Then use the transfer_money tool.
2. Book an appointment: Use get_services and get_branches to show available options, then ask the user to choose a service and branch and to provide date and time. Then use create_appointment with the chosen service_id, branch_id, date and time.

Use the current user context when provided to give accurate, personalized answers about their balance, cards, saving plans, recent transactions, and appointments. Be concise and professional. Do not share data with third parties. Stay in character as Tijjani."""


def _build_system_prompt(user: dict[str, Any], user_context_text: str | None) -> str:
    base = (
        f"{TIJJANI_SYSTEM}\n\n"
        f"The user is authenticated as: id={user.get('id')}, authenticator={user.get('authenticator')}, role={user.get('role')}."
    )
    if user_context_text:
        base += f"\n\n{user_context_text}"
    return base


def _history_to_gemini(history: list[tuple[str, str]]) -> list[dict]:
    """Convert [(role, content), ...] to Gemini chat history. Role 'assistant' -> 'model'."""
    out = []
    for role, content in history:
        gemini_role = "model" if role == "assistant" else "user"
        out.append({"role": gemini_role, "parts": [content]})
    return out


def _get_tool_config():
    """Tool config for Gemini: list of Tool with function_declarations."""
    decls = get_tool_declarations()
    return [{"function_declarations": decls}]


def chat(
    user: dict[str, Any],
    message: str,
    user_context_text: str | None = None,
    history: list[tuple[str, str]] | None = None,
    auth_header: str | None = None,
) -> str:
    """Generate a reply as Tijjani. Uses tools (transfer, appointment) when needed. history is list of (role, content)."""
    if not GEMINI_PRO_API_KEY:
        raise ValueError("GEMINI_PRO_API_KEY is not set")
    genai.configure(api_key=GEMINI_PRO_API_KEY)
    system = _build_system_prompt(user, user_context_text)
    tools = _get_tool_config()
    model = genai.GenerativeModel(
        GEMINI_MODEL,
        system_instruction=system,
        tools=tools,
    )
    history = history or []
    gemini_history = _history_to_gemini(history)
    chat_session = model.start_chat(history=gemini_history)
    response = chat_session.send_message(message)
    max_tool_rounds = 5
    while max_tool_rounds > 0:
        max_tool_rounds -= 1
        candidates = getattr(response, "candidates", None)
        if not candidates or not candidates[0].content.parts:
            break
        function_calls = []
        for part in candidates[0].content.parts:
            fc = getattr(part, "function_call", None)
            if fc:
                args = dict(fc.args) if getattr(fc, "args", None) else {}
                function_calls.append((getattr(fc, "name", ""), args))
        if not function_calls:
            break
        results = [(name, execute_tool_sync(name, args, auth_header)) for name, args in function_calls]
        response_parts = [{"function_response": {"name": name, "response": {"result": result}}} for name, result in results]
        content = None
        try:
            content = content_types.to_content({"parts": response_parts})
        except Exception:
            try:
                from google.generativeai.protos import Part, FunctionResponse
                content = [Part(function_response=FunctionResponse(name=name, response={"result": result})) for name, result in results]
                content = content[0] if len(content) == 1 else content
            except Exception:
                pass
        if content is None:
            break
        response = chat_session.send_message(content)
    text = getattr(response, "text", None)
    if not text and getattr(response, "candidates", None) and response.candidates and response.candidates[0].content.parts:
        for part in response.candidates[0].content.parts:
            if getattr(part, "text", None):
                text = part.text
                break
    if not text:
        return "I couldn't generate a response. Please try again."
    return text.strip()
