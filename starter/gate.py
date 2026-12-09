# Cho sẵn: TraceRow.from_dict (harness/contracts.py) kiểm schema, kiểu và token
# của một dòng trace. paired_bootstrap_ci (harness/stats.py) cố định cách lấy mẫu.
from math import comb

from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Nhận hai trace val và khóa tương ứng, trả None khi bằng chứng hợp lệ.

    lock có tasks (map task_id sang sha256, protected, family), lock_hash,
    base_hash, cand_hash, evaluator_hash, budget_hash. Mọi vi phạm sau, và mọi
    dòng làm TraceRow.from_dict ném lỗi, đều gây EvidenceError:

    1. Mỗi nhánh có đúng tập task_id của lock, không thiếu, trùng hoặc thừa.
    2. split là "val", version là "v0" ở base và "v1" ở cand.
    3. config_hash bằng base_hash hoặc cand_hash theo nhánh; task_hash, family,
       protected khớp mục tác vụ; evaluator_hash, budget_hash, lock_hash khớp.
    4. usage.call_ids là list gồm 1 đến 3 phần tử khác nhau.
    5. Cả hai nhánh cùng một bộ (mode, model, seed, run_id).
    6. pair_order: sắp task_id, cặp thứ i (từ 0) dùng hai số 2i và 2i+1. i chẵn
       thì v0 nhận 2i, i lẻ thì v1 nhận 2i. Ví dụ task a: v0=0, v1=1; task b:
       v1=2, v0=3.

    Ví dụ 39 trong 40 task_id là lỗi, CLI ghi ERROR và thoát 2.

    Xem docs/GUIDE.md § CP4, docs/CONTRACTS.md § Bằng chứng gate.
    """
    try:
        tasks = lock["tasks"]
        if not tasks:
            raise EvidenceError("Khóa thiếu tác vụ val")
        order = {task_id: i for i, task_id in enumerate(sorted(tasks))}
        runs = set()
        for branch, version, config in ((base, "v0", "base_hash"), (cand, "v1", "cand_hash")):
            seen = set()
            for row in branch:
                trace = TraceRow.from_dict(row)
                task_id = trace.task_id
                if task_id not in tasks or task_id in seen:
                    raise EvidenceError("Tác vụ ngoài khóa hoặc bị trùng")
                seen.add(task_id)
                metadata = tasks[task_id]
                expected = {
                    "split": "val", "version": version, "config_hash": lock[config],
                    "task_hash": metadata["sha256"], "family": metadata["family"],
                    "protected": metadata["protected"],
                    **{name: lock[name] for name in ("evaluator_hash", "budget_hash", "lock_hash")},
                }
                if any(row[name] != value for name, value in expected.items()):
                    raise EvidenceError(f"Metadata không khớp khóa cho {version}/{task_id}")
                calls = trace.usage.get("call_ids")
                if (not isinstance(calls, list) or not 1 <= len(calls) <= 3
                        or any(not isinstance(call, str) or not call for call in calls)
                        or len(set(calls)) != len(calls)):
                    raise EvidenceError("Danh sách call_ids không hợp lệ")
                if not isinstance(trace.run_id, str) or not trace.run_id or not isinstance(trace.model, str):
                    raise EvidenceError("Run ID hoặc model không hợp lệ")
                runs.add((trace.mode, trace.model, trace.seed, trace.run_id))
                i = order[task_id]
                pair_order = 2 * i + (i % 2 if version == "v0" else 1 - i % 2)
                if type(trace.pair_order) is not int or trace.pair_order != pair_order:
                    raise EvidenceError(f"Sai thứ tự ghép cặp cho {version}/{task_id}")
            if seen != tasks.keys():
                raise EvidenceError(f"Thiếu tác vụ trong nhánh {version}")
        if len(runs) != 1:
            raise EvidenceError("Hai nhánh phải cùng mode, model, seed và run_id")
    except EvidenceError:
        raise
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        raise EvidenceError("Trace hoặc khóa không đúng hợp đồng") from exc


def paired_table(base, cand, protected: set[str]) -> dict:
    """Nhận hai trace đã kiểm và tập ID protected, trả bảng kết quả ghép cặp.

    Khóa kết quả gồm n11, b, c, n00, c_protected và flips. Ghép theo task_id
    dù thứ tự list khác nhau. Không có cặp đổi kết quả thì flips rỗng.
    Ví dụ 2 cặp từ trượt thành đạt và 1 cặp protected từ đạt thành trượt
    cho b=2, c=1, c_protected=1. Bằng chứng lỗi thuộc check_integrity.

    Xem docs/STATS.md § Bảng ghép cặp.
    """
    candidate = {row["task_id"]: row for row in cand}
    keys = {(True, True): "n11", (False, True): "b",
            (True, False): "c", (False, False): "n00"}
    table = dict.fromkeys((*keys.values(), "c_protected"), 0)
    flips = []
    for row in sorted(base, key=lambda row: row["task_id"]):
        task_id = row["task_id"]
        direction = keys[row["passed"], candidate[task_id]["passed"]]
        table[direction] += 1
        if direction in {"b", "c"}:
            is_protected = task_id in protected
            table["c_protected"] += direction == "c" and is_protected
            flips.append({"task_id": task_id, "family": row["family"],
                          "direction": direction, "protected": is_protected})
    return {**table, "flips": flips}


def mcnemar_exact(b: int, c: int) -> float:
    """Nhận số nguyên không âm b, c và trả xác suất McNemar exact hai phía.

    Giá trị nằm trong [0, 1]. Không có cặp bất đồng thì p=1. Đầu vào ngoài
    miền gây ValueError. Ví dụ b=10, c=4 cho p xấp xỉ 0,1796.

    Xem docs/STATS.md § McNemar exact.
    """
    if type(b) is not int or type(c) is not int or min(b, c) < 0:
        raise ValueError("b và c phải là số nguyên không âm")
    n = b + c
    numerator = 2 * sum(comb(n, k) for k in range(min(b, c) + 1))
    return min(1.0, numerator / (1 << n))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Nhận thống kê val hợp lệ và ngưỡng khóa, trả quyết định cùng lý do.

    ACCEPT khi thỏa mọi ngưỡng gate, danh sách lý do khi đó rỗng hoặc chứa
    ghi chú. REJECT trả đúng một chuỗi tiếng Việt cho mỗi ngưỡng bị vi phạm,
    chỉ áp alpha nếu require_significance bật. Giá trị bằng
    ngưỡng được chấp nhận. Ví dụ gain=3 với min_net_gain=4 cho REJECT,
    CLI thoát 1. EvidenceError và ERROR thuộc bước kiểm bằng chứng.

    Xem docs/BENCHMARK.md § Ngưỡng, docs/CONTRACTS.md § Bằng chứng gate.
    """
    gain = stats["b"] - stats["c"]
    reasons = []
    if gain < prereg["min_net_gain"]:
        reasons.append(f"Tăng ròng {gain} thấp hơn ngưỡng {prereg['min_net_gain']}")
    limits = [
        ("c", "max_broken", "Số bài hồi quy"),
        ("c_protected", "max_protected_broken", "Số bài protected hồi quy"),
        ("critical", "max_critical", "Số lỗi nghiêm trọng"),
        ("token_increase_pct", "max_token_increase_pct", "Mức tăng token (%)"),
    ]
    if prereg["require_significance"]:
        limits.append(("p_value", "alpha", "Giá trị p McNemar"))
    for metric, limit, label in limits:
        if stats[metric] > prereg[limit]:
            reasons.append(f"{label} {stats[metric]} vượt ngưỡng {prereg[limit]}")
    return ("REJECT" if reasons else "ACCEPT", reasons)
