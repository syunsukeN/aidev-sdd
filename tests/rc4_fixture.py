from __future__ import annotations

import re
from pathlib import Path


def complete_generated_spec(path: Path) -> None:
    """`aidev change`の未確定テンプレートを、検査可能なテスト用Specへする。"""
    original = path.read_text(encoding="utf-8")
    feature_id = _metadata(original, "id")
    title = _metadata(original, "title")
    basis = _metadata(original, "specification_basis")
    suffix = feature_id.removeprefix("FEATURE-")
    frontmatter_end = original.find("\n---\n", 4)
    frontmatter = original[: frontmatter_end + len("\n---\n")]
    path.write_text(
        frontmatter
        + f"""

# Feature Change: {title}

## Background

利用者が対象機能を安全に利用できるようにする。

## Objective

対象機能の期待挙動を外部から検証可能にする。

## Specification Basis

- basis: `{basis}`
- rationale: READMEと現在の実装・テストを比較し、期待挙動の判断を補った。
- sources: README.md、src/feature.py、tests/feature_test.py

## Observed Behavior

- behavior: 現在は対象条件でも状態が変化しない。
- evidence: src/feature.py:10

## Expected Behavior

- 対象条件を満たすと、利用者が確認できる状態へ遷移する。

## Evidence Classification

### Facts

- fact: 現在の実装には状態遷移がない。
- evidence: tests/feature_test.py:1

### Decisions

- project-ownerは対象条件で状態遷移させると決定した。

### Assumptions

- 残る仮定はなく、対象条件はACで固定されている。

## Specification Loop

| iteration | trigger | findings | answer_impact | re_investigation_required | re_investigation_scope | new_evidence | result |
|---|---|---|---|---|---|---|---|
| 1 | human_answer | 対象条件の認識は初回調査と一致した | none | no | not_required | not_required | 回答は調査済み範囲を変更しないため再調査は不要 |

## Scope

- 対象条件での状態遷移と、その外部表示。

## Out of Scope

- 対象外条件の挙動変更。

## Open Questions

| question | classification | decision_maker | resolution |
|---|---|---|---|

## Requirements

### REQ-F{suffix}-01

対象条件で状態を変更する。

## Acceptance Criteria

### AC-F{suffix}-01

対象条件を与えると、変更後の状態を外部から確認できる。

## Verification Strategy

| AC ID | method | evidence | rationale |
|---|---|---|---|
| AC-F{suffix}-01 | automated acceptance test | tests/feature_test.py | 状態遷移は決定的で自動実行できる |

## Risk Summary

- 誤った状態遷移を防ぐため、対象条件と対象外条件をテストする。
""",
        encoding="utf-8",
    )


def _metadata(text: str, key: str) -> str:
    match = re.search(rf"(?m)^{re.escape(key)}:\s*(.+?)\s*$", text)
    if not match:
        raise AssertionError(f"missing metadata: {key}")
    return match.group(1).strip("\"'")
