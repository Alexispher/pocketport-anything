# Reproducible testing

```sh
python -m unittest discover -s tests -v
python -m compileall -q pocketport
python -m pocketport verify-ir examples/translation-demo/score.ppir
python -m pocketport build examples/source-harness/project.json --host
python -m pocketport test examples/source-harness/project.json --host
python -m scripts.function_smoke
python -m pocketport doctor
```

Host tests exercise source audit, translation and compiled differential semantics,
generic DDS/PPMG codecs, runtime memory/cache, input, geometry and scene integrity.
The integration harness checks actual generated C against repeated reference
vectors with uint32 wraparound. Build logs and hashes are generated locally.

The [native workflow](../.github/workflows/tests.yml) compiles the PSX/LZ4, Frontier,
three translated function targets, graphics and performance artifacts with
devkitARM, plus the neutral source harness as a build check. The emulator job
launches the configured targets with Azahar, records smoke output and captures
screens. Record the exact artifact SHA-256 when collecting physical measurements.

See [validation](VALIDATION.md), [field test protocol](FIELD_TEST_PROTOCOL.md)
and [release evidence](VALIDATION_THIS_RELEASE.md).
