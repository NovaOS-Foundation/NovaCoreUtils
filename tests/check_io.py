#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify the documented deviations independently. Keep original differential failures."""
import json, sys
from pathlib import Path
if not __debug__:
    raise SystemExit("Assertions required")
base=Path(sys.argv[1])/"io"
names=set()
for f in base.glob("od-*/results.json"):
    report=json.loads(f.read_text())
    name=f.parent.name.rsplit("-",1)[0]
    assert name not in names
    names.add(name)
    failures=[r for r in report["tests"] if r.get("pass_",r.get("pass")) is False]
    assert report["failures"]==len(failures)
    if name=="od-regressions":
        assert sorted(r["closed_mask"] for r in failures)==[1,5]
        assert report["unexpected_failures"]==0
        assert all(r["nova_safety_pass"] and r["args"][0]=="-" for r in failures)
    elif name=="od-io":
        assert len(failures)==1 and failures[0]["args"][0]=="-j1" and failures[0]["status"]==[1,1]
        i=report["tests"].index(failures[0])
        def stream(program,fd):
            return (f.parent/f"{i}.{program}.{fd}").read_bytes()
        assert stream("nova","stderr")==stream("gnu","stderr")
        assert stream("nova","stdout")!=stream("gnu","stdout")
        lines=stream("nova","stdout").splitlines()
        original=(f.parent/"input").read_bytes()
        assert original==bytes(range(256))*128
        assert int(lines[-1],8)==len(original)+1
        data=bytearray()
        for line in lines[:-1]:
            address,*words=line.split()
            assert int(address,8)==len(data)+1
            for word in words:
                data.extend(int(word,8).to_bytes(2,"little"))
        assert data==original
    else:
        assert not failures
assert names=={"od-regressions","od-options","od-read-faults","od-close-faults","od-io"}
print("Three known GNU differences retained. Nova output checked independently.")
