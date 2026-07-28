# Nguồn dữ liệu

- MIT Learn Course API: https://api.learn.mit.edu/api/v1/courses/?platform=ocw
  - Nguồn catalogue động duy nhất cho `search_courses` và `recommend_courses`.
  - App gọi GET với `platform=ocw`, `limit=100`, rồi cache kết quả trong 5 phút.
- MIT OpenCourseWare: https://ocw.mit.edu/pages/get-started/
  - OCW là tài nguyên học tự do; không có đăng ký, tín chỉ hoặc chứng chỉ qua catalogue này.
- `config/student_profiles.json` là dữ liệu giả lập dành cho Lab 3, không mô tả sinh viên thật.
