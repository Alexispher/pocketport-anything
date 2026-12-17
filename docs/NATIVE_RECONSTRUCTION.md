# Native reconstruction — December 16, 2026

Credit: [bukovinianforest / DarkSouls3DS](https://github.com/bukovinianforest/DarkSouls3DS).
The upstream README and Linux build guide document a native Old 3DS runtime, local
Remastered conversion, collision, animation, navigation, scripts, streaming and a
playable work in progress. The documented architecture is a practical alternative
to direct executable translation. This is upstream evidence, not a PPA gameplay result.

PPA now invokes the reviewed local build launcher and upstream distribution verifier.
No upstream source or game assets are copied into PPA. GitHub reports no recognized
repository license; obtain permission or verify applicable terms before reuse or
redistribution. The operator must explicitly trust the checkout and its dependencies.
The launcher may install dependencies via uv; review and isolate before execution.
Use the upstream version-specific devkitPro and citro3d requirements.

```sh
pocketport reconstruct-ds /private/DarkSouls3DS /private/runtime-build --runtime-only --execute-trusted-tools
pocketport reconstruct-ds /private/DarkSouls3DS /private/game-build --game "/private/DARK SOULS REMASTERED" --execute-trusted-tools
```

The output directory must not exist. The upstream build may write intermediate files
inside its checkout. Logs, output and SHA-256 evidence remain private. The wrapper
requires a 3DSX signature and successful upstream verifier; it does not certify
gameplay or full compatibility. Synthetic contract test included; real upstream
execution requires reviewed checkout and dependencies, and full conversion requires
an authorized game installation. For other games choose an existing native
reconstruction first when direct recompilation is not a suitable route.
