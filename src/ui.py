"""Web UI thuần Python cho Trợ lý tư vấn khóa học MIT OpenCourseWare."""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


BASE_DIR = Path(__file__).resolve().parent.parent


def _load_local_env() -> None:
    """Đọc .env tối thiểu để UI chạy ngay cả khi chưa có python-dotenv."""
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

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
    :root { --ink:#102a43; --muted:#627d98; --blue:#1769aa; --line:#d9e2ec; --paper:#fff; }
    * { box-sizing:border-box; }
    body { margin:0; color:var(--ink); font:16px/1.55 Inter,Segoe UI,Arial,sans-serif;
      background:radial-gradient(circle at 10% 0%,#dcecff 0,transparent 28rem),#f5f8fc; }
    main { width:min(1120px,calc(100% - 32px)); margin:32px auto 64px; }
    .hero { padding:32px; color:#fff; border-radius:24px;
      background:linear-gradient(125deg,#102a43,#174ea6 58%,#117c91);
      box-shadow:0 22px 60px #102a4326; }
    .hero h1 { margin:0; font-size:clamp(2rem,5vw,3.7rem); letter-spacing:-.04em; }
    .hero p { margin:10px 0 0; max-width:680px; color:#d9eaff; }
    .status { display:inline-flex; gap:8px; align-items:center; margin-top:18px; padding:7px 12px;
      border:1px solid #ffffff4a; border-radius:999px; background:#ffffff16; font-size:14px; }
    .dot { width:9px; height:9px; border-radius:50%; background:#55e6a5; box-shadow:0 0 0 4px #55e6a533; }
    .panel { margin-top:22px; padding:24px; border:1px solid var(--line); border-radius:20px;
      background:#ffffffdf; box-shadow:0 12px 36px #102a4312; backdrop-filter:blur(12px); }
    .modes { display:flex; gap:8px; flex-wrap:wrap; }
    .mode { border:1px solid var(--line); background:#fff; color:var(--ink); padding:9px 14px;
      border-radius:999px; cursor:pointer; font-weight:650; }
    .mode.active { color:#fff; background:var(--blue); border-color:var(--blue); }
    .grid { display:grid; grid-template-columns:1fr 2fr; gap:16px; margin-top:18px; }
    label { display:block; font-size:14px; font-weight:700; margin-bottom:7px; }
    input,select { width:100%; height:46px; border:1px solid #bcccdc; border-radius:11px;
      padding:0 13px; background:#fff; color:var(--ink); font:inherit; outline:none; }
    input:focus,select:focus { border-color:var(--blue); box-shadow:0 0 0 3px #1769aa20; }
    .actions { display:flex; gap:12px; align-items:center; margin-top:18px; flex-wrap:wrap; }
    button.primary { border:0; border-radius:12px; padding:12px 20px; color:#fff; background:var(--blue);
      font-weight:750; cursor:pointer; box-shadow:0 8px 20px #1769aa33; }
    button:disabled { opacity:.55; cursor:wait; }
    .check { display:flex; gap:8px; align-items:center; color:var(--muted); font-size:14px; }
    .check input { width:auto; height:auto; }
    #message { margin-top:20px; }
    .answer,.error { padding:16px 18px; border-radius:13px; }
    .answer { background:#eaf4ff; border-left:5px solid var(--blue); }
    .error { background:#fff0f0; border-left:5px solid #d64545; }
    .section-title { margin:28px 0 12px; font-size:1.35rem; }
    .cards { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }
    .card { display:flex; flex-direction:column; min-height:260px; padding:18px; border:1px solid var(--line);
      border-radius:17px; background:#fff; box-shadow:0 10px 28px #102a4310; }
    .card h3 { margin:0 0 7px; line-height:1.25; }
    .meta { color:var(--muted); font-size:13px; }
    .desc { color:#334e68; font-size:14px; flex:1; }
    .card a { display:block; text-align:center; text-decoration:none; color:#fff; background:#243b53;
      border-radius:10px; padding:9px 12px; font-weight:700; }
    details { margin-top:18px; border:1px solid var(--line); border-radius:13px; background:#fff; padding:12px 15px; }
    .trace { padding:9px 0; border-bottom:1px solid #edf2f7; font-size:14px; }
    .baseline { margin-top:14px; padding:14px; border-radius:12px; background:#fff8df; }
    .hidden { display:none !important; }
    @media (max-width:820px) { .grid,.cards { grid-template-columns:1fr; } .hero { padding:24px; } }
  </style>
</head>
<body>
<main>
  <section class="hero">
    <h1>MIT OCW Course Advisor</h1>
    <p>Tìm khóa học mở và nhận gợi ý cá nhân hóa từ catalogue MIT Learn.</p>
    <div class="status"><span class="dot"></span><span id="provider">Đang kiểm tra provider…</span></div>
  </section>

  <section class="panel">
    <div class="modes">
      <button class="mode active" data-mode="profile">Tư vấn theo hồ sơ</button>
      <button class="mode" data-mode="search">Tìm khóa học chung</button>
    </div>
    <div class="grid">
      <div id="profile-field">
        <label for="student">Hồ sơ demo</label>
        <select id="student"><option>demo_001</option><option>demo_002</option></select>
      </div>
      <div>
        <label for="goal">Chủ đề muốn học</label>
        <input id="goal" value="Data Science" placeholder="AI, Machine Learning, Python…">
      </div>
    </div>
    <div class="actions">
      <button id="submit" class="primary">Tìm và tư vấn khóa học</button>
      <label class="check"><input id="compare" type="checkbox"> So sánh với Chatbot baseline</label>
    </div>
    <div id="message"><div class="answer">Nhập chủ đề rồi nhấn nút để bắt đầu.</div></div>
    <div id="results"></div>
  </section>
</main>
<script>
let mode = "profile";
const $ = id => document.getElementById(id);
document.querySelectorAll(".mode").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".mode").forEach(x => x.classList.remove("active"));
  button.classList.add("active"); mode = button.dataset.mode;
  $("profile-field").classList.toggle("hidden", mode === "search");
}));
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({
  "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
}[c]));
const clean = value => String(value ?? "").replace(/<[^>]*>/g," ").replace(/\s+/g," ").trim();

fetch("/health").then(r => r.json()).then(data => {
  $("provider").textContent = `${data.provider} · MIT OpenCourseWare`;
});

$("submit").addEventListener("click", async () => {
  const goal = $("goal").value.trim();
  if (!goal) { $("message").innerHTML = '<div class="error">Hãy nhập chủ đề muốn học.</div>'; return; }
  $("submit").disabled = true; $("submit").textContent = "Đang tìm khóa học…";
  $("message").innerHTML = '<div class="answer">Đang đọc catalogue MIT và chuẩn bị gợi ý…</div>';
  $("results").innerHTML = "";
  try {
    const response = await fetch("/api/advisor", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({mode, goal, student_id:$("student").value, compare:$("compare").checked})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Không thể xử lý yêu cầu.");
    const kind = data.result.status === "completed" ? "answer" : "error";
    $("message").innerHTML = `<div class="${kind}">${escapeHtml(data.result.answer)}</div>`;
    const courses = data.courses || [];
    let html = courses.length ? '<h2 class="section-title">Khóa học đề xuất</h2><div class="cards">' : "";
    courses.forEach(course => {
      const levels = (course.level || []).join(", ") || "Không ghi rõ";
      const topics = (course.topics || []).slice(0,4).join(" · ");
      const desc = clean(course.description).slice(0,360);
      html += `<article class="card"><h3>${escapeHtml(course.title)}</h3>
        <div class="meta">${escapeHtml(levels)}</div><p class="desc">${escapeHtml(desc)}</p>
        <div class="meta">${escapeHtml(topics)}</div>
        <a href="${escapeHtml(course.url)}" target="_blank" rel="noopener">Mở khóa học ↗</a></article>`;
    });
    if (courses.length) html += "</div>";
    html += '<details><summary>Xem quá trình gọi công cụ</summary>';
    (data.result.trace || []).forEach(item => {
      html += `<div class="trace"><strong>Bước ${item.step}</strong> — ${
        item.tool ? `Tool: <code>${escapeHtml(item.tool)}</code>` : "Hoàn tất câu trả lời"
      }</div>`;
    });
    html += "</details>";
    if (data.baseline) html += `<div class="baseline"><strong>Chatbot baseline:</strong><br>${escapeHtml(data.baseline)}</div>`;
    $("results").innerHTML = html;
  } catch (error) {
    $("message").innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`;
  } finally {
    $("submit").disabled = false; $("submit").textContent = "Tìm và tư vấn khóa học";
  }
});
</script>
</body>
</html>"""


def _latest_courses(trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for item in reversed(trace):
        observation = item.get("observation")
        if isinstance(observation, dict) and isinstance(observation.get("courses"), list):
            return observation["courses"]
    return []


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
            goal = str(payload.get("goal", "")).strip()
            if not goal:
                self._send_json({"error": "Hãy nhập chủ đề muốn học."}, 400)
                return
            if payload.get("mode") == "profile":
                student_id = str(payload.get("student_id", "")).strip()
                query = (
                    f"Tôi là {student_id}, muốn tự học {goal}. "
                    "Hãy gợi ý khóa MIT OpenCourseWare phù hợp với hồ sơ của tôi."
                )
            else:
                query = f"Hãy tìm các khóa MIT OpenCourseWare phù hợp để tự học {goal}."
            result = run_react_agent(query, PROVIDER)
            baseline = (
                run_baseline_chatbot(query, PROVIDER) if payload.get("compare") else ""
            )
            self._send_json(
                {
                    "result": result,
                    "courses": _latest_courses(result.get("trace", [])),
                    "baseline": baseline,
                }
            )
        except (json.JSONDecodeError, ValueError) as error:
            self._send_json({"error": f"Yêu cầu không hợp lệ: {error}"}, 400)
        except Exception as error:
            self._send_json({"error": f"Ứng dụng gặp lỗi: {error}"}, 500)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[UI] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), UIHandler)
    print(f"MIT OCW Course Advisor đang chạy tại http://{HOST}:{PORT}")
    print(f"Provider: {PROVIDER.__class__.__name__}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng UI.")
    finally:
        server.server_close()
