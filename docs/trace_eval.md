# 📊 Báo cáo trace — Trợ lý tư vấn khóa MIT OpenCourseWare

## Agentic Fit

| Tiêu chí | Điểm | Lý do |
| --- | :---: | --- |
| Multi-step reasoning | 4/5 | Agent cần kết hợp mục tiêu học và sở thích trong hồ sơ demo. |
| Tool interaction | 5/5 | Danh mục khóa học phải lấy từ MIT Learn API thay vì LLM tự bịa. |
| Dynamic decision | 4/5 | Đề xuất thay đổi theo mục tiêu và nội dung API trả về. |
| Long horizon | 3/5 | Một lượt tư vấn thường gồm 2–3 bước. |
| **Tổng** | **16/20** | Phù hợp dùng ReAct Agent. |

## Nguồn dữ liệu và phạm vi

- `search_courses` và `recommend_courses` gọi `GET https://api.learn.mit.edu/api/v1/courses/?platform=ocw`.
- Mỗi kết quả dùng các trường `id`, `title`, `description`, `topics`, `departments`, `runs` và `url`.
- `config/student_profiles.json` chỉ là hồ sơ sở thích giả lập; không chứa dữ liệu sinh viên thật.
- MIT OCW là tài nguyên tự học miễn phí. Agent không nói rằng người dùng đã đăng ký,
  nhận tín chỉ hay nhận chứng chỉ.

## Trace tiêu biểu — Test #3

**Câu hỏi:** `Tôi là demo_001, muốn tự học Data Science. Hãy gợi ý khóa MIT OpenCourseWare phù hợp.`

1. Agent gọi `get_student_profile("demo_001")` để lấy sở thích demo.
2. Agent gọi `recommend_courses(student_id="demo_001", goal="Data Science")`.
3. Tool gửi HTTP GET đến MIT Learn API với `platform=ocw`, map dữ liệu course và trả các URL phù hợp.
4. Agent trả lời gợi ý tự học, yêu cầu người dùng mở URL để xem đề cương/tài liệu.

## Trace edge case — Test #5

`get_student_profile("student_404")` trả lỗi an toàn. Agent trả fallback lịch sự và không lặp vô hạn. `MAX_ITERATIONS = 3` vẫn là phanh dự phòng cho mọi Action không kết thúc.
