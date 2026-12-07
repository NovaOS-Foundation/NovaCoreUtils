#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Recognise only the recorded historical help discrepancy. Keep the failing test result."""
import gzip, json, sys
from pathlib import Path

p=Path(sys.argv[1])/"host"
status=json.loads((p/"inputs.json").read_text())
with gzip.open(p/"cut.jsonl.gz") as stream:
    cases=[json.loads(row) for row in stream]
failed=sorted((row["locale"],row["args"]) for row in cases if row["ok"] is not True)
expected=sorted((lang,[arg]) for lang in ("fr","FR-ca","fr-Latn-FR") for arg in ("--help","--he"))
if status["od_status"]!=0 or status["cut_status"]!=1 or len(cases)!=1998 or failed!=expected:
    raise SystemExit("Unexpected result. Inspect the original reports.")
print("Historical CUT predicate still fails in exactly six cases. Run cut_versions.py separately.")
