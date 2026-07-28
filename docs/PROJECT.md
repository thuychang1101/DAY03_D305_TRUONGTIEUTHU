# MIT OpenCourseWare Course Advisor

Ứng dụng trợ lý tư vấn khóa học trực tuyến cho đề tài số 7 của Lab 3. Dự án minh họa sự khác nhau giữa bốn cấp độ AI: Rule-Based Bot, LLM Chatbot, ReAct Agent và Autonomous Agent.

Dữ liệu khóa học được lấy trực tiếp từ MIT Learn API, không dùng danh sách khóa học mock trong giao diện.

## Tính năng chính
![alt text](image.png)

- Giao diện chat chạy trên trình duyệt.
- Bốn chế độ AI có thể chuyển đổi trực tiếp trên giao diện.
- Tìm kiếm khóa học thật từ MIT OpenCourseWare.
- Hiển thị tên khóa học, mô tả, cấp độ và URL nguồn.
- Hiển thị trace để quan sát quá trình Agent gọi tool.
- Hỗ trợ nhiều LLM provider: OpenAI, Gemini, Anthropic, OpenRouter và Mock.
- Có guardrail giới hạn số vòng lặp và kiểm tra tool trước khi thực thi.
![alt text](image-1.png)
## Bốn chế độ AI

| Cấp độ | Chế độ | Cách hoạt động | Gọi tool |
| --- | --- | --- | :---: |
| 1 | Rule-Based Bot | Dùng các luật và từ khóa cố định, không cần API key | Không |
| 2 | LLM Chatbot | Gửi câu hỏi trực tiếp tới LLM và nhận một câu trả lời | Không |
| 3 | ReAct Agent | Suy luận theo chu trình Thought → Action → Observation | Có |
| 4 | Autonomous Agent | Tự lập kế hoạch, tìm dữ liệu, lưu memory và tổng hợp kết quả | Có |

Chế độ mặc định trên giao diện là ReAct Agent.

## Kiến trúc hoạt động

```mermaid
flowchart LR
    U[Người dùng] --> UI[Giao diện chat]
    UI --> M{Chọn AI mode}
    M --> L1[Rule-Based]
    M --> L2[LLM Chatbot]
    M --> L3[ReAct Agent]
    M --> L4[Autonomous Agent]
    L2 --> P[LLM Provider]
    L3 --> P
    L4 --> P
    L3 --> T[Tool Registry]
    L4 --> T
    T --> API[MIT Learn API]
    API --> UI
```

## Nguồn dữ liệu

Ứng dụng gọi endpoint:

```text
GET https://api.learn.mit.edu/api/v1/courses/?platform=ocw&limit=100
```

Trong đó:

- `platform=ocw`: chỉ lấy khóa học thuộc MIT OpenCourseWare.
- `limit=100`: lấy tối đa 100 bản ghi cho mỗi lần tải.
- Dữ liệu được cache trong bộ nhớ 5 phút để giảm số lần gọi API.
- Mỗi kết quả tìm kiếm hiển thị tối đa 5 khóa học phù hợp nhất.

MIT OCW cung cấp tài nguyên tự học. Kết quả của ứng dụng không xác nhận việc đăng ký, tín chỉ hoặc chứng chỉ.

## Danh sách tools

Các tool được đăng ký trong `AVAILABLE_TOOLS`:

| Tool | Tham số | Chức năng |
| --- | --- | --- |
| `search_courses` | `keyword: str` | Tìm khóa MIT OCW theo tên, mô tả, topic hoặc department |
| `get_student_profile` | `student_id: str` | Đọc hồ sơ demo trong `config/student_profiles.json` |
| `recommend_courses` | `student_id: str`, `goal: str` | Gợi ý tối đa 3 khóa học dựa trên mục tiêu và hồ sơ demo |

Giao diện hiện không có form chọn hồ sơ. Khi cần thử tool cá nhân hóa ở ReAct Agent, có thể nhập mã demo trực tiếp trong câu hỏi, ví dụ:

```text
Tôi là demo_001, hãy gợi ý khóa MIT OCW về Data Science.
```

## Cấu trúc dự án

```text
DAY03_D305_TRUONGTIEUTHU/
├── config/
│   ├── course_catalog.json
│   ├── student_profiles.json
│   └── test_cases.json
├── docs/
│   ├── CODELAB.md
│   ├── DANH_SACH_DE_TAI.md
│   ├── PHAN_CONG_CONG_VIEC.md
│   ├── dataset_sources.md
│   ├── hybrid_flowchart.mermaid
│   └── trace_eval.md
├── src/
│   ├── ai_levels/
│   │   ├── level1_rule_based.py
│   │   ├── level2_llm_chatbot.py
│   │   ├── level3_reactive_agent.py
│   │   └── level4_autonomous_agent.py
│   ├── app.py
│   ├── prompts.py
│   ├── providers.py
│   ├── tools.py
│   └── ui.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Yêu cầu

- Python 3.10 trở lên.
- Có kết nối Internet để gọi MIT Learn API và LLM provider.
- API key của provider nếu không dùng `mock`.

## Cài đặt

Mở terminal tại thư mục dự án:

```cmd
cd /d D:\AITHUCCHIEN\Day03\DAY03_D305_TRUONGTIEUTHU
```

Khuyến nghị tạo môi trường ảo:

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Nếu máy không nhận lệnh `python`, hãy dùng đường dẫn đầy đủ tới `python.exe` đã cài trên máy.

## Cấu hình môi trường

Tạo file `.env` từ file mẫu.

Với Command Prompt:

```cmd
copy .env.example .env
```

Với PowerShell:

```powershell
Copy-Item .env.example .env
```

Mở `.env` và chọn một provider:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key_here
LLM_MODEL=
```

