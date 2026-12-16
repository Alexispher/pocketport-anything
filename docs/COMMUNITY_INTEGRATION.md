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
