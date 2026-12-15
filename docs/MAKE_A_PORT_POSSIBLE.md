# PPA — How to make a port possible

December 2026. Maintainer-supplied research survey of recent third-party ports, public reports and repositories. Several are proofs of concept. The reports below have not been independently reproduced or re-audited by PPA in this documentation update. Source links are research leads, not endorsements, licenses or PPA compatibility claims.

## 1. Principle

PPA asks **which route and fidelity level could make the game run?** Do not stop at a speculative "impossible" verdict. Report the highest actually evidenced level, the next experiment and concrete blockers. Where native routes remain unvalidated, remote streaming is a separate fallback candidate when a compatible host, client, game service and network exist. It is never guaranteed for every title and is never a native port. If no route has been demonstrated, report N0, not N1.

## 2. Third-party precedents

| Game | Target | Reported method | Reported status |
| --- | --- | --- | --- |
| [Dark Souls Remastered](https://frvr.com/blog/news/dark-souls-comes-to-3ds-in-new-homebrew-port-and-it-looks-as-scruffy-as-youd-expect/) | Old 3DS | Native runtime, custom Citro3D/PICA200 renderer, local-copy converter | Reported proof of concept; low FPS, heavily reduced textures |
| [Hollow Knight](https://github.com/silviognotti/HK3DS/wiki) | 3DS; HD reported for New 3DS only | Custom engine; reportedly 480 scenes converted from user-owned data | Reported complete map coverage; fixes ongoing |
| [GTA III / Vice City / Liberty City Stories](https://github.com/Epic0522/REGTA-3DSPort-Complete/wiki) | New 3DS | re3/reVC reverse-engineering base; converted PS2 data for LCS | Reported playable with FPS drops |
| [GTA IV](https://github.com/kabba536/Grand-Theft-Auto-IV-Native-Port-Nintendo-Switch/wiki) | Switch | Static recompilation of Xbox 360 edition | Reported private test build |
| [GTA V](https://www.tomshardware.com/video-games/nintendo/you-can-now-play-gta-v-natively-on-a-nintendo-switch-thanks-to-unofficial-homebrew-port-game-runs-at-30-fps-but-requires-a-jailbroken-overclocked-switch) | Modified Switch | Reported PC-engine adaptation with reduced settings | Reported approximately 30 FPS on modified/overclocked Switch; not 3DS evidence |
| [Remote game streaming](https://www.hardwareluxx.de/index.php/news/software/spiele/70477-cloudgaming-auf-altem-handheld-geforce-now-auf-dem-new-nintendo-3ds.html) | New 3DS | Kasumi client / GeForce NOW | Reported working for supported remote games; not arbitrary-title or native execution |
| [Resident Evil 4](https://gbatemp.net/posts/10908685/) | 3DS | Lighter Zeebo edition | Reported very low FPS on Old 3DS |
| [Halo: Combat Evolved](https://frvr.com/blog/news/halo-combat-evolved-is-coming-to-nintendo-3ds-and-im-blinded-by-its-majesty/) | New 3DS | Original Xbox decompilation/reconstruction route | Reported 20–30 FPS; incomplete |
| [World of Warcraft (classic)](https://frvr.com/blog/news/world-of-warcraft-is-now-fully-playable-on-sega-dreamcast-as-console-players-everywhere-wait-for-an-official-port/) | Dreamcast | Custom port | Reported playable |
| Morrowind | Dreamcast | Custom port | Reported in progress; separate direct source needed |
| Silksong | 3DS | No route identified in supplied survey | No port identified in that survey; not an exhaustive absence claim |

Additional repository leads from the supplied [Trendshift listing](https://trendshift.io/repositories/374071): Silent Hill 2, Morrowind, Persona 3 Portable, Stardew Valley, Zelda A Link to the Past, Minish Cap, Ocarina of Time and Mario Kart 64. Listings are not proof of playable ports. Inspect each project's actual source, revision, license, releases and device evidence.

## 3. Reusable engineering patterns

1. Compare source editions and investigate the lightest suitable one (RE4 Zeebo, LCS PS2, original Halo CE). A different edition may change content or gameplay, so record deviations.
2. Reuse licensed reverse engineering, decompilation and recompilation work (re3/reVC, Halo, zeldaret, GTA IV research). Public availability does not establish redistribution rights.
3. Develop a native runtime and a host-side asset converter for authorized local copies (Hollow Knight and Dark Souls as reported examples).
4. Reduce scope deliberately and reversibly: cutscenes, selected modes/maps, draw distance, textures and optional visual effects. Never silently remove core gameplay or collision.
5. Maintain independent Old/New 3DS hardware profiles, including standard and higher-quality variants when measurements justify them.
6. Use the bottom screen for HUD, maps, touch input and keyboard when appropriate, with physical controls where possible.
7. Stream world areas and reload resources within measured RAM/VRAM limits; protect collision and loading correctness.
8. Establish one playable vertical slice first, then extend representative areas and features.
9. Evaluate remote video streaming separately if native routes remain blocked.

## 4. Router algorithm (engineering procedure, not a new executable router)

1. Identify the exact game and list PC, console, mobile and handheld editions, revisions, data formats and available rights.
2. Discover existing ports, source code, decompilations, recompilers and open engines. Inspect license, pin a revision, inspect dependencies and reproduce a trusted build before reusing code.
3. Compare source editions by measured complexity, content fidelity, data convertibility and available adapters. Choose the lightest suitable edition, not merely the smallest disk size.
4. Evaluate routes in this default order: native source port; decompilation plus native rendering layer; custom runtime plus converter; static recompilation; separate remote streaming. An existing verified port may precede all of these. A clearly labeled native demake is a valid custom-runtime option. Reorder when concrete evidence justifies it.
5. Build an Old/New target budget: measured available application RAM, heap and linear memory, VRAM (6 MiB physical on 3DS, not all necessarily available to the application), geometry, texture residency, SD throughput, CPU and GPU frame time. Set explicit reserve margins.
6. Implement a vertical slice with input, movement, collision and at least one meaningful interaction. Build and run on the destination; record performance and correctness.
7. Increase fidelity and content with reversible cuts, regression tests and explicit failure criteria. Do not equate more assets or higher FPS with correctness.
8. Record source/build revision, commands, hashes, target model, emulator version, FPS/frame time, memory, crashes, visual/input reference comparison and the next experiment.

Use existing commands: `investigate`, `frontier-route`, `discover-ports`, `source-audit`, `plan`, `run-recipe`, `pack-resources`, `residency-budget`, `port-build`, `profile-frames`, `project-note`, `project-status` and `proof-gate`. See [Port workflow](PORT_WORKFLOW.md). These are real components; a fully automatic edition-selection router is backlog.

## 5. Fidelity levels

Record outcome type separately (native port, engine reconstruction, demake, or remote streaming), evidence source, tested content, omissions and device. These levels are not a replacement for the existing validation/evidence gates.

| Level | Definition |
| --- | --- |
| N0 | No route independently validated yet; state next experiment |
| N1 | Working remote streaming of a specific game under documented conditions; not native |
| N2 | Native playable vertical slice, one meaningful area |
| N3 | Native playable build with substantial documented cuts |
| N4 | Complete playable scope with documented cuts |
| N5 | Faithful, stable gameplay relative to the stated reference edition and tested scope |

N1 and N2–N5 are distinct delivery modes. Never claim a streaming result proves native execution. A build or screenshot alone cannot qualify as N2. Each report records achieved level, target level, evidence, omissions and the next experiment.

## External recompilation first

Prefer maintained, license-compatible external recompilers and existing decompilations to expanding PPA's minimal lifters into a universal CPU translator. Use XenonRecomp, N64Recomp and ps3recomp through reviewed private recipes when applicable; see `docs/EXTERNAL_RECOMPILERS.md`. Preserve the internal lifters as scoped reference tests and fallbacks. Generated code still needs native runtime, API, graphics and memory adaptation plus device validation. The adapter and example recipes are documented in [External recompilers](EXTERNAL_RECOMPILERS.md).

## 6. Backlog (priority order)

1. A dedicated `router.py` with fidelity-level assessments and measured per-target budgets.
2. A game-edition catalogue with source provenance and comparative resource measurements.
3. Verified source/decomp/recomp discovery, pinned revisions, license checks and reproducible build evidence.
4. Reusable SDL2/GL adaptation layer for Citro3D; review actual [SDL 3DS support](https://wiki.libsdl.org/SDL3/README-n3ds/raw) and supported API versions.
5. Asset converters for ETC1 textures, mesh decimation, audio and area streaming; reuse existing conversion recipes and validate target texture formats.
6. Reusable bottom-screen UI template (extend the existing dual-screen system).
7. Separate streaming client/server integration (N1 fallback, not native execution).
8. CI native devkitARM builds, Azahar boot/screenshots, frame-time measurement and physical device evidence. Native compilation already exists; automatic Azahar validation and real gameplay remain pending.

## 7. REA + PPA: a practical demake and port workflow

[REA (Reverse Engineer Anything)](https://github.com/morluto/rea) can be used as an upstream reverse-engineering aid, subject to its actual provider, architecture and tooling support. PPA is the downstream porting engineering companion: it turns recovered, reviewed behavior and authorized resources into destination-oriented tasks, native code, resource budgets and evidence. This is a complementary workflow, not a claim of a new official integration or automatic commercial-game conversion.

| REA-assisted investigation | PPA adaptation |
| --- | --- |
| Identify executable, architecture, functions, data structures and call graph | Inspect input, map segments, select target profile and choose a documented route |
| Recover relevant behavior and testable interfaces | Implement a small portable subsystem with scoped lifters or native C/C++ |
| Identify renderer, input, audio, filesystem and timing dependencies | Replace platform-specific APIs with reviewed native 3DS components |
| Investigate asset formats and scene boundaries | Convert authorized local data, package resources, measure residency |
| Establish reference behavior and test vectors | Compile, compare, profile, record failures, and validate on the destination |

Start with one game loop, one room, movement/collision and one interaction. Reuse recovered logic only where verified and permitted. For a demake, explicitly define what survives: mechanics, controls, progression, art direction and target scope. Use original or properly licensed code/assets where required; never upload proprietary game data, recovered code without redistribution rights, keys or firmware. Do not mistake a clean-room reconstruction or demake for the original executable running natively.

Suggested agent instruction:

> Use REA to investigate the authorized source build and recover the minimum behavior needed for the first playable slice. Use PocketPort Anything to evaluate routes, adapt the runtime to Nintendo 3DS, convert local resources, implement the dual-screen controls, compile and test. Preserve previous work and report the highest evidenced fidelity level and next executable experiment. Do not fabricate results or stop at an unsupported impossibility claim.

Example PPA workflow (replace placeholders with real authorized paths; commands require the relevant SDK/tools and manifests):

```sh
pocketport investigate /private/game --source ps1 --target new3ds
pocketport frontier-route ps1 new3ds
pocketport project-note /private/notes --id slice-001 --stage adapt --outcome partial --summary "Record the actual recovered behavior and unresolved dependencies"
pocketport project-status /private/notes
pocketport proof-gate /private/evidence/gate.json
```

## 8. Honesty and real limits

- Use "no validated route yet" with the next experiment when evidence is insufficient; report genuine measured constraints without hiding them.
- Never label remote streaming as a native port.
- Follow PPA's validation ladder; compile, execute, measure and independently compare behavior.
- Use authorized local copies and respect licenses; no proprietary game assets in Git.
- Many precedents are incomplete or proofs of concept. Reported New 3DS requirements for demanding GTA/Halo examples are not universal hardware impossibility proofs.
- Streaming depends on a compatible client, remote PC/server/service, network and available game.
- A third-party report is not a PPA benchmark or proof that the same technique works on another platform.
- No PPA GTA IV/V, Dark Souls, Halo, Hollow Knight or other complete commercial game port is established by this manual.

## Sources

The following URLs were supplied by the maintainer; individual claims above remain attributed and independently unverified in this update.

- [Dark Souls Remastered](https://frvr.com/blog/news/dark-souls-comes-to-3ds-in-new-homebrew-port-and-it-looks-as-scruffy-as-youd-expect/)
- [Hollow Knight](https://github.com/silviognotti/HK3DS/wiki)
- [GTA III / Vice City / Liberty City Stories](https://github.com/Epic0522/REGTA-3DSPort-Complete/wiki)
- [GTA IV](https://github.com/kabba536/Grand-Theft-Auto-IV-Native-Port-Nintendo-Switch/wiki)
- [GTA V](https://www.tomshardware.com/video-games/nintendo/you-can-now-play-gta-v-natively-on-a-nintendo-switch-thanks-to-unofficial-homebrew-port-game-runs-at-30-fps-but-requires-a-jailbroken-overclocked-switch)
- [Remote game streaming](https://www.hardwareluxx.de/index.php/news/software/spiele/70477-cloudgaming-auf-altem-handheld-geforce-now-auf-dem-new-nintendo-3ds.html)
- [Resident Evil 4](https://gbatemp.net/posts/10908685/)
- [Halo: Combat Evolved](https://frvr.com/blog/news/halo-combat-evolved-is-coming-to-nintendo-3ds-and-im-blinded-by-its-majesty/)
- [World of Warcraft (classic)](https://frvr.com/blog/news/world-of-warcraft-is-now-fully-playable-on-sega-dreamcast-as-console-players-everywhere-wait-for-an-official-port/)
- [SDL 3DS notes](https://wiki.libsdl.org/SDL3/README-n3ds/raw)
- [Trendshift repository leads](https://trendshift.io/repositories/374071)
- [REA](https://github.com/morluto/rea)
