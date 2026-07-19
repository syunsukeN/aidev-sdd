"""AIDev SDD schema version 2（RC4.1）の共有Spec検査。"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path


REQ_HEADING_RE = re.compile(r"^###\s+(REQ-[A-Z0-9]+(?:-[A-Z0-9]+)+)\b", re.MULTILINE)
AC_HEADING_RE = re.compile(r"^###\s+(AC-[A-Z0-9]+(?:-[A-Z0-9]+)+)\b", re.MULTILINE)
ALLOWED_BASES = {"existing", "hybrid", "reconstructed"}
ALLOWED_STATES = {"discovery", "ready_for_approval", "approved"}
REQUIRED_SECTIONS = (
    "Background",
    "Objective",
    "Specification Basis",
    "Observed Behavior",
    "Expected Behavior",
    "Evidence Classification",
    "Specification Loop",
    "Scope",
    "Out of Scope",
    "Open Questions",
    "Requirements",
    "Acceptance Criteria",
    "Verification Strategy",
    "Risk Summary",
)
REVISION_EXCLUDED_KEYS = {"status", "approved_by", "approved_at", "approved_revision"}
SECTION_PLACEHOLDERS = {
    "Specification Basis": (
        "調査結果を記録する",
        "specification_sourcesを参照する",
        "調査して確定した選択理由へ置き換える",
    ),
    "Observed Behavior": (
        "未調査",
        "確認済みの事実と証拠へ置き換える",
    ),
    "Evidence Classification": (
        "初回調査で確認した事実を記録する",
        "確認した事実を記録する",
        "人間の判断と理由を記録する",
        "未確認の仮定、影響、解消方法を記録する",
    ),
    "Specification Loop": ("pending", "初回調査結果", "質問と暫定差分"),
    "Out of Scope": ("明示的に合意していない挙動",),
    "Verification Strategy": (
        "replace-with-",
        "automated or verification record",
        "自動化可能性を先に評価する",
    ),
}


def frontmatter_bounds(text: str) -> tuple[int, int] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    return (4, end) if end != -1 else None


def frontmatter(text: str) -> dict[str, str]:
    bounds = frontmatter_bounds(text)
    if bounds is None:
        return {}
    start, end = bounds
    result: dict[str, str] = {}
    for line in text[start:end].splitlines():
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*?)\s*$", line)
        if match:
            key, value = match.groups()
            result[key] = value.strip("\"'")
    return result


def metadata_value(metadata: dict[str, str], key: str) -> str | None:
    value = metadata.get(key)
    return None if value in (None, "", "null", "~") else value


def specification_revision(text: str) -> str:
    bounds = frontmatter_bounds(text)
    if bounds is None:
        return ""
    start, end = bounds
    stable_lines = []
    for line in text[start:end].splitlines():
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):", line)
        if match and match.group(1) in REVISION_EXCLUDED_KEYS:
            continue
        stable_lines.append(line.rstrip())
    stable = "\n".join(stable_lines) + text[end + len("\n---\n") :]
    return "sha256:" + hashlib.sha256(stable.encode("utf-8")).hexdigest()


def markdown_section(text: str, heading: str) -> str:
    match = re.search(
        rf"^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return match.group(1) if match else ""


def markdown_subsection(text: str, heading: str) -> str:
    match = re.search(
        rf"^###\s+{re.escape(heading)}\s*$\n(.*?)(?=^###\s+|^##\s+|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return match.group(1) if match else ""


def normalize_cell(value: str) -> str:
    return value.strip().strip("`").strip()


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def markdown_table(section: str) -> tuple[list[str], list[dict[str, str]]]:
    raw_rows: list[list[str]] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [normalize_cell(cell) for cell in stripped[1:-1].split("|")]
        raw_rows.append(cells)
    if len(raw_rows) < 2 or not is_separator_row(raw_rows[1]):
        return [], []
    headers = raw_rows[0]
    rows: list[dict[str, str]] = []
    for cells in raw_rows[2:]:
        if len(cells) != len(headers):
            continue
        rows.append(dict(zip(headers, cells)))
    return headers, rows


def concrete(value: str) -> bool:
    normalized = normalize_cell(value).lower()
    if not normalized:
        return False
    forbidden = (
        "pending",
        "replace-with-",
        "未調査",
    )
    return not any(fragment in normalized for fragment in forbidden)


def evidence_values(section: str) -> list[str]:
    values: list[str] = []
    for line in section.splitlines():
        match = re.match(r"^\s*(?:-\s*)?evidence:\s*(.+?)\s*$", line, re.IGNORECASE)
        if match:
            values.append(normalize_cell(match.group(1)))
    return values


def path_like(value: str) -> bool:
    normalized = normalize_cell(value)
    return "/" in normalized or bool(
        re.search(r"\.(?:py|ts|tsx|js|jsx|md|yml|yaml|json|txt)(?::\d+)?$", normalized)
    )


def field(row: dict[str, str], *aliases: str) -> str:
    lowered = {key.lower(): value for key, value in row.items()}
    for alias in aliases:
        if alias.lower() in lowered:
            return lowered[alias.lower()]
    return ""


def validate_placeholders(text: str) -> list[str]:
    errors: list[str] = []
    for section_name, placeholders in SECTION_PLACEHOLDERS.items():
        section = markdown_section(text, section_name)
        lowered = section.lower()
        found = [placeholder for placeholder in placeholders if placeholder.lower() in lowered]
        if found:
            errors.append(
                f"{section_name}に未解決placeholderがあります：{', '.join(found)}"
            )
    return errors


def validate_observed_and_facts(text: str, basis: str | None) -> list[str]:
    errors: list[str] = []
    observed = markdown_section(text, "Observed Behavior")
    observed_evidence = [value for value in evidence_values(observed) if concrete(value)]
    if not observed_evidence:
        errors.append("Observed Behaviorに具体的なevidence参照がありません")

    facts = markdown_subsection(markdown_section(text, "Evidence Classification"), "Facts")
    facts_evidence = [value for value in evidence_values(facts) if concrete(value)]
    if not facts_evidence:
        errors.append("Factsに具体的なevidence参照がありません")
    if basis == "reconstructed":
        evidence = observed_evidence + facts_evidence
        evidence_kinds = (
            "code",
            "src/",
            "test",
            "実行",
            "run:",
            "人間",
            "判断",
            "decision",
            "interview",
        )
        if not any(
            path_like(value) or any(kind in value.lower() for kind in evidence_kinds)
            for value in evidence
        ):
            errors.append("reconstructedにはコード、テスト、実行結果、または人間判断の調査証拠が必要です")
    return errors


def validate_specification_loop(text: str) -> list[str]:
    errors: list[str] = []
    section = markdown_section(text, "Specification Loop")
    headers, rows = markdown_table(section)
    required = {
        "iteration",
        "trigger",
        "findings",
        "answer_impact",
        "re_investigation_required",
        "re_investigation_scope",
        "new_evidence",
        "result",
    }
    if not required.issubset(set(headers)):
        missing = sorted(required - set(headers))
        errors.append(f"Specification Loopに列がありません：{', '.join(missing)}")
        return errors
    if not rows:
        errors.append("Specification Loopに調査行がありません")
        return errors

    combinations = {"none": "no", "localized": "yes", "material": "yes"}
    for index, row in enumerate(rows, start=1):
        impact = normalize_cell(row["answer_impact"]).lower()
        reinvestigation = normalize_cell(row["re_investigation_required"]).lower()
        prefix = f"Specification Loop {index}行目"
        if any("pending" in value.lower() for value in row.values()):
            errors.append(f"{prefix}にpendingが残っています")
        if impact not in combinations:
            errors.append(f"{prefix}のanswer_impactが不正です：{impact or '(空)'}")
            continue
        expected = combinations[impact]
        if reinvestigation != expected:
            errors.append(
                f"{prefix}はanswer_impact={impact}のためre_investigation_required={expected}が必要です"
            )
        if not concrete(row["findings"]):
            errors.append(f"{prefix}に具体的なfindingsがありません")
        if not concrete(row["result"]):
            errors.append(f"{prefix}に具体的なresultまたは理由がありません")
        scope = normalize_cell(row["re_investigation_scope"])
        evidence = normalize_cell(row["new_evidence"])
        if impact == "none":
            if scope.lower() != "not_required" or evidence.lower() != "not_required":
                errors.append(f"{prefix}の再調査不要欄はnot_requiredにしてください")
        else:
            if not concrete(scope) or scope.lower() == "not_required":
                errors.append(f"{prefix}に再調査範囲がありません")
            if not concrete(evidence) or evidence.lower() == "not_required":
                errors.append(f"{prefix}に新しい証拠がありません")
    return errors


def validate_open_questions(text: str) -> list[str]:
    errors: list[str] = []
    _, rows = markdown_table(markdown_section(text, "Open Questions"))
    for index, row in enumerate(rows, start=1):
        classification = normalize_cell(
            field(row, "classification", "分類")
        ).lower()
        resolution = field(row, "resolution", "解決内容")
        question = field(row, "question", "質問")
        if classification not in {"blocking", "non_blocking", "deferred"}:
            errors.append(f"Open Questions {index}行目のclassificationが不正です")
            continue
        if not concrete(question):
            errors.append(f"Open Questions {index}行目のquestionが具体的ではありません")
        if not concrete(resolution):
            if classification == "blocking":
                errors.append(f"Open Questions {index}行目に未解決のblocking質問があります")
            else:
                errors.append(f"Open Questions {index}行目に解決内容または先送り先がありません")
    return errors


def validate_verification_strategy(text: str) -> list[str]:
    errors: list[str] = []
    expected_acs = set(AC_HEADING_RE.findall(text))
    _, rows = markdown_table(markdown_section(text, "Verification Strategy"))
    covered: set[str] = set()
    for index, row in enumerate(rows, start=1):
        ac_id = normalize_cell(field(row, "AC ID", "ac_id"))
        method = normalize_cell(field(row, "method", "検証方法")).lower()
        evidence = normalize_cell(field(row, "evidence", "証拠の保存先"))
        rationale = normalize_cell(field(row, "rationale", "補足"))
        prefix = f"Verification Strategy {index}行目"
        if ac_id not in expected_acs:
            errors.append(f"{prefix}が不明なACを参照しています：{ac_id or '(空)'}")
        else:
            if ac_id in covered:
                errors.append(f"{prefix}でAC {ac_id}が重複しています")
            covered.add(ac_id)
        if not concrete(method):
            errors.append(f"{prefix}の検証方法が具体的ではありません")
        if not concrete(evidence) or not path_like(evidence):
            errors.append(f"{prefix}に具体的なテストまたはVerification Recordのパスがありません")
        manual = any(token in method for token in ("manual", "手動", "verification record"))
        automated = any(
            token in method
            for token in ("automated", "自動", "acceptance", "integration", "contract")
        )
        if manual and automated:
            errors.append(f"{prefix}の検証方法は自動または手動の一方を選んでください")
        elif manual:
            if not evidence.startswith(".aidev/verification/"):
                errors.append(f"{prefix}の手動確認は.aidev/verification/配下を参照してください")
            if not concrete(rationale):
                errors.append(f"{prefix}に自動化しない理由がありません")
        elif not automated:
            errors.append(f"{prefix}の検証方法を自動テストまたはVerification Recordとして明示してください")
        elif evidence.startswith(".aidev/verification/"):
            errors.append(f"{prefix}の自動テストにはテストファイルのパスが必要です")
    missing = sorted(expected_acs - covered)
    if missing:
        errors.append(f"Verification Strategyから参照されていないAC：{', '.join(missing)}")
    return errors


def existing_specification_sources(root: Path, sources: list[str]) -> list[str]:
    return [source for source in sources if (root / source).exists()]


def valid_timestamp(value: str) -> bool:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def validate_spec(
    text: str,
    *,
    root: Path,
    decision_makers: set[str],
    specification_sources: list[str],
) -> list[str]:
    errors: list[str] = []
    metadata = frontmatter(text)
    if not metadata:
        return ["frontmatterがありません、または壊れています"]

    if metadata_value(metadata, "schema_version") != "2":
        errors.append("schema_versionは2である必要があります")
    if not metadata_value(metadata, "id"):
        errors.append("idがありません")
    if not metadata_value(metadata, "title"):
        errors.append("titleがありません")
    for key in ("approved_by", "approved_at", "approved_revision"):
        if key not in metadata:
            errors.append(f"frontmatterに{key}がありません")
    state = metadata_value(metadata, "status")
    if state not in ALLOWED_STATES:
        errors.append("statusがschema version 2の状態ではありません")
    basis = metadata_value(metadata, "specification_basis")
    if basis not in ALLOWED_BASES:
        errors.append("specification_basisが不正です")

    headings = re.findall(r"^##\s+(.+?)\s*$", text, re.MULTILINE)
    for section in REQUIRED_SECTIONS:
        if headings.count(section) != 1:
            errors.append(f"{section}セクションは1つ必要です")
    if "Decisions" in headings:
        errors.append("重複するDecisionsセクションをEvidence Classificationへ統合してください")
    if not REQ_HEADING_RE.search(text):
        errors.append("Requirement見出しがありません")
    if not AC_HEADING_RE.search(text):
        errors.append("Acceptance Criteria見出しがありません")

    if basis in {"existing", "hybrid"}:
        if not specification_sources:
            errors.append("existingまたはhybridにはProject Profileのspecification_sourcesが必要です")
        elif not existing_specification_sources(root, specification_sources):
            errors.append("existingまたはhybridには実在するspecification_sourcesが1つ以上必要です")
    if not decision_makers:
        errors.append("Project Profileにdecision_makersがありません")

    errors.extend(validate_placeholders(text))
    errors.extend(validate_observed_and_facts(text, basis))
    errors.extend(validate_specification_loop(text))
    errors.extend(validate_open_questions(text))
    errors.extend(validate_verification_strategy(text))

    if state == "approved":
        approved_by = metadata_value(metadata, "approved_by")
        approved_at = metadata_value(metadata, "approved_at")
        approved_revision = metadata_value(metadata, "approved_revision")
        if not approved_by:
            errors.append("approved_byがありません")
        elif approved_by not in decision_makers:
            errors.append(f"approved_by {approved_by}はProject Profileの判断者ではありません")
        if not approved_at:
            errors.append("approved_atがありません")
        elif not valid_timestamp(approved_at):
            errors.append("approved_atはタイムゾーン付きISO 8601である必要があります")
        if not approved_revision:
            errors.append("approved_revisionがありません")
        elif approved_revision != specification_revision(text):
            errors.append("approved_revisionが現在のSpec内容と一致しません")
    return errors
