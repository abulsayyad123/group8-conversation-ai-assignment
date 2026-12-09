"""Run tests and scenarios, saving actual evidence in a directory you choose."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from tools.provenance import ROOT, source_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("var/verification"))
    parser.add_argument("--label", default="local", help="Execution context, e.g. local or BITS-Prayogshala")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    commands = [
        ("unittest.txt", [sys.executable, "-m", "unittest", "discover", "-v"]),
        ("evaluation.txt", [sys.executable, "-m", "tools.evaluate", "--runs", "5",
                            "--output", str(output / "results.json"),
                            "--transcripts", str(output / "transcripts.txt")]),
    ]
    exits = {}
    for filename, command in commands:
        result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        (output / filename).write_text(result.stdout, encoding="utf-8")
        print(result.stdout, end="")
        exits[filename] = result.returncode
    manifest = {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "execution_label": args.label, "label_is_user_supplied": True,
                "exit_codes": exits, "passed": all(code == 0 for code in exits.values()),
                **source_identity()}
    (output / "verification.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Evidence saved in {output}")
    return 0 if manifest["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
