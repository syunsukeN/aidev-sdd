"""Closure済みcc-sdd変更から検証可能なChange Packetを生成する。"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from aidev_cc_sdd import (
    ARTIFACT_NAMES,
    CCSDDError,
    VerificationRecord,
    canonical_json_revision,
    closure_path,
    control_path,
    ensure_spec_name,
    load_and_validate_spec,
    provenance_revision,
    read_control,
    spec_revision,
    utc_now,
    validated_provenance,
    verification_coverage,
)


EXTERNAL_REFERENCE_RE = re.compile(
    r"^(?:https?://|run:|ci:|git:)", re.IGNORECASE
)


def packet_path(root: Path, name: str, configured: str = ".aidev/changes") -> Path:
    ensure_spec_name(name)
    destination = (root / configured / name / "manifest.json").resolve()
    if not destination.is_relative_to(root.resolve()):
        raise CCSDDError("Change Packetの保存先はプロジェクト内にしてください")
    return destination


def _sha256_bytes(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _file_entry(root: Path, path: Path, role: str) -> dict[str, object]:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise CCSDDError(f"Change Packetへ収録できないファイルです：{path}")
    content = resolved.read_bytes()
    return {
        "path": resolved.relative_to(root.resolve()).as_posix(),
        "role": role,
        "sha256": _sha256_bytes(content),
        "size": len(content),
    }


def _local_evidence_path(root: Path, reference: str) -> Path | None:
    if EXTERNAL_REFERENCE_RE.match(reference.strip()):
        return None
    candidate = re.sub(r":\d+(?::\d+)?$", "", reference.strip())
    relative = Path(candidate)
    if relative.is_absolute():
        raise CCSDDError(f"ローカルevidenceは相対パスにしてください：{reference}")
    resolved = (root / relative).resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise CCSDDError(f"Change Packetへ収録できないevidenceです：{reference}")
    return resolved


def _git_revision(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    revision = result.stdout.strip()
    return revision if result.returncode == 0 and revision else None


def _git_changed_paths(root: Path) -> set[str]:
    commands = (
        ["git", "-C", str(root), "diff", "--name-only", "--relative", "HEAD", "--", "."],
        [
            "git",
            "-C",
            str(root),
            "ls-files",
            "--others",
            "--exclude-standard",
            "--",
            ".",
        ],
    )
    paths: set[str] = set()
    for command in commands:
        result = subprocess.run(command, text=True, capture_output=True, check=False)
        if result.returncode != 0:
            raise CCSDDError("Gitの作業ツリー状態を確認できません")
        paths.update(line for line in result.stdout.splitlines() if line)
    return paths


def _git_paths_between(root: Path, older: str, newer: str) -> set[str]:
    result = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "diff",
            "--name-only",
            "--relative",
            older,
            newer,
            "--",
            ".",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise CCSDDError("Git revision間の変更を確認できません")
    return {path for path in result.stdout.splitlines() if path}


def _is_git_ancestor(root: Path, older: str, newer: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", older, newer],
        text=True,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def _is_within(relative: str, configured: str) -> bool:
    path = Path(relative)
    boundary = Path(configured)
    return path == boundary or path.is_relative_to(boundary)


def _source_identity(
    *,
    root: Path,
    records: list[VerificationRecord],
    allow_unversioned: bool,
    allowed_dirty_roots: tuple[str, ...],
) -> tuple[dict[str, str], list[str]]:
    repository_revision = _git_revision(root)
    if repository_revision is None:
        if not allow_unversioned:
            raise CCSDDError(
                "Change PacketにはGit revisionが必要です。検証用の非Git環境だけ--allow-unversionedを使用してください"
            )
        return {"kind": "unversioned", "revision": "unversioned"}, [
            "Git revisionを固定できない非Git環境のChange Packetです"
        ]
    changed = sorted(
        path
        for path in _git_changed_paths(root)
        if not any(_is_within(path, allowed) for allowed in allowed_dirty_roots)
    )
    if changed:
        raise CCSDDError(
            "Git revisionに含まれない実装変更があります。commit後に再実行してください："
            + ", ".join(changed)
        )
    verified_revisions: set[str] = set()
    for record in records:
        value = str(record.metadata.get("source_revision", "")).removeprefix("git:")
        if len(value) < 7:
            raise CCSDDError(
                f"Verification Recordのsource_revisionが短すぎます：{record.path}"
            )
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", f"{value}^{{commit}}"],
            text=True,
            capture_output=True,
            check=False,
        )
        resolved = result.stdout.strip()
        if result.returncode != 0 or not resolved:
            raise CCSDDError(
                f"Verification Recordのsource_revisionをGit commitとして解決できません：{record.path}"
            )
        verified_revisions.add(resolved)
    if len(verified_revisions) != 1:
        raise CCSDDError(
            "Change Packet内のVerification Recordは同じsource_revisionを参照してください"
        )
    verified_revision = next(iter(verified_revisions))
    if not _is_git_ancestor(root, verified_revision, repository_revision):
        raise CCSDDError("検証対象revisionが現在のGit revisionの祖先ではありません")
    changed_since_verification = sorted(
        path
        for path in _git_paths_between(root, verified_revision, repository_revision)
        if not any(_is_within(path, allowed) for allowed in allowed_dirty_roots)
    )
    if changed_since_verification:
        raise CCSDDError(
            "検証対象revision以降に実装が変更されています。再検証してください："
            + ", ".join(changed_since_verification)
        )
    return {
        "kind": "git",
        "revision": verified_revision,
        "repository_revision": repository_revision,
    }, []


def _manifest_digest(data: dict[str, object]) -> str:
    unsigned = {key: value for key, value in data.items() if key != "attestation_digest"}
    return canonical_json_revision(unsigned)


def create_attestation(
    *,
    root: Path,
    name: str,
    configured_specs: str,
    configured_controls: str,
    configured_verification: str,
    configured_closures: str,
    configured_packets: str,
    allow_unversioned: bool,
) -> tuple[Path, list[str]]:
    spec, errors = load_and_validate_spec(root, name, configured_specs)
    if errors or spec is None:
        raise CCSDDError("cc-sdd Specが不正です：" + "、".join(errors))
    approval_file = control_path(root, name, configured_controls)
    approval = read_control(approval_file)
    if not approval or approval.get("status") != "closed":
        raise CCSDDError("Change Packetはclose済みの変更だけ作成できます")
    if approval.get("approved_revision") != spec_revision(spec):
        raise CCSDDError("承認後にcc-sdd Specの意味内容が変更されています")
    provenance_file, provenance = validated_provenance(
        root=root, spec=spec, configured_controls=configured_controls
    )
    approved_provenance = approval.get("approved_provenance_revision")
    if not approved_provenance:
        raise CCSDDError(
            "この承認記録にはClaim Provenanceが固定されていません。validateとapproveをやり直してください"
        )
    if approved_provenance != provenance_revision(provenance):
        raise CCSDDError("承認後にClaim Provenanceが変更されています")
    closure_file = closure_path(root, name, configured_closures)
    if not closure_file.is_file():
        raise CCSDDError(f"Closure Noteがありません：{closure_file}")

    expected = {criterion.id for criterion in spec.acceptance_criteria}
    covered, records, record_errors = verification_coverage(
        root, name, expected, configured_verification
    )
    missing = sorted(expected - covered)
    if missing:
        record_errors.append(
            "Verification Recordで証明されていないAcceptance Criteria："
            + ", ".join(missing)
        )
    if record_errors:
        raise CCSDDError("検証証拠が不十分です：" + "、".join(record_errors))

    source, warnings = _source_identity(
        root=root,
        records=records,
        allow_unversioned=allow_unversioned,
        allowed_dirty_roots=(
            configured_controls,
            configured_verification,
            configured_closures,
            configured_packets,
            str(spec.directory.relative_to(root)),
        ),
    )
    entries: dict[str, dict[str, object]] = {}

    def add_file(path: Path, role: str) -> dict[str, object]:
        entry = _file_entry(root, path, role)
        entries.setdefault(str(entry["path"]), entry)
        return entries[str(entry["path"])]

    for artifact_name in ARTIFACT_NAMES:
        add_file(spec.directory / artifact_name, "cc-sdd-artifact")
    metadata_file = spec.directory / "spec.json"
    if metadata_file.is_file():
        add_file(metadata_file, "cc-sdd-metadata")
    add_file(approval_file, "approval")
    add_file(provenance_file, "claim-provenance")
    add_file(closure_file, "closure")

    record_by_path: dict[Path, dict[str, object]] = {}
    local_evidence: dict[str, dict[str, object]] = {}
    external_references: set[str] = set()
    for record in records:
        record_by_path[record.path] = add_file(record.path, "verification-record")
        for reference in record.evidence:
            local = _local_evidence_path(root, reference)
            if local is None:
                external_references.add(reference)
                continue
            entry = add_file(local, "verification-evidence")
            local_evidence[reference] = entry

    claims_data = provenance.get("claims")
    if not isinstance(claims_data, list):
        raise CCSDDError("Claim Provenanceにclaims arrayがありません")
    claims: list[dict[str, object]] = []
    for claim in claims_data:
        if not isinstance(claim, dict):
            continue
        claim_id = str(claim.get("id"))
        claim_records = [record for record in records if claim_id in record.criteria]
        evidence: list[dict[str, object]] = []
        for record in claim_records:
            for reference in record.evidence:
                local = local_evidence.get(reference)
                if local:
                    evidence.append(
                        {
                            "reference": reference,
                            "kind": "local",
                            "sha256": local["sha256"],
                        }
                    )
                else:
                    evidence.append({"reference": reference, "kind": "external"})
        claims.append(
            {
                "id": claim_id,
                "statement": claim.get("statement"),
                "origin": claim.get("origin"),
                "decision": claim.get("decision"),
                "verification_records": [
                    {
                        "path": record_by_path[record.path]["path"],
                        "sha256": record_by_path[record.path]["sha256"],
                    }
                    for record in claim_records
                ],
                "evidence": evidence,
            }
        )

    external = sorted(external_references)
    if external:
        warnings.append(
            "外部evidenceは参照文字列だけを固定し、参照先の内容までは固定していません"
        )
    status = "complete_with_external_references" if external else "complete"
    if source["kind"] == "unversioned":
        status = "unversioned_with_external_references" if external else "unversioned"
    manifest: dict[str, object] = {
        "schema_version": 1,
        "type": "aidev-change-packet",
        "integration": "cc-sdd",
        "spec": name,
        "generated_at": utc_now(),
        "status": status,
        "source": source,
        "approval": {
            "approved_by": approval.get("approved_by"),
            "approved_at": approval.get("approved_at"),
            "approved_revision": approval.get("approved_revision"),
            "approved_provenance_revision": approved_provenance,
        },
        "claims": claims,
        "files": [entries[path] for path in sorted(entries)],
        "external_references": external,
    }
    manifest["attestation_digest"] = _manifest_digest(manifest)
    destination = packet_path(root, name, configured_packets)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return destination, warnings


def verify_attestation(
    *, root: Path, name: str, configured_packets: str
) -> tuple[Path, list[str]]:
    path = packet_path(root, name, configured_packets)
    if not path.is_file():
        raise CCSDDError(f"Change Packetがありません：{path}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CCSDDError(f"Change Packetを読み取れません：{path}: {error}") from error
    if not isinstance(manifest, dict):
        raise CCSDDError("Change Packet manifestがobjectではありません")
    expected = {
        "schema_version": 1,
        "type": "aidev-change-packet",
        "integration": "cc-sdd",
        "spec": name,
    }
    errors = [
        f"Change Packetの{key}が不正です"
        for key, value in expected.items()
        if manifest.get(key) != value
    ]
    if manifest.get("attestation_digest") != _manifest_digest(manifest):
        errors.append("Change Packet manifestのattestation_digestが一致しません")
    seen: set[str] = set()
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        errors.append("Change Packetにfilesがありません")
    else:
        for entry in files:
            if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
                errors.append("Change Packetに不正なfile entryがあります")
                continue
            relative = str(entry["path"])
            if relative in seen:
                errors.append(f"Change Packetのfile entryが重複しています：{relative}")
                continue
            seen.add(relative)
            candidate = (root / relative).resolve()
            if not candidate.is_relative_to(root.resolve()) or not candidate.is_file():
                errors.append(f"Change Packet収録ファイルがありません：{relative}")
                continue
            content = candidate.read_bytes()
            if entry.get("sha256") != _sha256_bytes(content):
                errors.append(f"Change Packet収録ファイルのhashが一致しません：{relative}")
            if entry.get("size") != len(content):
                errors.append(f"Change Packet収録ファイルのsizeが一致しません：{relative}")

    warnings: list[str] = []
    source = manifest.get("source")
    if not isinstance(source, dict):
        errors.append("Change Packetにsourceがありません")
    elif source.get("kind") == "git":
        current = _git_revision(root)
        packet_revision = source.get("repository_revision")
        if not isinstance(packet_revision, str) or current is None:
            errors.append("Change PacketのGit revisionを確認できません")
        elif not _is_git_ancestor(root, packet_revision, current):
            errors.append("Change Packet生成時のGit revisionが現在のrevisionの祖先ではありません")
        else:
            allowed = seen | {path.relative_to(root).as_posix()}
            changed = sorted(
                item
                for item in _git_paths_between(root, packet_revision, current)
                if item not in allowed
            )
            if changed:
                errors.append(
                    "Change Packet生成後に収録外の変更があります：" + ", ".join(changed)
                )
            dirty = sorted(item for item in _git_changed_paths(root) if item not in allowed)
            if dirty:
                errors.append(
                    "Change Packet検証時に収録外の未commit変更があります："
                    + ", ".join(dirty)
                )
    elif source.get("kind") == "unversioned":
        warnings.append("このChange PacketはGit revisionを固定していません")
    else:
        errors.append("Change Packetのsource.kindが不正です")
    external = manifest.get("external_references")
    if isinstance(external, list) and external:
        warnings.append(
            "外部evidenceは参照文字列だけが検証対象です。参照先の内容は再確認してください"
        )
    has_external = isinstance(external, list) and bool(external)
    source_kind = source.get("kind") if isinstance(source, dict) else None
    if source_kind == "unversioned":
        expected_status = (
            "unversioned_with_external_references" if has_external else "unversioned"
        )
    else:
        expected_status = (
            "complete_with_external_references" if has_external else "complete"
        )
    if manifest.get("status") != expected_status:
        errors.append("Change Packetのstatusがsourceとexternal_referencesに一致しません")
    if errors:
        raise CCSDDError("Change Packetの検証に失敗しました：" + "、".join(errors))
    return path, warnings
