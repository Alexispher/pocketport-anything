# Development milestones

The README panel counts completed items in each named track, with equal weight per item. It measures this explicitly scoped checklist, not instruction coverage, arbitrary game compatibility, or an estimate of time remaining. A checked item refers only to the documented scope. Add or change milestones openly as scope evolves. Update the checklist and run `python scripts/render_progress.py`; CI checks that the panel matches this file.

v0.6.0 function-level evidence: [three-ISA host, native build and Azahar](https://github.com/Alexispher/pocketport-anything/actions/runs/50485826139). The graphics milestone now explicitly measures reusable native pools and materials rather than arbitrary foreign engine adaptation. Physical hardware remains UNVERIFIED_ON_HW.

Baseline evidence: [host, native and Azahar CI](https://github.com/Alexispher/pocketport-anything/actions/runs/50446681794) · [native scene CI](https://github.com/Alexispher/pocketport-anything/actions/runs/50446681971).

## Source engineering

[Technical scope](PORTING_ASSESSMENT.md)

- [x] Bounded source and build inspection
- [x] Platform and control coverage assessment
- [x] Isolated workspace and hash verification
- [x] Trusted native build and compiler diagnostics
- [ ] End-to-end adaptation of an existing substantial game

## Asset pipeline

[Technical scope](CONVERSION_RECIPES.md)

- [x] Image preparation
- [x] Native T3X conversion
- [x] FFmpeg media recipes
- [x] Indexed resource packs and integrity checks
- [ ] Engine-specific material and animation conversion

## Runtime & memory

[Technical scope](RESOURCE_PIPELINE.md)

- [x] Portable runtime and budget accounting
- [x] Indexed pack reader
- [x] Resource residency and cache planning
- [x] Native world and entity scheduling
- [ ] Physical-device memory and streaming profiles

## Scene integrity

[Technical scope](SCENE_INTEGRITY.md)

- [x] Engine-independent asset contract
- [x] Pack header, version and hash audit
- [x] Generation-safe native scene gate
- [x] Semantic event comparison
- [ ] Integration of all four components into an external engine

## Performance engineering

[Technical scope](PERFORMANCE_ENGINEERING.md)

- [x] Frame telemetry diagnostics
- [x] Matched-phase comparisons
- [x] Native draw and visibility helpers
- [x] Required-first streaming and session analysis
- [ ] Measured per-game performance improvements

## Native graphics & controls

[Technical scope](DUAL_SCREEN.md)

- [x] Native dual-screen framebuffer ownership
- [x] Portable input and touch state machine
- [x] Native original game frontend
- [x] Reusable native vertex pools, texture packing and ordered material batching
- [ ] Physical-device display and touch evidence

## MIPS translation

[Technical scope](FUNCTION_PIPELINE.md) · [PS1 integration](PSX_INTEGRATION.md)

- [x] Scoped register and control-flow lifting
- [x] Guest memory and delayed-load handling
- [x] Owned PS-X EXE to native build pipeline
- [ ] Complete target executable ABI and service coverage
- [ ] Substantial guest program integration

## ARM64 translation

[Technical scope](FUNCTION_PIPELINE.md)

- [x] Bounded instruction subset to C99
- [x] Owned multi-ISA fixture coverage
- [x] Broad scalar instruction, guest memory, flags and function control-flow semantics
- [ ] Executable ABI and external service integration
- [ ] Substantial guest program integration

## x86-64 translation

[Technical scope](FUNCTION_PIPELINE.md)

- [x] Bounded instruction subset to C99
- [x] Owned multi-ISA fixture coverage
- [x] Broad scalar instruction, guest memory, flags and function control-flow semantics
- [ ] Executable ABI and external service integration
- [ ] Substantial guest program integration

## Native delivery

[Technical scope](FUNCTION_PIPELINE.md) · [Evidence](VALIDATION.md)

- [x] Host regression pipeline
- [x] Native devkitARM artifact pipeline
- [x] Automated Azahar launch and input smoke
- [ ] Physical Old/New 3DS execution evidence
- [ ] Full-game delivery and progression evidence