Các giá trị hợp lệ của `LLM_PROVIDER`:

| Provider | Giá trị cấu hình | API key |
| --- | --- | --- |
| OpenAI | `openai` | `OPENAI_API_KEY` |
| Google Gemini | `gemini` | `GEMINI_API_KEY` |
| Anthropic | `anthropic` | `ANTHROPIC_API_KEY` |
| OpenRouter | `openrouter` | `OPENROUTER_API_KEY` |
| Offline Mock | `mock` | Không cần |

Khi để `LLM_MODEL=` trống, ứng dụng dùng model mặc định được khai báo trong `src/providers.py`.

Không đưa API key thật vào `.env.example`, Git hoặc ảnh chụp màn hình. File `.env` đã được đưa vào `.gitignore`.

## Chạy giao diện

Sau khi kích hoạt môi trường Python:

```cmd
python src\ui.py
```

Mở trình duyệt tại:

```text
http://127.0.0.1:8501
```

Chỉ chạy một phiên bản UI tại một thời điểm. Dùng `Ctrl + C` trong terminal để dừng server trước khi chạy lại.

## Cách sử dụng

1. Chọn một trong bốn AI modes.
2. Nhập chủ đề hoặc mục tiêu học tập.
3. Nhấn `Enter` hoặc nút **Gửi**.
4. Xem câu trả lời và danh sách khóa học.
5. Mở phần **Xem quá trình xử lý** để kiểm tra trace của Agent.
6. Có thể bật **So sánh với Chatbot baseline** để quan sát sự khác biệt.

Ví dụ câu hỏi:

```text
Tìm khóa Machine Learning cho người mới.
```

```text
Gợi ý lộ trình tự học Data Science từ MIT OpenCourseWare.
```

```text
Tôi nên học Python hay Artificial Intelligence trước?
```

## ReAct loop và guardrails

ReAct Agent thực hiện tối đa 3 vòng:

```text
Thought
  ↓
Action: {"tool": "...", "arguments": {...}}
  ↓
Observation
  ↓
Final Answer
```

Các lớp bảo vệ hiện có:

- Chỉ cho phép gọi tool nằm trong `AVAILABLE_TOOLS`.
- Kiểm tra tên và kiểu tham số trước khi gọi tool.
- Chuyển lỗi tool thành Observation an toàn thay vì làm ứng dụng crash.
- Giới hạn tối đa 3 vòng lặp.
- Timeout MIT Learn API là 15 giây.
- Không tự khẳng định người dùng đã đăng ký, nhận tín chỉ hoặc chứng chỉ.

## Xử lý lỗi thường gặp

### `No module named 'openai'`

Thư viện chưa được cài trong đúng Python đang chạy UI:

```cmd
python -m pip install -r requirements.txt
```

Kiểm tra Python và package:

```cmd
python -c "import sys, openai; print(sys.executable); print(openai.__version__)"
```

### `WinError 10048`

Cổng `8501` đang được một phiên bản UI khác sử dụng. Quay lại terminal cũ và nhấn:

```text
Ctrl + C
```

Sau đó mới chạy lại:

```cmd
python src\ui.py
```

### Trang vẫn hiển thị giao diện cũ

Nhấn `Ctrl + F5` để trình duyệt tải lại toàn bộ HTML, CSS và JavaScript.

### Provider báo thiếu API key

Kiểm tra `LLM_PROVIDER` và API key tương ứng trong `.env`. Có thể dùng:

```dotenv
LLM_PROVIDER=mock
```

để kiểm thử không cần API key.

### Không lấy được dữ liệu MIT

Kiểm tra kết nối Internet và thử mở endpoint MIT Learn API. Ứng dụng sẽ trả thông báo fallback nếu API timeout hoặc phản hồi không hợp lệ.

## Tài liệu liên quan

- `docs/CODELAB.md`: hướng dẫn bài lab.
- `docs/PHAN_CONG_CONG_VIEC.md`: checklist và phân công.
- `docs/DANH_SACH_DE_TAI.md`: danh sách đề tài.
- `docs/dataset_sources.md`: nguồn dữ liệu.
- `docs/trace_eval.md`: trace và đánh giá Agentic Fit.
- `docs/hybrid_flowchart.mermaid`: sơ đồ luồng Hybrid.

## Phạm vi dự án

Đây là sản phẩm phục vụ học tập và minh họa Agentic AI. Danh sách khóa học chỉ mang tính tham khảo; người dùng nên mở URL chính thức của MIT OCW để kiểm tra đề cương và tài liệu trước khi bắt đầu.
