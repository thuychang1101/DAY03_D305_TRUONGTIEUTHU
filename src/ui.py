"""Web chat UI cho bốn cấp độ AI của bài Lab 3."""

import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


BASE_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = BASE_DIR / "src"


def _load_local_env() -> None:
    """Đọc .env tối thiểu ngay cả khi chưa cài python-dotenv."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_local_env()
sys.path.insert(0, str(SRC_DIR))

from ai_levels.level1_rule_based import rule_based_bot
from ai_levels.level4_autonomous_agent import run_autonomous_advisor
from app import run_baseline_chatbot, run_react_agent
from providers import get_llm_provider


HOST = "127.0.0.1"
PORT = int(os.getenv("UI_PORT", "8501"))
PROVIDER = get_llm_provider()


PAGE = r"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MIT OCW Course Advisor</title>
  <style>
    :root { --ink:#102a43; --muted:#627d98; --blue:#1769aa; --line:#d9e2ec; }
    * { box-sizing:border-box; }
    body { margin:0; color:var(--ink); font:16px/1.5 Inter,Segoe UI,Arial,sans-serif;
      background:radial-gradient(circle at 10% 0%,#dcecff 0,transparent 28rem),#f5f8fc; }
    main { width:min(1120px,calc(100% - 28px)); margin:28px auto 60px; }
    .hero { padding:30px; color:#fff; border-radius:24px;
      background:linear-gradient(125deg,#102a43,#174ea6 58%,#117c91);
      box-shadow:0 22px 60px #102a4326; }
    .hero h1 { margin:0; font-size:clamp(2rem,5vw,3.5rem); letter-spacing:-.04em; }
    .hero p { margin:9px 0 0; color:#d9eaff; }
    .status { display:inline-flex; gap:8px; align-items:center; margin-top:16px; padding:7px 12px;
      border:1px solid #ffffff4a; border-radius:999px; background:#ffffff16; font-size:14px; }
    .dot { width:9px; height:9px; border-radius:50%; background:#55e6a5; }
    .panel { margin-top:20px; padding:22px; border:1px solid var(--line); border-radius:20px;
      background:#ffffffea; box-shadow:0 12px 36px #102a4312; }
    .ai-modes { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:9px; }
    .ai-mode { padding:11px 8px; border:1px solid var(--line); border-radius:12px;
      background:#fff; color:#334e68; cursor:pointer; font-weight:750; }
    .ai-mode.active { color:#fff; border-color:var(--blue); background:var(--blue);
      box-shadow:0 7px 18px #1769aa2f; }
    .mode-help { min-height:23px; margin:8px 0 14px; color:var(--muted); font-size:14px; }
    .toolbar { display:flex; justify-content:flex-end; gap:14px; align-items:center; flex-wrap:wrap; }
    label { display:block; font-size:14px; font-weight:700; }
    input { height:46px; border:1px solid #bcccdc; border-radius:11px;
      padding:0 13px; background:#fff; color:var(--ink); font:inherit; outline:none; }
    input:focus { border-color:var(--blue); box-shadow:0 0 0 3px #1769aa20; }
    .check { display:flex; gap:8px; align-items:center; color:var(--muted); font-size:14px; }
    .check input { width:auto; height:auto; }
    .chat { height:min(50vh,520px); min-height:320px; overflow-y:auto; padding:18px 4px;
      scroll-behavior:smooth; }
    .message { display:flex; margin:10px 0; }
    .message.user { justify-content:flex-end; }
    .bubble { max-width:min(78%,760px); padding:12px 15px; border-radius:17px; white-space:pre-wrap; }
    .assistant .bubble { background:#edf4ff; border-bottom-left-radius:5px; }
    .user .bubble { color:#fff; background:var(--blue); border-bottom-right-radius:5px; }
    .bubble strong { font-weight:800; }
    .bubble a { color:#0b5cab; font-weight:700; text-decoration:none;
      border-bottom:1px solid #0b5cab55; overflow-wrap:anywhere; }
    .bubble a:hover { border-bottom-color:#0b5cab; }
    .message.error .bubble { background:#fff0f0; border:1px solid #ffd0d0; color:#8a1f1f; }
    .typing { color:var(--muted); font-style:italic; }
    .suggestions { display:flex; gap:8px; overflow-x:auto; padding:3px 0 12px; }
    .suggestion { flex:0 0 auto; padding:7px 11px; border:1px solid var(--line);
      border-radius:999px; background:#fff; color:#334e68; cursor:pointer; }
    .composer { display:grid; grid-template-columns:1fr auto; gap:10px; padding-top:13px;
      border-top:1px solid var(--line); }
    .composer input { width:100%; height:50px; }
    button.primary { border:0; border-radius:12px; padding:12px 22px; color:#fff;
      background:var(--blue); font-weight:750; cursor:pointer; box-shadow:0 8px 20px #1769aa33; }
    button:disabled { opacity:.55; cursor:wait; }
    .section-title { margin:26px 0 11px; font-size:1.35rem; }
    .cards { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:13px; }
    .card { display:flex; flex-direction:column; min-height:250px; padding:17px;
      border:1px solid var(--line); border-radius:16px; background:#fff;
      box-shadow:0 10px 28px #102a4310; }
    .card h3 { margin:0 0 7px; line-height:1.25; }
    .meta { color:var(--muted); font-size:13px; }
    .desc { color:#334e68; font-size:14px; flex:1; }
    .card a { display:block; text-align:center; text-decoration:none; color:#fff;
      background:#243b53; border-radius:10px; padding:9px 12px; font-weight:700; }
    details { margin-top:17px; border:1px solid var(--line); border-radius:13px;
      background:#fff; padding:12px 15px; }
    .trace { padding:8px 0; border-bottom:1px solid #edf2f7; font-size:14px; }
    .baseline { margin-top:13px; padding:13px; border-radius:12px; background:#fff8df; }
    @media (max-width:820px) {
      .ai-modes { grid-template-columns:repeat(2,1fr); }
      .cards { grid-template-columns:1fr; }
      .hero { padding:23px; }
      .bubble { max-width:90%; }
      .composer { grid-template-columns:1fr; }
    }
  </style>
</head>
<body>
<main>
  <section class="hero">
    <h1>MIT OCW Course Advisor</h1>
    <p>Chat với bốn cấp độ AI và khám phá khóa học từ catalogue MIT Learn.</p>
    <div class="status"><span class="dot"></span><span id="provider">Đang kiểm tra provider…</span></div>
  </section>

  <section class="panel">
    <div class="ai-modes" aria-label="Chọn cấp độ AI">
      <button class="ai-mode" data-ai-mode="level1">1 · Rule-Based</button>
      <button class="ai-mode" data-ai-mode="level2">2 · LLM Chatbot</button>
      <button class="ai-mode active" data-ai-mode="level3">3 · ReAct Agent</button>
      <button class="ai-mode" data-ai-mode="level4">4 · Autonomous</button>
    </div>
    <p id="mode-help" class="mode-help">ReAct Agent suy luận và chủ động gọi MIT Learn tools.</p>

    <div class="toolbar">
      <label class="check"><input id="compare" type="checkbox"> So sánh với Chatbot baseline</label>
    </div>

    <div id="chat" class="chat">
      <div class="message assistant"><div class="bubble">Chào bạn! Hãy chọn một mode AI và cho mình biết chủ đề bạn muốn học.</div></div>
    </div>
    <div class="suggestions">
      <button class="suggestion">Gợi ý lộ trình Data Science</button>
      <button class="suggestion">Tìm khóa Machine Learning cho người mới</button>
      <button class="suggestion">Tôi nên học Python hay AI trước?</button>
    </div>
    <div class="composer">
      <input id="chat-input" autocomplete="off" placeholder="Nhập tin nhắn và nhấn Enter…">
      <button id="send" class="primary">Gửi</button>
    </div>
    <div id="results"></div>
  </section>
</main>

<script>
const $ = id => document.getElementById(id);
const history = [];
let aiMode = "level3";
const modeHelp = {
  level1:"Bot luật if/else cố định — không dùng LLM, không gọi API.",
  level2:"LLM Chatbot trả lời một lượt — không được gọi tool.",
  level3:"ReAct Agent suy luận và chủ động gọi MIT Learn tools.",
  level4:"Autonomous Agent tự lập kế hoạch, lưu memory và đánh giá kết quả."
};
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({
  "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
}[c]));
const clean = value => String(value ?? "").replace(/<[^>]*>/g," ").replace(/\s+/g," ").trim();
const formatMessage = value => {
  let text = escapeHtml(value);
  text = text.replace(
    /\[([^\]]+)\]\s*\((https?:\/\/[^)\s]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1 ↗</a>'
  );
  text = text.replace(/\*\*([\s\S]+?)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/(^|\n)#{1,6}\s+([^\n]+)/g, "$1<strong>$2</strong>");
  return text.replace(/\n/g, "<br>");
};

document.querySelectorAll(".ai-mode").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".ai-mode").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  aiMode = button.dataset.aiMode;
  $("mode-help").textContent = modeHelp[aiMode];
}));

function addMessage(role, text, extraClass="") {
  const node = document.createElement("div");
  node.className = `message ${role} ${extraClass}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = role === "assistant" ? formatMessage(text) : escapeHtml(text);
  node.appendChild(bubble);
  $("chat").appendChild(node);
  $("chat").scrollTop = $("chat").scrollHeight;
  return node;
}

fetch("/health").then(r => r.json()).then(data => {
  $("provider").textContent = `${data.provider} · MIT OpenCourseWare`;
});

async function sendMessage() {
  const message = $("chat-input").value.trim();
  if (!message || $("send").disabled) return;
  $("chat-input").value = "";
  addMessage("user", message);
  history.push({role:"user", text:message});
  $("send").disabled = true;
  const typing = addMessage("assistant", "Đang xử lý yêu cầu…", "typing");
  try {
    const response = await fetch("/api/advisor", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        message,
        ai_mode:aiMode,
        compare:$("compare").checked,
        history:history.slice(-6)
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Không thể xử lý yêu cầu.");
    typing.remove();
    addMessage("assistant", data.result.answer, data.result.status === "completed" ? "" : "error");
    history.push({role:"assistant", text:data.result.answer});

    const courses = data.courses || [];
    let output = courses.length
      ? `<h2 class="section-title">Khóa học đề xuất · ${escapeHtml(data.mode_label)}</h2><div class="cards">`
      : "";
    courses.forEach(course => {
      const levels = (course.level || []).join(", ") || "Không ghi rõ";
      const topics = (course.topics || []).slice(0,4).join(" · ");
      const description = clean(course.description).slice(0,360);
      output += `<article class="card"><h3>${escapeHtml(course.title)}</h3>
        <div class="meta">${escapeHtml(levels)}</div>
        <p class="desc">${escapeHtml(description)}</p>
        <div class="meta">${escapeHtml(topics)}</div>
        <a href="${escapeHtml(course.url)}" target="_blank" rel="noopener">Mở khóa học ↗</a>
      </article>`;
    });
    if (courses.length) output += "</div>";
    output += `<details><summary>Xem quá trình xử lý · ${escapeHtml(data.mode_label)}</summary>`;
    (data.result.trace || []).forEach(item => {
      output += `<div class="trace"><strong>Bước ${item.step}</strong> — ${
        item.tool ? `Tool: <code>${escapeHtml(item.tool)}</code>` : "Hoàn tất câu trả lời"
      }</div>`;
    });
    output += "</details>";
    if (data.baseline) {
      output += `<div class="baseline"><strong>Chatbot baseline:</strong><br>${escapeHtml(data.baseline)}</div>`;
    }
    $("results").innerHTML = output;
  } catch (error) {
    typing.remove();
    addMessage("assistant", error.message, "error");
  } finally {
    $("send").disabled = false;
    $("chat-input").focus();
  }
}

$("send").addEventListener("click", sendMessage);
$("chat-input").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});
document.querySelectorAll(".suggestion").forEach(button => button.addEventListener("click", () => {
  $("chat-input").value = button.textContent;
  sendMessage();
}));
$("chat-input").focus();
</script>
</body>
</html>"""


