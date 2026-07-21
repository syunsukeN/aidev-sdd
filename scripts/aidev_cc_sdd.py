"""cc-sddの単一SpecをAIDevのChange Controlへ接続するアダプター。"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


ARTIFACT_NAMES = ("requirements.md", "design.md", "tasks.md")
ALLOWED_BASES = {"existing", "hybrid", "reconstructed"}
SPEC_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
REQUIREMENT_HEADING_RE = re.compile(
    r"^###\s+(?:(?:Requirement|要件)\s*)?(\d+)\b.*$", re.MULTILINE | re.IGNORECASE
)
AC_HEADING_RE = re.compile(
    r"^####\s+(?:Acceptance Criteria|受け入れ条件|受入条件|受け入れ基準|受入基準)\s*$",
    re.MULTILINE | re.IGNORECASE,
)
NUMBERED_ITEM_RE = re.compile(r"^\s*(\d+)\.\s+(.+?)\s*$", re.MULTILINE)
TASK_RE = re.compile(r"^\s*-\s+\[([ xX-])\](\*)?\s+(.+?)\s*$", re.MULTILINE)
TASK_REVISION_RE = re.compile(r"^(\s*-\s+)\[[ xX-]\](\*?\s+)", re.MULTILINE)
TASK_REQUIREMENTS_RE = re.compile(
    r"_(?:Requirements|要件)\s*:\s*([^_]+)_", re.IGNORECASE
)
PLACEHOLDERS = (
    "{{",
    "[event]",
    "[system]",
    "[response/action]",
    "[trigger]",
    "[precondition]",
    "[feature is included]",
)


class CCSDDError(RuntimeError):
    """利用者がcc-sdd成果物またはChange Control記録を修正できるエラー。"""


@dataclass(frozen=True)
class AcceptanceCriterion:
    id: str
    text: str


@dataclass(frozen=True)
class CCSDDSpec:
    name: str
    directory: Path
    artifacts: dict[str, str]
    requirement_ids: tuple[str, ...]
    acceptance_criteria: tuple[AcceptanceCriterion, ...]


@dataclass(frozen=True)
class VerificationRecord:
    path: Path
    criteria: tuple[str, ...]
    evidence: tuple[str, ...]
    metadata: dict[str, object]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_spec_name(name: str) -> None:
    if not SPEC_NAME_RE.fullmatch(name) or name in {".", ".."}:
        raise CCSDDError(
            "cc-sdd Spec名は英数字で始まる単一のファイル名にしてください"
        )


def cc_sdd_specs_directory(root: Path, configured: str = ".kiro/specs") -> Path:
    return root / configured


def spec_directory(root: Path, name: str, configured: str = ".kiro/specs") -> Path:
    ensure_spec_name(name)
    return cc_sdd_specs_directory(root, configured) / name


def control_path(
    root: Path, name: str, configured: str = ".aidev/change-control"
) -> Path:
    ensure_spec_name(name)
    return root / configured / name / "approval.json"


def provenance_path(
    root: Path, name: str, configured: str = ".aidev/change-control"
) -> Path:
    ensure_spec_name(name)
    return root / configured / name / "provenance.json"


def closure_path(root: Path, name: str, configured: str = ".aidev/closures") -> Path:
    ensure_spec_name(name)
    return root / configured / f"{name}.md"


def is_cc_sdd_spec(
    root: Path, name: str, configured: str = ".kiro/specs"
) -> bool:
    try:
        return spec_directory(root, name, configured).is_dir()
    except CCSDDError:
        return False


def _read_required_artifacts(directory: Path) -> tuple[dict[str, str], list[str]]:
    artifacts: dict[str, str] = {}
    errors: list[str] = []
    for name in ARTIFACT_NAMES:
        path = directory / name
        if not path.is_file():
            errors.append(f"{path}がありません")
            continue
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            errors.append(f"{path}が空です")
            continue
        artifacts[name] = text
        found = [placeholder for placeholder in PLACEHOLDERS if placeholder in text]
        if found:
            errors.append(f"{path.name}にtemplate placeholderがあります：{', '.join(found)}")
    return artifacts, errors


def _requirements(text: str) -> tuple[tuple[str, ...], tuple[AcceptanceCriterion, ...], list[str]]:
    matches = list(REQUIREMENT_HEADING_RE.finditer(text))
    if not matches:
        return (), (), ["requirements.mdに数値IDを持つRequirement見出しがありません"]

    requirement_ids: list[str] = []
    criteria: list[AcceptanceCriterion] = []
    errors: list[str] = []
    for index, match in enumerate(matches):
        requirement_id = match.group(1)
        if requirement_id in requirement_ids:
            errors.append(f"Requirement ID {requirement_id}が重複しています")
        requirement_ids.append(requirement_id)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[match.end() : end]
        ac_heading = AC_HEADING_RE.search(section)
        if not ac_heading:
            errors.append(f"Requirement {requirement_id}にAcceptance Criteriaがありません")
            continue
        ac_text = section[ac_heading.end() :]
        items = NUMBERED_ITEM_RE.findall(ac_text)
        if not items:
            errors.append(f"Requirement {requirement_id}に番号付きAcceptance Criteriaがありません")
            continue
        seen: set[str] = set()
        for item_number, item_text in items:
            criterion_id = f"{requirement_id}.{item_number}"
            if criterion_id in seen:
                errors.append(f"Acceptance Criteria {criterion_id}が重複しています")
                continue
            seen.add(criterion_id)
            criteria.append(AcceptanceCriterion(criterion_id, item_text))
    return tuple(requirement_ids), tuple(criteria), errors


def _task_errors(text: str, requirement_ids: tuple[str, ...]) -> list[str]:
    tasks = TASK_RE.findall(text)
    if not tasks:
        return ["tasks.mdにcc-sdd形式のチェックボックスタスクがありません"]

    referenced: set[str] = set()
    for match in TASK_REQUIREMENTS_RE.findall(text):
        referenced.update(re.findall(r"\b\d+(?:\.\d+)?\b", match))
    missing = sorted(
        requirement_id
        for requirement_id in requirement_ids
        if not any(
            reference == requirement_id or reference.startswith(f"{requirement_id}.")
            for reference in referenced
        )
    )
    return (
        [f"tasks.mdから参照されていないRequirement：{', '.join(missing)}"]
        if missing
        else []
    )


def _metadata_errors(directory: Path) -> list[str]:
    path = directory / "spec.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        return [f"spec.jsonを読み取れません：{error}"]
    errors: list[str] = []
    feature_name = data.get("feature_name")
    if not isinstance(feature_name, str) or not feature_name:
        errors.append("spec.jsonにfeature_nameがありません")
    approvals = data.get("approvals")
    if not isinstance(approvals, dict):
        errors.append("spec.jsonにapprovals objectがありません")
    else:
        for artifact in ("requirements", "design", "tasks"):
            state = approvals.get(artifact)
            if not isinstance(state, dict) or state.get("generated") is not True:
                errors.append(f"spec.jsonで{artifact}がgeneratedではありません")
    return errors


def load_and_validate_spec(
    root: Path, name: str, configured_specs: str = ".kiro/specs"
) -> tuple[CCSDDSpec | None, list[str]]:
    directory = spec_directory(root, name, configured_specs)
    if not directory.is_dir():
        return None, [f"cc-sdd Specがありません：{directory}"]
    artifacts, errors = _read_required_artifacts(directory)
    requirement_ids: tuple[str, ...] = ()
    criteria: tuple[AcceptanceCriterion, ...] = ()
    if "requirements.md" in artifacts:
        requirement_ids, criteria, requirement_errors = _requirements(
            artifacts["requirements.md"]
        )
        errors.extend(requirement_errors)
    if "tasks.md" in artifacts:
        errors.extend(_task_errors(artifacts["tasks.md"], requirement_ids))
    errors.extend(_metadata_errors(directory))
    if errors:
        return None, errors
    return (
        CCSDDSpec(name, directory, artifacts, requirement_ids, criteria),
        [],
    )


def spec_revision(spec: CCSDDSpec) -> str:
    digest = hashlib.sha256()
    for name in ARTIFACT_NAMES:
        content = spec.artifacts[name].replace("\r\n", "\n")
        if name == "tasks.md":
            content = TASK_REVISION_RE.sub(r"\1[ ]\2", content)
        encoded = content.encode("utf-8")
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(len(encoded)).encode("ascii"))
        digest.update(b"\0")
        digest.update(encoded)
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def canonical_json_revision(data: dict[str, object]) -> str:
    encoded = json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def provenance_revision(data: dict[str, object]) -> str:
    return canonical_json_revision(data)


def _read_json_object(path: Path, label: str) -> dict[str, object]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        raise CCSDDError(f"{label}を読み取れません：{path}: {error}") from error
    if not isinstance(data, dict):
        raise CCSDDError(f"{label}がobjectではありません：{path}")
    return data


def read_provenance(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    data = _read_json_object(path, "Claim Provenance")
    expected = {
        "schema_version": 1,
        "integration": "cc-sdd",
        "spec": path.parent.name,
    }
    for key, value in expected.items():
        if data.get(key) != value:
            raise CCSDDError(
                f"Claim Provenanceの{key}が不正です：{path}: {data.get(key)!r}"
            )
    return data


def _write_json(path: Path, data: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _source_is_resolvable(root: Path, value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.strip()
    if re.match(r"^(?:https?://|git:|ci:|run:)", normalized, re.IGNORECASE):
        return True
    relative = Path(normalized)
    if relative.is_absolute():
        return False
    resolved = (root / relative).resolve()
    return resolved.is_relative_to(root.resolve()) and resolved.exists()


def _claim_errors(root: Path, spec: CCSDDSpec, data: dict[str, object]) -> list[str]:
    claims = data.get("claims")
    if not isinstance(claims, list):
        return ["Claim Provenanceにclaims arrayがありません"]
    expected = {criterion.id: criterion.text for criterion in spec.acceptance_criteria}
    actual: dict[str, dict[str, object]] = {}
    errors: list[str] = []
    for claim in claims:
        if not isinstance(claim, dict) or not isinstance(claim.get("id"), str):
            errors.append("Claim ProvenanceにIDのないclaimがあります")
            continue
        claim_id = str(claim["id"])
        if claim_id in actual:
            errors.append(f"Claim Provenanceのclaim {claim_id}が重複しています")
            continue
        actual[claim_id] = claim
        if claim.get("statement") != expected.get(claim_id):
            errors.append(f"Claim Provenanceのclaim {claim_id}が現在のSpecと一致しません")
        origin = claim.get("origin")
        if not isinstance(origin, dict) or origin.get("type") not in ALLOWED_BASES:
            errors.append(f"Claim Provenanceのclaim {claim_id}に有効なorigin.typeがありません")
        else:
            sources = origin.get("sources")
            if not isinstance(sources, list) or not sources:
                errors.append(f"Claim Provenanceのclaim {claim_id}にsourcesがありません")
            elif any(not _source_is_resolvable(root, item) for item in sources):
                errors.append(f"Claim Provenanceのclaim {claim_id}に解決不能なsourceがあります")
        decision = claim.get("decision")
        if not isinstance(decision, dict) or decision.get("status") not in {
            "pending",
            "ratified",
        }:
            errors.append(f"Claim Provenanceのclaim {claim_id}に有効なdecisionがありません")
    missing = sorted(set(expected) - set(actual))
    unknown = sorted(set(actual) - set(expected))
    if missing:
        errors.append("Claim ProvenanceにないAcceptance Criteria：" + ", ".join(missing))
    if unknown:
        errors.append("Claim Provenanceに不明なclaimがあります：" + ", ".join(unknown))
    return errors


def prepare_provenance(
    *,
    root: Path,
    spec: CCSDDSpec,
    basis: str,
    specification_sources: list[str],
    configured_controls: str,
) -> tuple[Path, dict[str, object]]:
    path = provenance_path(root, spec.name, configured_controls)
    current = read_provenance(path)
    previous: dict[str, dict[str, object]] = {}
    if current and isinstance(current.get("claims"), list):
        previous = {
            str(item["id"]): item
            for item in current["claims"]
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
    claims: list[dict[str, object]] = []
    for criterion in spec.acceptance_criteria:
        old = previous.get(criterion.id, {})
        origin = old.get("origin")
        if not isinstance(origin, dict):
            origin = {"type": basis, "sources": list(specification_sources)}
        decision = old.get("decision")
        if not isinstance(decision, dict) or decision.get("status") != "pending":
            decision = {"status": "pending", "by": None, "at": None}
        claims.append(
            {
                "id": criterion.id,
                "statement": criterion.text,
                "origin": origin,
                "decision": decision,
            }
        )
    data: dict[str, object] = {
        "schema_version": 1,
        "integration": "cc-sdd",
        "spec": spec.name,
        "claims": claims,
    }
    errors = _claim_errors(root, spec, data)
    if errors:
        raise CCSDDError("Claim Provenanceが不正です：" + "、".join(errors))
    _write_json(path, data)
    return path, data


def validated_provenance(
    *, root: Path, spec: CCSDDSpec, configured_controls: str
) -> tuple[Path, dict[str, object]]:
    path = provenance_path(root, spec.name, configured_controls)
    data = read_provenance(path)
    if data is None:
        raise CCSDDError(f"Claim Provenanceがありません：{path}")
    errors = _claim_errors(root, spec, data)
    if errors:
        raise CCSDDError("Claim Provenanceが不正です：" + "、".join(errors))
    return path, data


def read_control(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CCSDDError(f"Change Control記録が壊れています：{path}: {error}") from error
    if not isinstance(data, dict):
        raise CCSDDError(f"Change Control記録がobjectではありません：{path}")
    expected = {
        "schema_version": 1,
        "integration": "cc-sdd",
        "spec": path.parent.name,
    }
    for key, value in expected.items():
        if data.get(key) != value:
            raise CCSDDError(
                f"Change Control記録の{key}が不正です：{path}: {data.get(key)!r}"
            )
    if data.get("status") not in {"ready_for_approval", "approved", "closed"}:
        raise CCSDDError(f"Change Control記録のstatusが不正です：{path}")
    return data


def write_control(path: Path, data: dict[str, object]) -> None:
    _write_json(path, data)


def validate_for_control(
    *,
    root: Path,
    name: str,
    basis: str,
    specification_sources: list[str],
    configured_specs: str,
    configured_controls: str,
) -> tuple[CCSDDSpec, Path, dict[str, object]]:
    if basis not in ALLOWED_BASES:
        raise CCSDDError("Specification Basisが不正です")
    if basis in {"existing", "hybrid"}:
        existing = [source for source in specification_sources if (root / source).exists()]
        if not existing:
            raise CCSDDError(
                "existingまたはhybridには実在するspecification_sourcesが1つ以上必要です"
            )
    spec, errors = load_and_validate_spec(root, name, configured_specs)
    if errors or spec is None:
        raise CCSDDError("cc-sdd Specが不正です：" + "、".join(errors))
    revision = spec_revision(spec)
    path = control_path(root, name, configured_controls)
    current = read_control(path)
    if current and current.get("status") in {"approved", "closed"}:
        if current.get("approved_revision") != revision:
            raise CCSDDError("承認後にcc-sdd Specの意味内容が変更されています")
        if current.get("approved_provenance_revision"):
            _, provenance = validated_provenance(
                root=root, spec=spec, configured_controls=configured_controls
            )
            if current.get("approved_provenance_revision") != provenance_revision(
                provenance
            ):
                raise CCSDDError("承認後にClaim Provenanceが変更されています")
            return spec, path, current
    provenance_file, provenance = prepare_provenance(
        root=root,
        spec=spec,
        basis=basis,
        specification_sources=specification_sources,
        configured_controls=configured_controls,
    )
    record: dict[str, object] = {
        "schema_version": 1,
        "integration": "cc-sdd",
        "spec": name,
        "status": "ready_for_approval",
        "specification_basis": basis,
        "specification_sources": specification_sources,
        "candidate_revision": revision,
        "candidate_provenance_revision": provenance_revision(provenance),
        "provenance": provenance_file.relative_to(root).as_posix(),
        "artifacts": list(ARTIFACT_NAMES),
        "validated_at": utc_now(),
        "approved_by": None,
        "approved_at": None,
        "approved_revision": None,
    }
    write_control(path, record)
    return spec, path, record


def approve_control(
    *,
    root: Path,
    name: str,
    approver: str,
    decision_makers: set[str],
    configured_specs: str,
    configured_controls: str,
) -> tuple[str, Path]:
    if approver not in decision_makers:
        raise CCSDDError(f"{approver}はProject Profileの判断者ではありません")
    spec, errors = load_and_validate_spec(root, name, configured_specs)
    if errors or spec is None:
        raise CCSDDError("cc-sdd Specが不正です：" + "、".join(errors))
    path = control_path(root, name, configured_controls)
    record = read_control(path)
    if not record or record.get("status") != "ready_for_approval":
        raise CCSDDError("approveの前にvalidateを成功させてください")
    revision = spec_revision(spec)
    if record.get("candidate_revision") != revision:
        raise CCSDDError("validate後にcc-sdd Specが変更されています。再度validateしてください")
    _, provenance = validated_provenance(
        root=root, spec=spec, configured_controls=configured_controls
    )
    candidate_provenance = provenance_revision(provenance)
    if record.get("candidate_provenance_revision") != candidate_provenance:
        raise CCSDDError(
            "validate後にClaim Provenanceが変更されています。内容を確認して再度validateしてください"
        )
    approved_at = utc_now()
    claims = provenance.get("claims")
    if not isinstance(claims, list):
        raise CCSDDError("Claim Provenanceにclaims arrayがありません")
    for claim in claims:
        if isinstance(claim, dict):
            claim["decision"] = {
                "status": "ratified",
                "by": approver,
                "at": approved_at,
            }
    provenance_file = provenance_path(root, name, configured_controls)
    _write_json(provenance_file, provenance)
    approved_provenance = provenance_revision(provenance)
    record.update(
        {
            "status": "approved",
            "approved_by": approver,
            "approved_at": approved_at,
            "approved_revision": revision,
            "approved_provenance_revision": approved_provenance,
        }
    )
    write_control(path, record)
    return revision, path


def incomplete_tasks(spec: CCSDDSpec) -> list[str]:
    incomplete: list[str] = []
    for state, optional, description in TASK_RE.findall(spec.artifacts["tasks.md"]):
        if optional:
            continue
        if state.lower() != "x":
            incomplete.append(description)
    return incomplete


def _frontmatter(text: str) -> dict[str, object]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    data: dict[str, object] = {}
    active_list: str | None = None
    for line in text[4:end].splitlines():
        list_item = re.match(r"^\s+-\s+(.+?)\s*$", line)
        if list_item and active_list:
            value = list_item.group(1).strip("\"'")
            current = data.setdefault(active_list, [])
            if isinstance(current, list):
                current.append(value)
            continue
        scalar = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*?)\s*$", line)
        if not scalar:
            continue
        key, value = scalar.groups()
        if value:
            data[key] = value.strip("\"'")
            active_list = None
        else:
            data[key] = []
            active_list = key
    return data


def _concrete(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.strip().lower()
    return normalized not in {"none", "not_run", "planned"} and not normalized.startswith(
        "replace-"
    )


def _valid_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def _resolvable_evidence(root: Path, value: object) -> bool:
    if not _concrete(value) or not isinstance(value, str):
        return False
    normalized = value.strip()
    if re.match(r"^(?:https?://|run:|ci:|git:)", normalized, re.IGNORECASE):
        return True
    candidate = re.sub(r":\d+(?::\d+)?$", "", normalized)
    relative = Path(candidate)
    if relative.is_absolute():
        return False
    resolved = (root / relative).resolve()
    return resolved.is_relative_to(root.resolve()) and resolved.is_file()


def verification_coverage(
    root: Path,
    name: str,
    expected_criteria: set[str],
    configured_verification: str,
) -> tuple[set[str], list[VerificationRecord], list[str]]:
    directory = root / configured_verification
    covered: set[str] = set()
    records: list[VerificationRecord] = []
    errors: list[str] = []
    if not directory.is_dir():
        return covered, records, [f"Verification Recordディレクトリがありません：{directory}"]
    for path in sorted(directory.rglob("*.md")):
        metadata = _frontmatter(path.read_text(encoding="utf-8"))
        if metadata.get("feature_spec") != name:
            continue
        valid = True
        criteria = metadata.get("acceptance_criteria")
        if not isinstance(criteria, list) or not criteria:
            errors.append(f"{path}にacceptance_criteriaがありません")
            valid = False
            criteria = []
        if metadata.get("status") != "completed":
            errors.append(f"{path}のstatusがcompletedではありません")
            valid = False
        if metadata.get("result") != "passed":
            errors.append(f"{path}のresultがpassedではありません")
            valid = False
        for field in ("executed_by", "source_revision"):
            if not _concrete(metadata.get(field)):
                errors.append(f"{path}に具体的な{field}がありません")
                valid = False
        if not _valid_timestamp(metadata.get("executed_at")):
            errors.append(f"{path}のexecuted_atはタイムゾーン付きISO 8601ではありません")
            valid = False
        evidence = metadata.get("evidence")
        if not isinstance(evidence, list) or not evidence or any(
            not _resolvable_evidence(root, item) for item in evidence
        ):
            errors.append(f"{path}に解決可能なevidence参照がありません")
            valid = False
        unknown = sorted(set(criteria) - expected_criteria)
        if unknown:
            errors.append(f"{path}が不明なAcceptance Criteriaを参照しています：{', '.join(unknown)}")
            valid = False
        if valid:
            covered.update(str(item) for item in criteria)
            records.append(
                VerificationRecord(
                    path=path,
                    criteria=tuple(str(item) for item in criteria),
                    evidence=tuple(str(item) for item in evidence),
                    metadata=metadata,
                )
            )
    if not records:
        errors.append(f"{name}を参照するVerification Recordがありません")
    return covered, records, errors


def current_source_revision(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return "not-a-git-repository"
    revision = result.stdout.strip()
    return revision if result.returncode == 0 and revision else "not-a-git-repository"


def render_closure(
    *,
    spec: CCSDDSpec,
    approval: dict[str, object],
    records: list[VerificationRecord],
    root: Path,
) -> str:
    closed_at = utc_now()
    source_revision = current_source_revision(root)
    artifact_root = spec.directory.relative_to(root).as_posix()
    evidence_rows = "\n".join(
        f"| {criterion.id} | passed | Verification Record |"
        for criterion in spec.acceptance_criteria
    )
    record_lines = "\n".join(
        f"  - {json.dumps(record.path.relative_to(root).as_posix(), ensure_ascii=False)}"
        for record in records
    )
    return f"""---
