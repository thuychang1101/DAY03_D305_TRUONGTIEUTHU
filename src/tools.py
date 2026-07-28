"""Tools cho Trợ lý tư vấn khóa học trực tuyến MIT OpenCourseWare."""

import json
import re
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
MIT_LEARN_COURSES_URL = "https://api.learn.mit.edu/api/v1/courses/"
API_TIMEOUT_SECONDS = 15
CACHE_TTL_SECONDS = 300
_course_cache: tuple[float, list[dict[str, Any]]] | None = None

GOAL_EXPANSIONS = {
    "data science": [
        "data science",
        "machine learning",
        "statistics",
        "data analysis",
        "data mining",
        "analytics",
        "artificial intelligence",
        "python",
    ],
    "ai": [
        "ai",
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "neural network",
        "natural language processing",
        "computer vision",
    ],
    "dữ liệu": ["data", "data science", "analytics", "statistics"],
    "lập trình": ["programming", "coding", "software", "python"],
}


def _load_json(filename: str) -> list[dict[str, Any]]:
    """Đọc dữ liệu hồ sơ demo; không để lỗi file làm app crash."""
    try:
        with (CONFIG_DIR / filename).open(encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _normalize(value: str) -> str:
    return value.strip().casefold()


def _contains_term(text: str, term: str) -> bool:
    """Khớp theo ranh giới từ để ``AI`` không khớp nhầm ``challenges``."""
    return bool(re.search(rf"(?<!\w){re.escape(_normalize(term))}(?!\w)", _normalize(text)))


def _expanded_terms(phrases: list[str]) -> set[str]:
    terms: set[str] = set()
    for phrase in phrases:
        normalized = _normalize(phrase)
        if not normalized:
            continue
        terms.add(normalized)
        terms.update(GOAL_EXPANSIONS.get(normalized, []))
        for word in normalized.split():
            if len(word) > 1:
                terms.add(word)
    return terms


def _relevance_score(
    course: dict[str, Any],
    primary_phrase: str,
    related_phrases: list[str] | None = None,
    prefer_undergraduate: bool = False,
) -> int:
    """Chấm điểm title/topic cao hơn mô tả để tránh kết quả chỉ liên quan rất xa."""
    title = course["title"]
    topics = " ".join(course["topics"])
    departments = " ".join(course["departments"])
    description = course["description"]
    primary = _normalize(primary_phrase)
    terms = _expanded_terms([primary_phrase, *(related_phrases or [])])

    score = 0
    if _contains_term(title, primary):
        score += 40
    if _contains_term(topics, primary):
        score += 24
    for term in terms:
        if _contains_term(title, term):
            score += 12
        if _contains_term(topics, term):
            score += 7
        if _contains_term(departments, term):
            score += 4
        if _contains_term(description, term):
            score += 1
    if prefer_undergraduate and "Undergraduate" in course["level"]:
        score += 6
    return score


def _fetch_ocw_courses() -> tuple[list[dict[str, Any]] | None, str | None]:
    """Lấy catalogue MIT OCW từ MIT Learn và cache trong năm phút."""
    global _course_cache
    if _course_cache and time.monotonic() - _course_cache[0] < CACHE_TTL_SECONDS:
        return _course_cache[1], None

    query = urlencode({"platform": "ocw", "limit": 100})
    request = Request(
        f"{MIT_LEARN_COURSES_URL}?{query}",
        headers={"Accept": "application/json", "User-Agent": "Day03-CourseAdvisor/1.0"},
    )
    try:
        with urlopen(request, timeout=API_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        return None, f"Không thể lấy catalogue MIT Learn: {error}"

    results = payload.get("results")
    if not isinstance(results, list):
        return None, "MIT Learn API không trả về trường results hợp lệ."

    courses = [_map_course(course) for course in results if isinstance(course, dict)]
    _course_cache = (time.monotonic(), courses)
    return courses, None


def _map_course(course: dict[str, Any]) -> dict[str, Any]:
    runs = course.get("runs") or []
    run = runs[0] if isinstance(runs, list) and runs and isinstance(runs[0], dict) else {}
    topics = [item.get("name", "") for item in course.get("topics", []) if isinstance(item, dict)]
    departments = [item.get("name", "") for item in course.get("departments", []) if isinstance(item, dict)]
    levels = [item.get("name", "") for item in run.get("level", []) if isinstance(item, dict)]
    return {
        "id": course.get("id"),
        "title": course.get("title") or run.get("title") or "Untitled course",
        "description": course.get("description") or run.get("description") or "",
        "topics": topics,
        "departments": departments,
        "level": levels,
        "url": course.get("url") or run.get("url") or "",
        "platform": (course.get("platform") or {}).get("name", "MIT OpenCourseWare"),
        "free": course.get("free", True),
    }


def search_courses(keyword: str) -> dict[str, Any]:
    """Tìm khóa MIT OCW theo title, mô tả, topic hoặc department qua MIT Learn API."""
    if not isinstance(keyword, str) or not keyword.strip():
        return {"ok": False, "error": "keyword phải là chuỗi không rỗng."}
    courses, error = _fetch_ocw_courses()
    if error:
        return {"ok": False, "error": error}

    matches: list[tuple[int, str, dict[str, Any]]] = []
    for course in courses or []:
        score = _relevance_score(course, keyword)
        if score:
            matches.append((score, course["title"], course))

    ranked_courses = [
        course for _, _, course in sorted(matches, key=lambda item: (-item[0], item[1]))
    ]

    return {
        "ok": True,
        "source": MIT_LEARN_COURSES_URL,
        "platform": "ocw",
        "keyword": keyword,
        "count": len(ranked_courses),
        "courses": ranked_courses[:5],
        "note": "MIT OCW là tài nguyên học tự do; endpoint này không xác nhận đăng ký, tín chỉ hay chứng chỉ.",
    }


def get_student_profile(student_id: str) -> dict[str, Any]:
    """Lấy hồ sơ sở thích demo; không dùng dữ liệu sinh viên thật."""
    if not isinstance(student_id, str) or not student_id.strip():
        return {"ok": False, "error": "student_id phải là chuỗi không rỗng."}
    for profile in _load_json("student_profiles.json"):
        if _normalize(profile.get("student_id", "")) == _normalize(student_id):
            return {"ok": True, "profile": profile}
    return {"ok": False, "error": f"Không tìm thấy hồ sơ demo '{student_id}'."}


def recommend_courses(student_id: str, goal: str) -> dict[str, Any]:
    """Đề xuất tối đa ba khóa MIT OCW theo mục tiêu và sở thích của hồ sơ demo."""
    profile_result = get_student_profile(student_id)
    if not profile_result["ok"]:
        return profile_result
    if not isinstance(goal, str) or not goal.strip():
        return {"ok": False, "error": "goal phải là chuỗi không rỗng."}

    courses, error = _fetch_ocw_courses()
    if error:
        return {"ok": False, "error": error}

    profile = profile_result["profile"]
    interests = [str(item) for item in profile.get("interests", [])]
    prefer_undergraduate = int(profile.get("year", 1)) <= 2
    ranked: list[tuple[int, str, dict[str, Any]]] = []
    for course in courses or []:
        score = _relevance_score(
            course,
            goal,
            related_phrases=interests,
            prefer_undergraduate=prefer_undergraduate,
        )
        if score:
            ranked.append((score, course["title"], course))

    recommendations = [course for _, _, course in sorted(ranked, key=lambda item: (-item[0], item[1]))[:3]]
    return {
        "ok": True,
        "source": MIT_LEARN_COURSES_URL,
        "student_id": profile["student_id"],
        "goal": goal,
        "courses": recommendations,
        "note": "Đây là gợi ý tự học từ MIT OCW. Hãy mở URL khóa học để xem đề cương và tài liệu trước khi bắt đầu.",
    }


AVAILABLE_TOOLS = {
    "search_courses": search_courses,
    "get_student_profile": get_student_profile,
    "recommend_courses": recommend_courses,
}
