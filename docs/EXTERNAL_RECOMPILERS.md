# External recompilation first

PPA's internal machine-code lifters are deliberately small reference and fallback components. Do not expand a universal lifter as the default path when a maintained architecture-specific recompiler or lawful decompilation already exists. Use REA for title-specific recovery of functions, metadata, imports and behaviors; use the appropriate upstream compiler for translation; use PPA for orchestration, native adaptation, resources, memory budgets and proof gates.

## Upstream interfaces and integration

| Provider | Inputs and invocation | Required downstream adaptation |
| --- | --- | --- |
| XenonRecomp | Reviewed title-specific TOML, XEX, jump-table metadata and PPC context header. Run XenonAnalyse separately if needed; invoke XenonRecomp with config and context paths. | Xenon ABI, runtime imports, VMX, Xenos, OS, ARM11-compatible generated code and resource budgets |
| N64Recomp | Reviewed title-specific TOML and matching ELF/function metadata; invoke recompiler with config path. | N64ModernRuntime or independent compatible runtime, RSP/RDP, audio, overlays, timing and 3DS integration |
| ps3recomp | Authorized already-readable ELF; run ppu_loader.py then ppu_lifter.py with function and HLE import metadata. | PPU ABI/TOC, SPU, HLE, RSX, graphics and memory; upstream desktop runtime is not a 3DS backend |

References: [XenonRecomp usage](https://github.com/hedge-dev/XenonRecomp#usage), [N64Recomp](https://github.com/N64Recomp/N64Recomp#how-to-use), [N64ModernRuntime](https://github.com/N64Recomp/N64ModernRuntime), [ps3recomp guide](https://github.com/sp00nznet/ps3recomp/blob/master/docs/GETTING_STARTED.md). Review the exact installed revision's documentation and license. No upstream source code is bundled here.

## Runnable recipe adapter

The existing run-recipe runner expects regular file outputs. scripts/recomp_bundle.py adapts the three directory-producing workflows to one private ZIP of generated code. It uses argument vectors, no implicit shell, bounded output, no symlinks, and requires explicit trust. It does not download, decrypt, compile or execute game code. It is not a sandbox.

1. Prepare a private source directory with an exact reviewed copy of scripts/recomp_bundle.py, the installed upstream binaries/scripts and all game-specific inputs. Preserve required Python modules and tool dependencies. Adjust example paths for your platform; on Windows use actual .exe names where appropriate.
2. Review and pin the upstream revision, license, dependency hashes and all configuration inputs. Replace environment_id in the example recipe with an actual dependency/configuration fingerprint. Explicitly declare every extra input and corresponding argument; do not hide dependencies in the TOML or use mutable external paths.
3. For N64/Xenon, provide a title-specific TOML template. Put @OUTPUT@ in the actual upstream output-directory field as an entire unquoted TOML value. Use named unquoted @ELF@, @XEX@, @TABLES@ etc. tokens for each declared file binding. The adapter quotes absolute paths; all other required title-specific fields must be authored from the exact upstream version. Examples below are fragments, not complete configs.
4. Run a reviewed example recipe with the existing trusted runner.

```toml
# N64 fragment: confirm the actual config keys at the pinned revision.
[input]
elf_path = @ELF@
output_func_path = @OUTPUT@

# Xenon fragment (separate TOML):
[main]
file_path = @XEX@
out_directory_path = @OUTPUT@
switch_table_file_path = @TABLES@
```

```sh
python -m pocketport run-recipe examples/recipes/recomp-n64.json --source /private/recomp-input --cache /private/recomp-cache --execute-trusted-tools
# or recomp-xenon.json / recomp-ps3.json after preparing their inputs
```

The runner hashes the declared files, adapter, tool interpreter and operator-managed environment identity, and can reuse the verified ZIP. It does not automatically hash transitive dynamic dependencies; pin and include those in the environment fingerprint. Use a fresh private cache and inspect generated code before integrating it. The PS3 recipe handles PPU only, not SPU or final HLE table generation. It discards intermediate metadata after bundling the emitted code. Extend recipes for title-specific auxiliary output and upstream variations. No complete title configs or proprietary data are shipped.

The adapter is implemented and has synthetic contract tests using simulated subprocess outputs. Those tests are not execution of the three real upstream tools. Real integration runs with exact authorized inputs, native runtime adaptation, device execution and performance validation remain outstanding. Generated code is private unless redistribution rights are established. Do not treat an upstream desktop port as a working 3DS port.


## Verified host regression

At implementation revision `8c6457118f795b08f8c4527517887d1148342daa`, the host job in [CI run 49619889672](https://github.com/Alexispher/pocketport-anything/actions/runs/49619889672) passed 227/227 tests, including all three synthetic adapter tests. No actual upstream recompiler was run by these tests.