schema_version: 1
integration: cc-sdd
spec: {json.dumps(spec.name, ensure_ascii=False)}
status: closed
approved_revision: {approval['approved_revision']}
source_revision: {source_revision}
closed_at: {closed_at}
verification_records:
{record_lines}
---

# Change Closure: {spec.name}

## Summary

cc-sddの承認済みSpecに対する実装と検証証拠を照合し、変更をClosureした。

## Specification Basis

- Basis: `{approval['specification_basis']}`
- Approved by: `{approval['approved_by']}`
- Approved revision: `{approval['approved_revision']}`

## Artifacts

- `{artifact_root}/requirements.md`
- `{artifact_root}/design.md`
- `{artifact_root}/tasks.md`

## Verification Summary

| Acceptance Criterion | Result | Evidence |
|---|---|---|
{evidence_rows}

## Unresolved Items

- none
"""


def close_control(
    *,
    root: Path,
    name: str,
    configured_specs: str,
    configured_controls: str,
    configured_verification: str,
    configured_closures: str,
) -> Path:
    spec, errors = load_and_validate_spec(root, name, configured_specs)
    if errors or spec is None:
        raise CCSDDError("cc-sdd Specが不正です：" + "、".join(errors))
    path = control_path(root, name, configured_controls)
    approval = read_control(path)
    if not approval or approval.get("status") not in {"approved", "closed"}:
        raise CCSDDError("closeの前にvalidateとapproveを成功させてください")
    if approval.get("approved_revision") != spec_revision(spec):
        raise CCSDDError("承認後にcc-sdd Specの意味内容が変更されています")
    if approval.get("approved_provenance_revision"):
        _, provenance = validated_provenance(
            root=root, spec=spec, configured_controls=configured_controls
        )
        if approval.get("approved_provenance_revision") != provenance_revision(
            provenance
        ):
            raise CCSDDError("承認後にClaim Provenanceが変更されています")
    incomplete = incomplete_tasks(spec)
    if incomplete:
        raise CCSDDError(f"未完了の必須タスクがあります：{', '.join(incomplete)}")

    expected = {criterion.id for criterion in spec.acceptance_criteria}
    covered, records, verification_errors = verification_coverage(
        root, name, expected, configured_verification
    )
    missing = sorted(expected - covered)
    if missing:
        verification_errors.append(
            "Verification Recordで証明されていないAcceptance Criteria："
            + ", ".join(missing)
        )
    if verification_errors:
        raise CCSDDError("検証証拠が不十分です：" + "、".join(verification_errors))

    destination = closure_path(root, name, configured_closures)
    if approval.get("status") == "closed" and destination.is_file():
        return destination
    rendered = render_closure(spec=spec, approval=approval, records=records, root=root)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(rendered, encoding="utf-8")
    approval.update(
        {
            "status": "closed",
            "closed_at": utc_now(),
            "closure": destination.relative_to(root).as_posix(),
        }
    )
    write_control(path, approval)
    return destination
