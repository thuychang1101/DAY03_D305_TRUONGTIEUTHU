"""Ứng dụng Lab 3: Chatbot baseline và ReAct Agent tư vấn khóa học."""

import inspect
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> bool:
        return False

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

from prompts import CHATBOT_BASELINE_PROMPT, MAX_ITERATIONS, REACT_SYSTEM_PROMPT, TIMEOUT_SECONDS
from providers import BaseLLMProvider, get_llm_provider
from tools import AVAILABLE_TOOLS


BASE_DIR = Path(__file__).resolve().parent.parent
ACTION_PATTERN = re.compile(r"Action:\s*(\{.*\})", re.DOTALL)
FINAL_PATTERN = re.compile(r"Final Answer:\s*(.+)", re.DOTALL)


def load_test_cases() -> list[dict[str, Any]]:
    """Đọc bộ test cases của đề tài tư vấn khóa học."""
    with (BASE_DIR / "config" / "test_cases.json").open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("config/test_cases.json phải là một JSON list.")
    return data


def run_baseline_chatbot(user_query: str, provider: BaseLLMProvider) -> str:
    """Chạy baseline một lượt; baseline không có quyền gọi tool."""
    return provider.generate(user_query, system_prompt=CHATBOT_BASELINE_PROMPT).strip()


def _parse_action(response: str) -> tuple[str, dict[str, Any]] | None:
    match = ACTION_PATTERN.search(response)
    if not match:
        return None
    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    tool_name, arguments = payload.get("tool"), payload.get("arguments", {})
    if not isinstance(tool_name, str) or not isinstance(arguments, dict):
        return None
    return tool_name, arguments


def _execute_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Chỉ thực thi tool đã đăng ký và biến mọi lỗi thành Observation an toàn."""
    tool = AVAILABLE_TOOLS.get(tool_name)
    if tool is None:
        return {"ok": False, "error": f"Tool '{tool_name}' không được phép sử dụng."}
    try:
        inspect.signature(tool).bind(**arguments)
    except TypeError as error:
        return {"ok": False, "error": f"Tham số không hợp lệ cho {tool_name}: {error}"}

    started_at = time.monotonic()
    try:
        result = tool(**arguments)
    except Exception as error:  # Tool boundary: không để lỗi tool làm app crash.
        return {"ok": False, "error": f"Tool {tool_name} gặp lỗi: {error}"}

    if time.monotonic() - started_at > TIMEOUT_SECONDS:
        return {"ok": False, "error": f"Tool {tool_name} vượt giới hạn {TIMEOUT_SECONDS} giây."}
    return result if isinstance(result, dict) else {"ok": True, "result": result}


def _build_agent_prompt(user_query: str, history: list[str]) -> str:
    observations = "\n".join(history) if history else "Chưa có Observation."
    return (
        f"User question: {user_query}\n\n"
        f"Agent history:\n{observations}\n\n"
        "Hãy trả lời đúng một Thought/Action hoặc Thought/Final Answer theo system prompt."
    )


def run_react_agent(user_query: str, provider: BaseLLMProvider, *, verbose: bool = False) -> dict[str, Any]:
    """Chạy ReAct loop có parser, tool registry và giới hạn số vòng lặp."""
    history: list[str] = []
    trace: list[dict[str, Any]] = []

    for step in range(1, MAX_ITERATIONS + 1):
        response = provider.generate(
            _build_agent_prompt(user_query, history), system_prompt=REACT_SYSTEM_PROMPT
        ).strip()
        trace_item: dict[str, Any] = {"step": step, "model_response": response}

        final_match = FINAL_PATTERN.search(response)
        if final_match:
            answer = final_match.group(1).strip()
            trace_item["final_answer"] = answer
            trace.append(trace_item)
            if verbose:
                print(f"🏁 Final Answer: {answer}")
            return {"status": "completed", "answer": answer, "trace": trace}

        action = _parse_action(response)
        if action is None:
            answer = "Mình chưa thể hiểu yêu cầu tool một cách an toàn. Bạn hãy thử diễn đạt lại yêu cầu."
            trace_item["error"] = "Không parse được Action JSON."
            trace.append(trace_item)
            return {"status": "fallback", "answer": answer, "trace": trace}

        tool_name, arguments = action
        observation = _execute_tool(tool_name, arguments)
        trace_item.update({"tool": tool_name, "arguments": arguments, "observation": observation})
        trace.append(trace_item)
        history.append(
            "\n".join(
                [
                    f"Thought/Action response: {response}",
                    f"Observation: {json.dumps(observation, ensure_ascii=False)}",
                ]
            )
        )
        if verbose:
            print(f"🧠 {response}")
            print(f"👁️ Observation: {json.dumps(observation, ensure_ascii=False)}")

    answer = (
        f"Mình đã dừng sau {MAX_ITERATIONS} bước để tránh lặp vô hạn. "
        "Bạn hãy kiểm tra lại thông tin đầu vào hoặc liên hệ cố vấn học tập."
    )
    if verbose:
        print(f"🛡️ GUARDRAIL: {answer}")
    return {"status": "guardrail", "answer": answer, "trace": trace}


def _print_case(case: dict[str, Any], provider: BaseLLMProvider) -> None:
    print(f"\n{'=' * 64}\nTest #{case['id']}: {case['category']}\n{case['question']}")
    baseline = run_baseline_chatbot(case["question"], provider)
    print(f"\n💬 Baseline: {baseline}")
    if "Đơn giản" in case["category"]:
        print("🧭 Hybrid route: dùng Chatbot baseline, không cần gọi tool.")
        return
    print("\n🤖 ReAct Agent:")
    result = run_react_agent(case["question"], provider, verbose=True)
    print(f"📌 Status: {result['status']}")


if __name__ == "__main__":
    print("=" * 64)
    print("🏫 LAB 3 — TRỢ LÝ TƯ VẤN KHÓA HỌC CHO SINH VIÊN")
    print("=" * 64)
    load_dotenv()
    provider = get_llm_provider()
    print(f"🔌 Provider: {provider.__class__.__name__}")

    for test_case in load_test_cases():
        _print_case(test_case, provider)
