# Reusable Nintendo 3DS dual-screen runtime

The upper screen is 400x240 logical pixels per eye. The lower touchscreen is
320x240 logical pixels. Framebuffer storage may be rotated; use logical
dimensions for UI coordinates and touch mapping.

| Target | Ownership | Native benchmark |
| --- | --- | --- |
| Top GFX_LEFT | Citro3D scene target | Textured geometry |
| Bottom GFX_LEFT | Citro3D HUD target | Independent diagnostics |

The graphics benchmark uses native vertex pools, scene and HUD render targets
and configurable input. The independent portable UI in `runtime/ui/pp_ui.c`
handles page state, pause, help, bounded events, touch debouncing and physical
alternatives. The reusable Citro2D adapter in `runtime/platform/pp_display_3ds.c`
owns both targets in one C3D frame; integrate it with the selected application.

## Validated screen profile (version 1)

```sh
python -m pocketport screen-assess examples/source-harness/display-profile.json
python -m pocketport screen-header examples/source-harness/display-profile.json --out /tmp/pp_profile.h
make -C examples/graphics-benchmark
```

The profile declares the source and target viewports, touch policy, physical
fallbacks, button bindings, pages, graphics mode and application RAM evidence.
Unknown fields, invalid controls, missing fallbacks, unsupported stereo and
guessed RAM grants are rejected.

The native graphics workflow captures both screens with Azahar. The portable
UI state machine and profile validation are covered independently on the host.
Use the same native binary hash for emulator and physical-device observations.
