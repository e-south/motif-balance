"""
--------------------------------------------------------------------------------
motif-balance
tests/contract/artifacts/test_execution_workspace.py

Verify execution workspace behavior.

Module Author(s): Eric J. South
--------------------------------------------------------------------------------
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import zipfile
from pathlib import Path

import pytest
from pydantic import ValidationError

import motif_balance
import motif_balance.artifacts.publication as artifacts_module
import motif_balance.execution.release as release_module
import motif_balance.execution.workspace as execution_module
import motif_balance.execution.workspace_io as workspace_io_module
from motif_balance import DesignSpec
from motif_balance.constants import PACKAGE_VERSION
from motif_balance.errors import ArtifactError
from motif_balance.execution import execute_design_workspace, verify_execution_workspace
from motif_balance.inspection import ResultInspection, inspect_result
from motif_balance.inspection.render import render_html
from motif_balance.model import ExecutionWorkspace
from motif_balance.receipt import workspace_bytes, workspace_id


class _WorkspaceMutatingRename:
    def __init__(self) -> None:
        self.mutated = False
        self.argtypes: object = None
        self.restype: object = None

    def __call__(
        self,
        source_fd: int,
        source_name: bytes,
        destination_fd: int,
        destination_name: bytes,
        _flags: int,
    ) -> int:
        directory_fd = os.open(
            source_name,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
            dir_fd=source_fd,
        )
        try:
            if not self.mutated:
                try:
                    member_fd = os.open(
                        "execution-receipt.json",
                        os.O_WRONLY | os.O_TRUNC,
                        dir_fd=directory_fd,
                    )
                except FileNotFoundError:
                    pass
                else:
                    try:
                        os.write(member_fd, b"{}\n")
                        self.mutated = True
                    finally:
                        os.close(member_fd)
        finally:
            os.close(directory_fd)
        os.rename(
            source_name,
            destination_name,
            src_dir_fd=source_fd,
            dst_dir_fd=destination_fd,
        )
        return 0


class _WorkspaceMutatingLibrary:
    def __init__(self) -> None:
        self.renameatx_np = _WorkspaceMutatingRename()


def _write_runtime_wheel(
    path: Path, *, alter_api: bool = False, build_lock: bytes | None = None
) -> None:
    package_root = Path(motif_balance.__file__).parent
    entries: dict[str, bytes] = {}
    for source in sorted(package_root.rglob("*")):
        if source.is_dir() or "__pycache__" in source.parts or source.suffix == ".pyc":
            continue
        payload = source.read_bytes()
        relative = source.relative_to(package_root).as_posix()
        if alter_api and relative == "api.py":
            payload += b"# substituted\n"
        entries[f"motif_balance/{relative}"] = payload
    checkout_lock = Path(__file__).resolve().parents[3] / "uv.lock"
    entries["motif_balance/uv.lock"] = (
        checkout_lock.read_bytes() if build_lock is None else build_lock
    )
    dist_info = f"motif_balance-{PACKAGE_VERSION}.dist-info/"
    entries[f"{dist_info}METADATA"] = (
        f"Metadata-Version: 2.4\nName: motif-balance\nVersion: {PACKAGE_VERSION}\n".encode()
    )
    entries[f"{dist_info}WHEEL"] = b"Wheel-Version: 1.0\n"
    entries[f"{dist_info}entry_points.txt"] = (
        b"[console_scripts]\nmotif-balance = motif_balance.cli:app\n"
    )
    record = "".join(
        f"{name},sha256={base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).rstrip(b'=').decode()},{len(payload)}\n"
        for name, payload in sorted(entries.items())
    )
    record += f"{dist_info}RECORD,,\n"
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in entries.items():
            archive.writestr(name, payload)
        archive.writestr(f"{dist_info}RECORD", record)


def test_release_attestation_includes_the_packaged_lock(tmp_path: Path) -> None:
    wheel = tmp_path / "package.whl"
    _write_runtime_wheel(wheel)
    assert release_module._attest_release_runtime(wheel.read_bytes())
    _write_runtime_wheel(wheel, build_lock=b"substituted lock")
    with pytest.raises(ArtifactError, match="does not match the running package"):
        release_module._attest_release_runtime(wheel.read_bytes())


@pytest.fixture
def design_path(tmp_path: Path, pairwise_spec: DesignSpec) -> Path:
    path = tmp_path / "design.json"
    path.write_text(pairwise_spec.model_dump_json())
    return path


def _execute(tmp_path: Path, specification: Path) -> tuple[Path, Path, dict[str, object]]:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    output = tmp_path / "execution"
    _write_runtime_wheel(release)
    workspace = execute_design_workspace(
        specification,
        output,
        producer_revision="a" * 40,
        release_artifact=release,
    )
    return output, release, workspace.model_dump(mode="json")


def _rewrite_index(output: Path, index: dict[str, object]) -> str:
    index["workspace_id"] = "execution-000000000000000000000000"
    provisional = ExecutionWorkspace.model_validate(index)
    revised = provisional.model_copy(update={"workspace_id": workspace_id(provisional)})
    (output / "execution-workspace.json").write_bytes(workspace_bytes(revised))
    return revised.workspace_id


def _replace_resource(index: dict[str, object], name: str, payload: bytes) -> None:
    resource = index[name]
    assert isinstance(resource, dict)
    resource["sha256"] = hashlib.sha256(payload).hexdigest()
    resource["bytes"] = len(payload)


def _verification_arguments(
    output: Path,
    release: Path,
    index: dict[str, object],
) -> dict[str, str | Path]:
    receipt = index["receipt"]
    assert isinstance(receipt, dict)
    return {
        "directory": output,
        "expected_workspace_id": str(index["workspace_id"]),
        "expected_receipt_sha256": str(receipt["sha256"]),
        "expected_release_sha256": hashlib.sha256(release.read_bytes()).hexdigest(),
        "expected_producer_revision": "a" * 40,
    }


def test_execute_refuses_a_substituted_release_tree(
    tmp_path: Path,
    design_path: Path,
) -> None:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    _write_runtime_wheel(release, alter_api=True)

    with pytest.raises(ArtifactError, match="does not match the running package"):
        execute_design_workspace(
            design_path,
            tmp_path / "execution",
            producer_revision="a" * 40,
            release_artifact=release,
        )

    assert not (tmp_path / "execution").exists()


def test_execute_publishes_a_relative_destination(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    _write_runtime_wheel(release)
    monkeypatch.chdir(tmp_path)

    workspace = execute_design_workspace(
        design_path,
        "execution",
        producer_revision="a" * 40,
        release_artifact=release,
    )

    assert (tmp_path / "execution" / "execution-workspace.json").is_file()
    assert workspace.workspace_id.startswith("execution-")


def test_execute_refuses_invalid_release_identity_before_search(
    tmp_path: Path,
    design_path: Path,
) -> None:
    release = tmp_path / "release.tar.gz"
    release.write_bytes(b"not a wheel")

    with pytest.raises(ArtifactError, match="wheel file"):
        execute_design_workspace(
            design_path,
            tmp_path / "execution",
            producer_revision="a" * 40,
            release_artifact=release,
        )


def test_execution_verification_requires_external_trusted_values(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, workspace = _execute(tmp_path, design_path)
    receipt = workspace["receipt"]
    assert isinstance(receipt, dict)

    with pytest.raises(ArtifactError, match="externally expected digest"):
        verify_execution_workspace(
            output,
            expected_workspace_id=str(workspace["workspace_id"]),
            expected_receipt_sha256="0" * 64,
            expected_release_sha256=hashlib.sha256(release.read_bytes()).hexdigest(),
            expected_producer_revision="a" * 40,
        )

    arguments = _verification_arguments(output, release, workspace)
    with pytest.raises(ArtifactError, match="externally expected identity"):
        verify_execution_workspace(
            **{**arguments, "expected_workspace_id": "execution-" + "0" * 24}
        )
    with pytest.raises(ArtifactError, match="release artifact does not match"):
        verify_execution_workspace(**{**arguments, "expected_release_sha256": "0" * 64})
    with pytest.raises(ArtifactError, match="expected producer revision"):
        verify_execution_workspace(**{**arguments, "expected_producer_revision": "0" * 40})


def test_execution_inspection_distinguishes_internal_and_external_trust(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, workspace = _execute(tmp_path, design_path)
    arguments = _verification_arguments(output, release, workspace)

    internal = inspect_result(output, kind="execution")
    external = inspect_result(
        output,
        kind="execution",
        expected_workspace_id=str(arguments["expected_workspace_id"]),
        expected_receipt_sha256=str(arguments["expected_receipt_sha256"]),
        expected_release_sha256=str(arguments["expected_release_sha256"]),
        expected_producer_revision=str(arguments["expected_producer_revision"]),
    )

    assert internal.integrity.state == "readable_untrusted"
    assert internal.integrity.trust_basis == "self_consistent"
    assert external.integrity.state == "externally_verified"
    assert external.integrity.trust_basis == "external_execution_identities"
    assert external.execution is not None
    assert external.execution.workspace_id == workspace["workspace_id"]
    html = render_html(external).decode()
    assert "Software and run details" in html
    assert "Installed package files SHA-256" in html

    external_payload = external.model_dump(mode="python")
    with pytest.raises(ValidationError, match="kind and provenance must agree"):
        ResultInspection.model_validate(
            {
                **external_payload,
                "subject_kind": "bundle",
            }
        )
    with pytest.raises(ValidationError, match="integrity fields are inconsistent"):
        ResultInspection.model_validate(
            {
                **external_payload,
                "integrity": {
                    **external_payload["integrity"],
                    "state": "readable_untrusted",
                },
            }
        )


def test_execution_inspection_binds_projected_receipt_bytes(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output, release, workspace = _execute(tmp_path, design_path)
    arguments = _verification_arguments(output, release, workspace)
    genuine = (output / "execution-receipt.json").read_bytes()
    forged_record = json.loads(genuine)
    forged_record["platform_machine"] = "FORGED-INTERMEDIATE"
    forged = (json.dumps(forged_record, indent=2, sort_keys=True) + "\n").encode()
    original_read = workspace_io_module._read_workspace_file
    receipt_reads = 0

    def substitute_intermediate_receipt(root: Path, relative: str) -> bytes:
        nonlocal receipt_reads
        payload = original_read(root, relative)
        if relative == "execution-receipt.json":
            receipt_reads += 1
            if receipt_reads == 2:
                return forged
        return payload

    monkeypatch.setattr(
        workspace_io_module, "_read_workspace_file", substitute_intermediate_receipt
    )

    with pytest.raises(ArtifactError, match="resource digest mismatch"):
        inspect_result(
            output,
            kind="execution",
            expected_workspace_id=str(arguments["expected_workspace_id"]),
            expected_receipt_sha256=str(arguments["expected_receipt_sha256"]),
            expected_release_sha256=str(arguments["expected_release_sha256"]),
            expected_producer_revision=str(arguments["expected_producer_revision"]),
        )


def test_execution_inspection_rejects_partial_or_wrong_kind_anchors(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, _, _ = _execute(tmp_path, design_path)

    with pytest.raises(ArtifactError, match="all four external trust anchors"):
        inspect_result(
            output,
            kind="execution",
            expected_workspace_id="execution-" + "0" * 24,
        )
    with pytest.raises(ArtifactError, match="cannot replace execution-workspace anchors"):
        inspect_result(
            output,
            kind="execution",
            expected_bundle_id="bundle-" + "0" * 24,
        )


def test_execution_verification_detects_tampering(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, workspace = _execute(tmp_path, design_path)
    receipt_resource = workspace["receipt"]
    assert isinstance(receipt_resource, dict)
    receipt_path = output / "execution-receipt.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["platform_machine"] = "substituted"
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")

    with pytest.raises(ArtifactError, match="resource digest mismatch"):
        verify_execution_workspace(
            output,
            expected_workspace_id=str(workspace["workspace_id"]),
            expected_receipt_sha256=str(receipt_resource["sha256"]),
            expected_release_sha256=hashlib.sha256(release.read_bytes()).hexdigest(),
            expected_producer_revision="a" * 40,
        )


def test_execute_refuses_existing_destination(
    tmp_path: Path,
    design_path: Path,
) -> None:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    output = tmp_path / "execution"
    _write_runtime_wheel(release)
    output.mkdir()

    with pytest.raises(ArtifactError, match="already exists"):
        execute_design_workspace(
            design_path,
            output,
            producer_revision="a" * 40,
            release_artifact=release,
        )


def test_execute_does_not_replace_a_concurrently_created_empty_destination(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    output = tmp_path / "execution"
    _write_runtime_wheel(release)
    publish = execution_module._publish_directory_no_replace

    def create_destination_then_publish(temporary: Path, destination: Path) -> None:
        destination.mkdir()
        publish(temporary, destination)

    monkeypatch.setattr(
        execution_module,
        "_publish_directory_no_replace",
        create_destination_then_publish,
    )

    with pytest.raises(ArtifactError, match="already exists or is unsafe"):
        execute_design_workspace(
            design_path,
            output,
            producer_revision="a" * 40,
            release_artifact=release,
        )

    assert output.is_dir()
    assert list(output.iterdir()) == []
    assert not list(tmp_path.glob(".execution.tmp-*"))


def test_execute_rejects_member_mutation_during_workspace_publication(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / f"motif_balance-{PACKAGE_VERSION}-py3-none-any.whl"
    output = tmp_path / "execution"
    _write_runtime_wheel(release)
    library = _WorkspaceMutatingLibrary()
    monkeypatch.setattr(artifacts_module.ctypes, "CDLL", lambda *_args, **_kwargs: library)
    monkeypatch.setattr(artifacts_module.sys, "platform", "darwin")

    with pytest.raises(ArtifactError, match="post-publication verification"):
        execute_design_workspace(
            design_path,
            output,
            producer_revision="a" * 40,
            release_artifact=release,
        )

    assert output.joinpath("execution-receipt.json").read_bytes() == b"{}\n"
    assert not list(tmp_path.glob(".execution.rejected-*"))


def test_release_read_rejects_file_substitution_between_check_and_open(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / "release.whl"
    release.write_bytes(b"trusted release bytes")
    replacement = tmp_path / "replacement.whl"
    replacement.write_bytes(b"substituted release bytes")
    real_open = release_module.os.open
    substituted = False

    def substitute_then_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal substituted
        if Path(path) == release and not substituted:
            substituted = True
            release.unlink()
            replacement.replace(release)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(release_module.os, "open", substitute_then_open)

    with pytest.raises(ArtifactError, match=r"changed.*open|unsafe"):
        release_module._read_release(release)


def test_release_read_rejects_symlink_substitution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / "release.whl"
    release.write_bytes(b"trusted release bytes")
    replacement = tmp_path / "replacement.whl"
    replacement.write_bytes(b"substituted release bytes")
    real_open = release_module.os.open
    substituted = False

    def substitute_then_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal substituted
        if Path(path) == release and not substituted:
            substituted = True
            release.unlink()
            release.symlink_to(replacement)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(release_module.os, "open", substitute_then_open)

    with pytest.raises(ArtifactError, match=r"unsafe|symbolic link"):
        release_module._read_release(release)


def test_release_read_is_bounded_when_file_grows_during_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release = tmp_path / "release.whl"
    release.write_bytes(b"12345678")
    monkeypatch.setattr(release_module, "MAX_BUNDLE_ARTIFACT_BYTES", 16)
    real_read = release_module.os.read
    grown = False

    def grow_then_read(descriptor: int, count: int) -> bytes:
        nonlocal grown
        if not grown:
            grown = True
            with release.open("ab") as handle:
                handle.write(b"x" * 32)
        return real_read(descriptor, count)

    monkeypatch.setattr(release_module.os, "read", grow_then_read)

    with pytest.raises(
        ArtifactError,
        match=r"no larger than 16 bytes|changed while it was read",
    ):
        release_module._read_release(release)


def test_execution_verification_rejects_inventory_drift(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    (output / "unexpected.txt").write_text("unexpected")

    with pytest.raises(ArtifactError, match="root inventory mismatch"):
        verify_execution_workspace(**_verification_arguments(output, release, index))


def test_execution_verification_does_not_use_unbounded_path_reads(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    arguments = _verification_arguments(output, release, index)

    def reject_path_read(_path: Path) -> bytes:
        raise AssertionError("UNBOUNDED_PATH_READ_REACHED")

    monkeypatch.setattr(Path, "read_bytes", reject_path_read)

    assert verify_execution_workspace(**arguments) == index["workspace_id"]


@pytest.mark.parametrize("substitution", ["inode", "symlink", "fifo"])
def test_execution_verification_rejects_workspace_member_substitution(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    substitution: str,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    arguments = _verification_arguments(output, release, index)
    target = output / "execution-workspace.json"
    original = output / "execution-workspace-original.json"
    real_open = workspace_io_module.os.open
    substituted = False

    def substitute_then_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal substituted
        if path == "execution-workspace.json" and not substituted:
            substituted = True
            target.rename(original)
            if substitution == "inode":
                target.write_bytes(original.read_bytes())
            elif substitution == "symlink":
                target.symlink_to(original.name)
            else:
                os.mkfifo(target)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(workspace_io_module.os, "open", substitute_then_open)

    with pytest.raises(ArtifactError, match=r"unsafe|changed"):
        verify_execution_workspace(**arguments)


def test_execution_verification_rejects_member_growth_during_snapshot(
    tmp_path: Path,
    design_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    arguments = _verification_arguments(output, release, index)
    target = output / "execution-workspace.json"
    target_inode = target.stat().st_ino
    real_read = workspace_io_module.os.read
    grown = False

    def grow_then_read(descriptor: int, count: int) -> bytes:
        nonlocal grown
        if os.fstat(descriptor).st_ino == target_inode and not grown:
            grown = True
            with target.open("ab") as handle:
                handle.write(b"\n")
        return real_read(descriptor, count)

    monkeypatch.setattr(workspace_io_module.os, "read", grow_then_read)

    with pytest.raises(ArtifactError, match="changed"):
        verify_execution_workspace(**arguments)


def test_execution_member_size_is_checked_before_path_read_allocation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    resource = root / "large.json"
    resource.write_bytes(b"x" * 17)
    monkeypatch.setattr(workspace_io_module, "MAX_BUNDLE_ARTIFACT_BYTES", 16)

    def reject_path_read(_path: Path) -> bytes:
        raise AssertionError("UNBOUNDED_PATH_READ_REACHED")

    monkeypatch.setattr(Path, "read_bytes", reject_path_read)

    with pytest.raises(ArtifactError, match="byte limit"):
        workspace_io_module._read_workspace_file(root, "large.json")


def test_no_replace_publication_fails_closed_on_unsupported_platform(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "temporary"
    destination = tmp_path / "published"
    source.mkdir()
    monkeypatch.setattr("motif_balance.artifacts.publication.sys.platform", "freebsd")

    with pytest.raises(OSError, match="unavailable"):
        execution_module._publish_directory_no_replace(source, destination)

    assert source.is_dir()
    assert not destination.exists()


def test_execution_verification_rejects_input_inventory_drift(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    (output / "inputs" / "unexpected.txt").write_text("unexpected")

    with pytest.raises(ArtifactError, match="input inventory mismatch"):
        verify_execution_workspace(**_verification_arguments(output, release, index))


def test_execution_verification_rejects_noncanonical_checksums(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    payload = b"not canonical\n"
    (output / "inputs" / "SHA256SUMS").write_bytes(payload)
    _replace_resource(index, "checksums", payload)
    index["workspace_id"] = _rewrite_index(output, index)

    with pytest.raises(ArtifactError, match="checksum file is not canonical"):
        verify_execution_workspace(**_verification_arguments(output, release, index))


def test_execution_verification_binds_the_bundle_manifest_digest(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    bundle = index["bundle"]
    assert isinstance(bundle, dict)
    bundle["manifest_sha256"] = "0" * 64
    index["workspace_id"] = _rewrite_index(output, index)

    with pytest.raises(ArtifactError, match="bundle manifest digest mismatch"):
        verify_execution_workspace(**_verification_arguments(output, release, index))


def test_execution_verification_binds_the_resolved_input_to_the_bundle(
    tmp_path: Path,
    design_path: Path,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    input_path = output / "inputs" / "design-spec.json"
    payload = json.loads(input_path.read_text())
    payload["seed"] += 1
    input_bytes = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode()
    input_path.write_bytes(input_bytes)
    _replace_resource(index, "input", input_bytes)
    release_resource = index["release"]
    assert isinstance(release_resource, dict)
    checksums = (
        f"{hashlib.sha256(input_bytes).hexdigest()}  inputs/design-spec.json\n"
        f"{release_resource['sha256']}  {release_resource['path']}\n"
    ).encode()
    (output / "inputs" / "SHA256SUMS").write_bytes(checksums)
    _replace_resource(index, "checksums", checksums)
    index["workspace_id"] = _rewrite_index(output, index)

    with pytest.raises(ArtifactError, match="input does not match"):
        verify_execution_workspace(**_verification_arguments(output, release, index))


@pytest.mark.parametrize(
    ("field", "replacement", "message"),
    [
        ("runtime_package_tree_sha256", "0" * 64, "package-tree digest mismatch"),
        ("normalized_design_sha256", "0" * 64, "input digest mismatch"),
        ("release_artifact_name", "other.whl", "release name mismatch"),
    ],
)
def test_execution_verification_cross_checks_receipt_fields(
    tmp_path: Path,
    design_path: Path,
    field: str,
    replacement: str,
    message: str,
) -> None:
    output, release, index = _execute(tmp_path, design_path)
    receipt_path = output / "execution-receipt.json"
    receipt = json.loads(receipt_path.read_text())
    receipt[field] = replacement
    receipt_bytes = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    receipt_path.write_bytes(receipt_bytes)
    _replace_resource(index, "receipt", receipt_bytes)
    index["workspace_id"] = _rewrite_index(output, index)

    with pytest.raises(ArtifactError, match=message):
        verify_execution_workspace(**_verification_arguments(output, release, index))
