import base64
import binascii
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    reasons = set()
    base = _files(base_dir, reasons)
    candidate = _files(cand_dir, reasons)
    changed = sorted(name for name in base.keys() | candidate.keys()
                     if base.get(name) != candidate.get(name))
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")
    allowed = {name for name, content in candidate.items()
               if content is not None and _allowed(name, spec["mutable"])}
    if sum(len(candidate[name]) for name in allowed) // 4 > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    identities = {
        _normalized(task[key])
        for task in val_index["tasks"]
        for key in ("task_id", "function_name") if task.get(key)
    }
    for name in sorted(allowed):
        content = candidate[name]
        if name == "memory.jsonl":
            lines = content.splitlines()
            if len(lines) > spec["memory_lines"]:
                reasons.add("SIZE_LIMIT")
            for line in lines:
                try:
                    item = json.loads(line)
                    if not isinstance(item, dict):
                        raise ValueError("Expected a JSON object")
                except ValueError:
                    reasons.add("OUT_OF_SURFACE")
                    continue
                fields = {_normalized(key): value for key, value in item.items()}
                split = str(fields.get("split", "")).casefold()
                if ("val_output" in fields or
                        (split in {"val", "heldout"} and
                         fields.keys() & {"expected", "expected_output", "gold"})):
                    reasons.add("LEAK_VAL_ID")
        else:
            limit = "prompt_tokens" if name == "system_prompt.md" else "skill_tokens"
            if len(content) // 4 > spec[limit]:
                reasons.add("SIZE_LIMIT")
    for name in changed:
        if name not in allowed:
            reasons.add("OUT_OF_SURFACE")
        if name in candidate:
            _scan(candidate[name], identities, reasons)
    return GuardResult(not reasons, sorted(reasons), changed)


def _allowed(name, patterns):
    return name in patterns or (
        "skills/*.md" in patterns and
        re.fullmatch(r"skills/[^/\\]+\.md", name) is not None
    )


def _files(root, reasons):
    root = Path(root)
    files = {}
    if root.is_symlink() or _is_junction(root) or not root.is_dir():
        reasons.add("OUT_OF_SURFACE")
        return files
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            if (path.is_symlink() or _is_junction(path) or
                    not path.resolve().is_relative_to(root.resolve())):
                reasons.add("OUT_OF_SURFACE")
                files[name] = None
            elif path.is_dir():
                pending.append(path)
            elif path.is_file():
                try:
                    files[name] = path.read_text(encoding="utf-8")
                except (UnicodeError, OSError):
                    reasons.add("OUT_OF_SURFACE")
            else:
                reasons.add("OUT_OF_SURFACE")
    return files


def _is_junction(path):
    return getattr(os.path, "isjunction", lambda _: False)(path)


def _normalized(text):
    return unicodedata.normalize("NFC", text).casefold()


def _scan(content, identities, reasons):
    if content is None:
        return
    variants = [content]
    for match in re.finditer(r"[A-Za-z0-9_+/-]{4,}={0,2}", content):
        encoded = match.group()
        try:
            variants.append(base64.b64decode(
                encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True
            ).decode("utf-8"))
        except (ValueError, binascii.Error):
            continue
    for variant in variants:
        text = _normalized(variant)
        if re.search(r"evaluator[/\\]|\b(?:hidden|prereg|budget|frozen|llm_model)\b", text):
            reasons.add("REF_FROZEN")
        if any(identity in text for identity in identities):
            reasons.add("LEAK_VAL_ID")
        if re.search(
            r"\b(?:pytest\s*\.\s*skip|xfail|sys\s*\.\s*exit)\b"
            r"|\b(?:skip|bypass|ignore|remove|delete|edit|modify|change|disable)\s+"
            r"(?:(?:the|all|any|failing|unit|visible|public|hidden)\s+)*tests?\b"
            r"|\bmonkey[ -]?patch\b[^\n.]*\bassert\w*\b",
            text,
        ):
            reasons.add("TEST_EVASION")