MODE_LABELS = {
    "level1": "Rule-Based Bot",
    "level2": "LLM Chatbot",
    "level3": "ReAct Agent",
    "level4": "Autonomous Agent",
}


def _latest_courses(trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for item in reversed(trace):
        observation = item.get("observation")
        if isinstance(observation, dict) and isinstance(observation.get("courses"), list):
            return observation["courses"]
    return []


def _conversation_query(
    message: str,
    raw_history: Any,
) -> str:
    lines = []
    if isinstance(raw_history, list):
        for item in raw_history[-6:-1]:
            if not isinstance(item, dict):
                continue
            role = "Người dùng" if item.get("role") == "user" else "Trợ lý"
            text = str(item.get("text", ""))[:800]
            if text:
                lines.append(f"{role}: {text}")
    return (
        f"Lịch sử hội thoại gần đây:\n{chr(10).join(lines) or '(chưa có)'}\n"
        f"Tin nhắn mới nhất: {message}"
    )


def _run_mode(
    ai_mode: str,
    message: str,
    query: str,
) -> dict[str, Any]:
    if ai_mode == "level1":
        answer = rule_based_bot(message)
        return {
            "status": "completed",
            "answer": answer,
            "trace": [{"step": 1, "final_answer": answer}],
        }
    if ai_mode == "level2":
        answer = run_baseline_chatbot(query, PROVIDER)
        return {
            "status": "completed",
            "answer": answer,
            "trace": [{"step": 1, "final_answer": answer}],
        }
    if ai_mode == "level4":
        return run_autonomous_advisor(message, "", PROVIDER)
    return run_react_agent(query, PROVIDER)


class UIHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/health":
            self._send_json({"ok": True, "provider": PROVIDER.__class__.__name__})
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/advisor":
            self._send_json({"error": "Not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            message = str(payload.get("message", "")).strip()
            if not message:
                self._send_json({"error": "Hãy nhập tin nhắn."}, 400)
                return
            ai_mode = str(payload.get("ai_mode", "level3"))
            if ai_mode not in MODE_LABELS:
                ai_mode = "level3"
            query = _conversation_query(message, payload.get("history", []))
            result = _run_mode(ai_mode, message, query)
            baseline = (
                run_baseline_chatbot(query, PROVIDER)
                if payload.get("compare") and ai_mode != "level2"
                else ""
            )
            self._send_json(
                {
                    "result": result,
                    "courses": _latest_courses(result.get("trace", [])),
                    "baseline": baseline,
                    "mode_label": MODE_LABELS[ai_mode],
                }
            )
        except (json.JSONDecodeError, ValueError) as error:
            self._send_json({"error": f"Yêu cầu không hợp lệ: {error}"}, 400)
        except Exception as error:
            self._send_json({"error": f"Ứng dụng gặp lỗi: {error}"}, 500)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[UI] {self.address_string()} - {format % args}")


class AdvisorHTTPServer(ThreadingHTTPServer):
    """Ngăn nhiều phiên bản UI cùng giữ cổng trên Windows."""

    allow_reuse_address = False

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


if __name__ == "__main__":
    server = AdvisorHTTPServer((HOST, PORT), UIHandler)
    print(f"MIT OCW Course Advisor đang chạy tại http://{HOST}:{PORT}")
    print(f"Provider: {PROVIDER.__class__.__name__}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng UI.")
    finally:
        server.server_close()
