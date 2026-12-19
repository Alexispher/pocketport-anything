# Active target consolidation (unreleased)

- 268/268 host tests passed (local: 11.093s; CI: 14.237s). 36 exclusive cases retired; generic format tests preserved, and two net additional neutral regression cases.
- Eight historical v0.6.0 release artifacts remain unchanged; seven distribution targets are maintained on main.
- [Active CI run 50490025734](https://github.com/Alexispher/pocketport-anything/actions/runs/50490025734): host, native and emulator jobs succeeded. All seven distribution targets built and passed Azahar smoke gates, plus the neutral source harness compiled as an internal build check. PSX host result: rc=0, result=42; MIPS32 LZ4: PASS. Original release evidence is preserved below.

---

# Current release evidence — v0.6.0 Native Function Pipeline

- Local host suite: 302 tests passed.
- [Function delivery checkpoint CI](https://github.com/Alexispher/pocketport-anything/actions/runs/50485826139): host, native and Azahar succeeded for three generated function projects plus existing fixtures.
- [MIPS/LZ4 checkpoint CI](https://github.com/Alexispher/pocketport-anything/actions/runs/50485408414): host, native and emulator succeeded.
- Physical console: `UNVERIFIED_ON_HW`.
- The archived release records the exact published commit, CI runs, artifact hashes and release payload.

---

# Historical release evidence — v0.5.0 Universal Frontier

Performance Engineering PR #18, tested revision `60bbda4b5d61775b4ff732e38c45c013c6c645c7`: **Verified:** 237/237 host regression tests passed, all three performance-helper fixture checks passed on the host, and devkitARM compiled and packaged the native performance fixture. [CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648) · [Download performance.3dsx artifact](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648/artifacts/16919657716). The artifact has not been executed on hardware or in an emulator; real per-game FPS gains remain unmeasured.

Unzipped performance.3dsx SHA-256: `60e6c99775c2a5a8796bd401f52e7e21c78a292c577ed345de5326e40a4b6327`.

External recompiler adapter revision `8c6457118f795b08f8c4527517887d1148342daa`: [CI run 49619889672](https://github.com/Alexispher/pocketport-anything/actions/runs/49619889672) host job passed all 227 tests, including three synthetic adapter contract tests. Native fixture job in 49619889672 was still running when this entry was recorded. Real upstream recompilation and device gameplay remain unverified.

Follow-up PR #17 (implementation revision `5cfc12ef6e0b006ea72559ae7e3b1b3e7bd1a4b9`): [CI run 49618594867](https://github.com/Alexispher/pocketport-anything/actions/runs/49618594867) passed 224/224 host tests and native fixture build. Emulator and hardware gameplay remain unverified. The port precedents manual records external reports, not PPA observations.

Tested implementation revision: `abaef2b0763a9a07aa318e1e2e5a7adc7ecb2555`, merged in PR #16 as `954a62407f0e706b6bd2fb2cb1e57aa9ab7c08e6`. Subsequent release metadata changes are not the tested implementation hash.

| Evidence | Result |
| --- | --- |
| [Host and native CI](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590) | 220/220 unit/integration tests passed |
| Original host benchmark | Nine PASS checks: ARM32, ARM64, x86, x86-64, PPC32, PPC64, SM83, Thumb, PPC64 RAM |
| Native build | devkitARM linked and packaged PSX and Frontier fixtures; 3DSX magic checked |
| Azahar | Not independently executed |
| Old/New 3DS hardware | Not independently executed |
| Full commercial game | Not demonstrated |
| Code coverage percentage | Not measured for this revision |

Artifacts (CI retention applies):

- [Frontier 3DSX](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590/artifacts/16917696069): SHA-256 of unzipped frontier.3dsx `ba18640be052a843f31d3afc3b2149fce71a947806cb479c0f7b82e0c1e2d0fe`.
- [PSX fixture 3DSX](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590/artifacts/16917651032): SHA-256 of unzipped benchmark.3dsx `386db5d6d8fec95f3e816c8d0d02822671594f622f276d4ff7ee751886d31356`.

The test failure in the intermediate PPC memory revision was a Python fixture name-shadowing bug; corrected before the successful run. Do not substitute host benchmark results for native runtime observation.

---

# Release v0.2 — observed validation ledger

**Observed in the implementation environment on November 11, 2026:** Python 3.13.5, Pillow 12.3.0, GCC through `/usr/bin/cc`, Linux host; Nintendo 3DS toolchain (`arm-none-eabi-gcc`, `3dsxtool`, `picasso`, `tex3ds`) unavailable. `python -m pocketport doctor` independently confirmed this in the same session.

| Check | Actually executed result |
| --- | --- |
| Python import/syntax | `python -m compileall -q pocketport`: passed |
| Unit/integration suite | `python -m unittest discover -s tests -v`: **24 passed** |
| Scoped PocketPort IR -> C | Host compilation passed and 4 reference vectors matched (including overflow) |
| Original source integration host build | GCC `-std=c99 -Wall -Wextra -Werror` passed, real executable generated |
| Historical deterministic integration regression | Four deterministic scenarios passed, |
| Portable runtime | Compiled and executed native C test of memory budgets, input mapping, path validation and scoring |
| Original assets | Two images processed successfully with Pillow; intermediate PNGs, not `.t3x` |
| Integrated demo | `python -m pocketport demo --out ...` completed inventory → plan → translation → assets → GCC build → gameplay regression → report |
| Hardware `tex3ds` output | **Not executed; `tex3ds` unavailable** |
| devkitARM native 3DS build | **Not executed; required toolchain unavailable** |
| Azahar emulator launch | **Not executed** |
| Physical Old/New 3DS hardware | **Not executed** |
| Full commercial game port | **Not attempted or claimed** |

The host executable checksum is available in the generated `build-host/build-evidence.json`, and the generated unified demo report records commands, intermediate output and evidence hashes. Local ephemeral logs and binaries are omitted from the public source ZIP. Cross-compilation and emulator/hardware validation must be run before any console-ready release claim. Actual 3DS evidence level is L0 for this original game: identified, not compiled for 3DS.
