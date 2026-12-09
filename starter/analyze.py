import json
from collections import defaultdict
from dataclasses import dataclass


class SplitError(ValueError):
    pass


@dataclass
class Cluster:
    key: str
    task_ids: list[str]
    evidence: list[dict]
    hypothesis: str = ""
    split: str = "dev"


def load_dev_trace(path: str) -> list[dict]:
    """Đọc tệp UTF-8 JSONL tại path, trả danh sách object theo thứ tự tệp.

    Bỏ dòng trắng, tệp rỗng cho danh sách rỗng. Một dòng thiếu split hoặc
    có split khác dev làm hỏng cả lượt đọc và gây SplitError. Tệp thiếu gây
    OSError, JSON lỗi gây ValueError. Ví dụ 2 dòng dev và 1 dòng trắng cho 2 row.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Tác vụ và trace.
    """
    with open(path, encoding="utf-8") as trace:
        rows = [json.loads(line) for line in trace if line.strip()]
    for row in rows:
        _check_dev(row)
    return rows


def cluster_failures(rows: list[dict], min_size: int = 3) -> list[Cluster]:
    """Nhận trace dev và kích thước cụm tối thiểu, trả các Cluster tất định.

    Cụm dùng khóa family:tag đầu tiên, chỉ gồm tác vụ trượt, tính task_id
    duy nhất. Evidence lưu tối thiểu 2 event test_result thật dưới dạng
    {task_id, split, event}. hypothesis ban đầu rỗng. Loại cụm nhỏ hoặc
    thiếu evidence. Từ chối split khác dev bằng SplitError và min_size < 1
    bằng ValueError. Ví dụ 3 tác vụ cùng họ và tag đủ evidence tạo 1 cụm
    với min_size=3, còn 2 tác vụ tạo 0 cụm.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Hàm học viên.
    """
    if min_size < 1:
        raise ValueError("min_size ph?i l?n h?n 0")
    tasks = defaultdict(set)
    evidence = defaultdict(list)
    for row in rows:
        _check_dev(row)
        if row["passed"] or not row["failed_tags"]:
            continue
        key = f'{row["family"]}:{row["failed_tags"][0]}'
        task_id = row["task_id"]
        tasks[key].add(task_id)
        for event in row["events"]:
            if event.get("type") == "test_result":
                item = {"task_id": task_id, "split": "dev", "event": event}
                if item not in evidence[key]:
                    evidence[key].append(item)
    return [
        Cluster(key, sorted(tasks[key]), evidence[key])
        for key in sorted(tasks)
        if len(tasks[key]) >= min_size and len(evidence[key]) >= 2
    ]


def _check_dev(row: dict) -> None:
    if not isinstance(row, dict) or row.get("split") != "dev":
        raise SplitError("Ch? ch?p nh?n trace dev")
