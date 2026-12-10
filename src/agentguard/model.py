"""Shared contract for adapters that propose structured actions to the host."""

from typing import Protocol


class ModelError(RuntimeError):
    """Actionable transport, configuration or protocol failure."""


class ChatClient(Protocol):
    backend: str

    def chat(self, messages: list[dict], tools: list[dict]) -> dict: ...


def parse_response(response: dict) -> tuple[dict, list[dict]]:
    if not isinstance(response, dict) or response.get("done") is not True:
        raise ModelError("Incomplete model response; no actions from this response were executed")
    if response.get("done_reason") == "length":
        raise ModelError("Model exhausted its generation budget; no actions from this response were executed")
    if response.get("done_reason") not in (None, "stop"):
        raise ModelError("Unexpected model stop reason; no actions from this response were executed")
    message = response.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant":
        raise ModelError("Expected an assistant message")
    if not isinstance(message.get("content", ""), str):
        raise ModelError("Assistant content must be a string")
    calls = message.get("tool_calls", [])
    if not isinstance(calls, list):
        raise ModelError("Tool calls must be a list")
    # Validate the entire batch before executing any member. Argument names and
    # types are then checked by the trusted tool dispatcher.
    for call in calls:
        function = call.get("function") if isinstance(call, dict) else None
        if (not isinstance(function, dict) or not isinstance(function.get("name"), str)
                or not isinstance(function.get("arguments"), dict)
                or ("id" in call and not isinstance(call["id"], str))):
            raise ModelError("Malformed tool call; no actions from this response were executed")
    clean = {"role": "assistant", "content": message.get("content", "")}
    if "thinking" in message:
        if not isinstance(message["thinking"], str):
            raise ModelError("Malformed thinking field")
        clean["thinking"] = message["thinking"]
    if calls:
        clean["tool_calls"] = calls
    elif not clean["content"].strip():
        raise ModelError("Empty final model response")
    return clean, calls


def tool_reply(call: dict, content: str) -> dict:
    """Associate a trusted dispatch result with its native call."""
    reply = {"role": "tool", "tool_name": call["function"]["name"], "content": content}
    if call.get("id"):
        reply["tool_call_id"] = call["id"]
    return reply
