import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from test_results.test_harness import TestHarness


def test_update_transient_config_writes_rate_and_disables_other_faults(tmp_path, monkeypatch):
    config_path = tmp_path / "args_transient.json"
    config_path.write_text(
        json.dumps(
            {
                "fault_injection": {
                    "delay_ms": 5,
                    "fail_rate": 50,
                    "error_code": 10,
                    "transient_write_error_rate": 0.0,
                    "short_read_bytes": 128,
                    "short_write_bytes": 256,
                    "permanent_write": True,
                    "drop_writes": True,
                    "silent_corruption": True,
                    "corruption_rate": 0.1,
                }
            },
            indent=2,
        )
    )

    harness = TestHarness(base_dir=tmp_path, results_dir=tmp_path / "results", config_dir=tmp_path)
    monkeypatch.setattr(harness, "reload_fuse_config", lambda: None)

    harness.update_transient_config(config_path, 0.42)

    with open(config_path, "r") as fh:
        config = json.load(fh)

    assert config["fault_injection"]["transient_write_error_rate"] == 0.42
    assert config["fault_injection"]["fail_rate"] == 0
    assert config["fault_injection"]["error_code"] == 0
    assert config["fault_injection"]["delay_ms"] == 0
    assert config["fault_injection"]["short_read_bytes"] == 0
    assert config["fault_injection"]["short_write_bytes"] == 0
    assert config["fault_injection"]["permanent_write"] is False
    assert config["fault_injection"]["drop_writes"] is False
    assert config["fault_injection"]["silent_corruption"] is False
    assert config["fault_injection"]["corruption_rate"] == 0.0
