# Persistent port workflow

The existing CLI remains the engineering interface. No GUI or automatic execution of untrusted files.

## Investigate and resume

    pocketport investigate /private/game --source ps1 --target new3ds --game "Example"
    pocketport project-note /private/notes --id build-001 --stage build --outcome fail --summary "Missing SDK library" --evidence /private/build.log
    pocketport project-status /private/notes

Investigation reports format, source/destination, engine clues, file-backed segments where supported, risk and proposed command argv. It does not execute those commands or infer rights, gameplay or an effort estimate from filenames. For an isolated file it computes SHA-256; directory input is summarized with bounded file categories and engine clues. Scope is local, not automatic online source acquisition. Verify actual source/license, resolve dependencies, then use the existing port/source-audit/build, conversion recipe and residency tooling.

Attempts use unique caller-chosen IDs; existing entries cannot be overwritten by the tool. Notes are private operator-reported history, not a trusted signature or independent observation. Keep journal directory outside public version control. Evidence file bytes are hashed, not copied.

## Proof gate

A gate JSON has schema_version 1 and runs with one entry per environment. Example shape (names are placeholders; supply actual locally recorded evidence):

    {
      "schema_version": 1,
      "runs": [
        {
          "environment": "emulator",
          "field_manifest": "emulator/field.json",
          "telemetry": "emulator/frames.csv",
          "screenshot": "emulator/screen.png",
          "reference_comparison": "emulator/comparison.txt",
          "crash_log": "emulator/crash.txt"
        },
        {
          "environment": "hardware",
          "field_manifest": "hardware/field.json",
          "telemetry": "hardware/frames.csv",
          "screenshot": "hardware/screen.png",
          "reference_comparison": "hardware/comparison.txt",
          "crash_log": "hardware/crash.txt"
        }
      ]
    }

    pocketport proof-gate /private/evidence/gate.json

Both run manifests follow FIELD_TEST_PROTOCOL.md. Each must reference the same structurally mapped 3DSX hash and target, with passing same-build evidence for all core scenarios in the appropriate environment. Each run needs at least 30 sampled frame rows, heap/linear/VRAM telemetry, PNG signature and nonempty comparison and crash-log files. Files are hashed. A crash log may explicitly report no crashes; the gate does not interpret its contents. A PNG signature is not proof of a real screenshot. The CLI exits nonzero when blocked; otherwise it reports ready-for-independent-review, **never playable_verified=true**. Independent review, reference comparison and complete gameplay testing are required. Gate fixtures use synthetic records only.

MCP adds read-only platforms, route, investigate, image_map, project_status and proof_gate; paths remain workspace-confined. Build and test still require deliberate local CLI invocation; do not grant agents uncontrolled execution of untrusted source or tools.
