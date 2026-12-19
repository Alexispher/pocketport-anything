# Neutral source integration harness

The checked-in IR generates a portable unsigned two-argument routine. The host and
optional native frontend link the same C adapter and check deterministic outputs,
including unsigned wraparound. No game assets or game state are required.

    python -m pocketport build examples/source-harness/project.json --host
    python -m pocketport test examples/source-harness/project.json --host
    python -m pocketport build examples/source-harness/project.json --console

The independent display-profile example exercises profile validation; the actual
native dual-screen, input and PICA200 integration lives in the graphics benchmark.
