def build_progress(saved: dict | None, total_pages: int) -> dict:
    saved = saved or {}
    current_page = saved.get("current_page", 0)
    return {
        "current_page": current_page,
        "total_pages": total_pages,
        "progress_percentage": round(current_page / total_pages * 100, 1) if total_pages else 0,
        "last_read": saved.get("last_read"),
    }


def get_section_completion(sections: list, current_page: int, total_pages: int) -> list:
    """A section is complete once the reader reaches the page where the next one starts.

    The last section is complete on the last page.
    """
    ends = [section["start_page"] for section in sections[1:]] + [total_pages]
    return [
        {
            "name": section["name"],
            "start_page": section["start_page"],
            "is_completed": total_pages > 0 and current_page >= end,
        }
        for section, end in zip(sections, ends)
    ]
