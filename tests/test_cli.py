import json
from pathlib import Path

from hl7validator.cli import main

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def test_valid_file_exits_zero(capsys):
    assert main([str(SAMPLES / "valid" / "oru_r01_lab_result.hl7")]) == 0
    assert "PASS" in capsys.readouterr().out


def test_invalid_file_exits_one_and_names_the_field(capsys):
    assert main([str(SAMPLES / "invalid" / "bad_birth_date.hl7")]) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "PID-7" in out


def test_folder_is_searched(capsys):
    assert main([str(SAMPLES)]) == 1
    assert "5 of 16 messages passed" in capsys.readouterr().out


def test_json_output(capsys):
    main(["--json", str(SAMPLES / "invalid" / "missing_pid.hl7")])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["valid"] is False
    assert data[0]["issues"][0]["code"] == "MISSING_SEGMENT"


def test_strict_mode_fails_on_warnings(tmp_path, capsys):
    msg = tmp_path / "warn.hl7"
    msg.write_bytes(
        b"MSH|^~\\&|A|B|C|D|20260115083000||ADT^A04|W1|P|2.5.1\r"
        b"EVN|A04\rPID|1||1234^^^GENHOSP||Doe^Jo\rPV1|1|O\r"
    )
    assert main([str(msg)]) == 0
    assert main(["--strict", str(msg)]) == 1


def test_no_files_exits_two(tmp_path, capsys):
    assert main([str(tmp_path)]) == 2


def test_missing_file_exits_two(tmp_path, capsys):
    assert main([str(tmp_path / "nope.hl7")]) == 2


def test_runs_as_a_module():
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-m", "hl7validator", str(SAMPLES / "valid")],
        capture_output=True, text=True, cwd=SAMPLES.parent,
    )
    assert result.returncode == 0
    assert "5 of 5 messages passed" in result.stdout
