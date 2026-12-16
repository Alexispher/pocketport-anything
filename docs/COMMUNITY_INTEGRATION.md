# Community integration — December 16, 2026

This milestone adds a machine-readable route catalog, local metadata fingerprinting and SDK executable discovery. It does not bundle or execute upstream code. No complete upstream source audit or real integration run is claimed. Review exact revisions, licenses and transitive dependencies before use.

| Tool | Integration type | Scope | Credits |
|---|---|---|---|
| [psx2ctr](https://github.com/CheeserLPC/PSX2CTR) | external-sdk | Static MIPS/GTE recompilation and native PAL; New 3DS first; retain title-specific inputs and overlays. | CheeserLPC; suggested by Daggdroppen |
| [rt64-3ds](https://github.com/oneup03/rt64-3ds) | external-runtime | N64ModernRuntime platform layer; review game patches, RSP/RDP, DSP and dependencies. | oneup03 |
| [3d-skills](https://github.com/oneup03/3D-Skills) | reference | Stereo projection, depth/convergence and HUD guidance; desktop output modes are not portable verbatim. | oneup03 |
| [mcp-azahar](https://www.npmjs.com/package/mcp-azahar) | external-test | Discover actual installed MCP tool schema before testing; no assumed commands. | Otherwise-Owl-5100 |
| [luma-remote](https://github.com/affemitwaffe091/luma3ds-remote) | external-test | Optional isolated LAN only; unencrypted traffic; no automatic firmware installation. | affemitwaffe0 / affemitwaffe091 |
| [n64recomp](https://github.com/N64Recomp/N64Recomp) | existing-recipe | Use existing reviewed recomp-n64 recipe; requires symbols and compatible runtime. | N64Recomp contributors |
| [xenonrecomp](https://github.com/hedge-dev/XenonRecomp) | existing-recipe | Use existing recomp-xenon recipe; no complete ARM11 runtime. | hedge-dev contributors |
| [rea](https://github.com/morluto/rea) | external-analysis | Use existing REA workflow for authorized analysis; discover provider and evidence. | morluto and REA contributors |
| [luma3ds](https://github.com/LumaTeam/Luma3DS) | reference | Optional GDB and Rosalina tooling; GPLv3 firmware remains separate. | LumaTeam |
| [libctru](https://github.com/devkitPro/libctru) | native-dependency | Native ARM11 services via installed SDK. | devkitPro contributors |
| [citro3d](https://github.com/devkitPro/citro3d) | native-dependency | PICA200 native renderer. | devkitPro contributors |
| [citro2d](https://github.com/devkitPro/citro2d) | native-dependency | GPU accelerated 2D and HUD. | devkitPro contributors |
| [3ds-examples](https://github.com/devkitPro/3ds-examples) | reference | Review individual examples and notices before reuse. | devkitPro example authors |

## Workflow

```sh
pocketport community-tools --platform ps1
pocketport community-tools --platform n64
pocketport community-inspect psx2ctr /private/PSX2CTR
pocketport community-preflight
```

For PS1, review the exact PSX2CTR revision, title template and legal disc inputs; build the native PAL separately and compare against PPA reference fixtures. For N64, use the existing N64Recomp recipe, then review RT64-3DS and N64ModernRuntime patches and dependencies before linking. For Xbox 360 use the existing XenonRecomp recipe; ARM11 runtime remains a separate blocker. For stereo, use 3D-Skills as guidance, test left/right parity and slider behavior. For emulator automation, discover MCP-Azahar's actual installed schema and record observed test outputs. For hardware, use stock Luma GDB where possible; Luma3DS Remote is experimental, password and traffic are unencrypted, never expose it outside an isolated trusted LAN or auto-install firmware. Use installed devkitPro libraries, not copied source. Keep original license notices and private game assets outside public Git.

## Acknowledgments

Thank you to oneup03, Otherwise-Owl-5100, affemitwaffe0 (GitHub affemitwaffe091), Daggdroppen, CheeserLPC and all upstream contributors. Community suggestions are not endorsements or proof of integration. The exact request for attribution has not been independently rechecked against the original comments.

## Evidence

New commands are metadata/preflight only; real upstream execution, full CI, emulator and hardware validation pending at commit creation.

## PSX2CTR executable adapter

The existing trusted recipe runner now supports PSX2CTR's documented `lift_ps1.py --config ... --exe ... --out ...` interface. Use `examples/recipes/recomp-psx2ctr.json` after reviewing the actual upstream checkout, Python imports and game config; copy the adapter into your private source workspace. Declare and fingerprint transitive inputs. Only generated C is bundled; the native PAL, disc extraction, overlays and title-specific hooks remain separate steps. The test uses a synthetic stand-in, not the actual upstream lifter.

```sh
pocketport run-recipe examples/recipes/recomp-psx2ctr.json --source /private/ps1-input --cache /private/ps1-cache --execute-trusted-tools
```

## Executable QA adapters

Use the installed, reviewed [mcp-azahar](https://github.com/michvllni/mcp-azahar) binary (michvllni; GPL-3.0-or-later, separate process). The documented launch/sequence/stop CLI is invoked in a unique session with isolated state. Azahar RPC is unauthenticated: isolate the network/firewall before running. Sequence files are trusted inputs and can modify emulator state; keep all outputs private. Exit zero is a sequence result, not gameplay certification. The Luma snapshot adapter invokes the original Python bridge's ping/info/shot commands only, using existing private configuration on an authorized isolated LAN. It never installs firmware, manipulates memory or uploads files.

```sh
pocketport azahar-test /opt/mcp-azahar game.3dsx smoke.json private-qa --elf game.elf --execute-trusted-tools
pocketport luma-snapshot /private/luma3ds-remote/bridge/3ds private-console-qa --execute-trusted-tools
```

Research references: [RT64-3DS port guide](https://github.com/oneup03/rt64-3ds/blob/main/docs/porting-a-game.md), [Donkey Kong 64](https://github.com/oneup03/Donkey-Kong-64-3D), [Banjo](https://github.com/oneup03/BanjoRecomp3D), [Goemon](https://github.com/oneup03/Goemon64Recomp3D), [MCP-Azahar](https://github.com/michvllni/mcp-azahar), [Luma remote](https://github.com/affemitwaffe091/luma3ds-remote). Upstream reports are not PPA validation. New adapter contract tests simulate external calls; real emulator and console tests are pending. Previous PSX2CTR adapter commit passed both host/native and Skyrim CI workflows (49805391561, 49805391681).

## Native N64 build and stereo helpers

`rt64-build` configures and builds an existing reviewed title-specific CMake project with its supplied devkitARM toolchain. Follow oneup03's port guide for N64ModernRuntime patches, generated sources, GameDesc, RSP dispatch and links to `recomp_3ds rt64_3ds`. The adapter does not create those title-specific components. It checks 3DSX magic and hashes artifacts; it is not a full binary validator. `stereo-shift` implements bounded symmetric pixel offsets based on the clip-space geometry explained in oneup03's Dynamic3D skill, not a renderer or depth-sampling controller. Zero slider disables disparity. The default clamp is an engineering test value, not a measured comfort threshold. Test matrix convention, per-eye output, HUD depth and physical slider on console.

```sh
pocketport rt64-build /usr/bin/cmake /private/game/platform/3ds /private/rt64-3ds/cmake/devkitARM-3ds.cmake private-build --execute-trusted-tools
pocketport stereo-shift 8 10 0.05 --slider 0.5
```

Original references: https://github.com/oneup03/3D-Skills/blob/main/dynamic3d/SKILL.md and https://github.com/oneup03/rt64-3ds. No third-party source is bundled. Synthetic build contract and stereo arithmetic tests are included; real runtime link and display tests remain outstanding.

## Real emulator CI gate — December 16, 2026

The owned native performance fixture emits an actual debug marker only when its draw merge, prefetch and visibility checks all pass. The new isolated container job uses michvllni/mcp-azahar 0.1.1 to launch the compiled 3DSX, wait for that marker, capture both screens and press START. It publishes the sequence report and screenshot, not commercial ROMs. No RPC port is exposed. The pinned image is external; a missing image or failed emulator run must fail the job. This gate has not yet been observed at commit creation.

Further independent research leads (not PPA compatibility): [leonzordhue/N64-3DS-Ports](https://github.com/leonzordhue/N64-3DS-Ports) for RT64 title adaptation; [AlexanderV387/n3ds-ports](https://github.com/AlexanderV387/n3ds-ports) for input and screen modes; [LopezTutoriales/OOT-64-3DS-Port-ESP](https://github.com/LopezTutoriales/OOT-64-3DS-Port-ESP/blob/main/docs/3ds-native-speed-research.md) for measured batching and GPU state costs; [zando95/CTR-3D](https://github.com/zando95/CTR-3D) for PS1 native runtime and logging; [EstebanPdN/dusklight-3ds](https://github.com/EstebanPdN/dusklight-3ds) for experimental GameCube source adaptation. Respect each upstream license; no source imported.

### Emulator CI timing correction

The first real run (49818111931) launched Azahar successfully but timed out waiting for a new debug line (exit 3). The upstream sequence only observes new lines; the original fixture emitted its marker once before the sequence could start. The fixture now repeats its actual computed PASS/FAIL marker every 60 VBlanks. Cleanup captures logs and a diagnostic screenshot even on failure. This is a timing hypothesis, not proof of successful emulation; the assertion remains mandatory.

### Input and shutdown correction

Run 49819173978 reached step 3, establishing that the performance marker and screenshot steps passed. START closes the application before the RPC client can release the button, causing connection refusal. The sequence now presses non-exiting A and requires a fresh debug marker from the actual HID handler before capturing the screenshot; the existing container cleanup stops Azahar. The new assertion must pass before the workflow succeeds.
