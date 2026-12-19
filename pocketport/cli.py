"""PocketPort command-line interface: observed work, never fake conversion."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from .aaa import compatibility, detect_engine, inspect_executable, research_game
from .discovery import search_repositories
from .assets import PROFILES, optimize
from .build import build_project, manifest_path, report_project, test_project
from .environment import doctor
from .demo import run_original_demo
from .inventory import inventory, sha256, write_json
from .nup import inspect_nup, NupError
from .skyrim.bsa import inspect_bsa, BSAError
from .skyrim.tes5 import inspect_plugin, TES5Error
from .skyrim.dds import convert_dds, DDSError
from .skyrim.scene import convert_plugin, read_scene, SceneError
from .skyrim.nif import convert_nif, decode_mesh, NIFError
from .skyrim.converter import convert_game, ConversionError
from .skyrim.fixture import generate as generate_fixture
from .skyrim.texture_gpu import convert_t3x, DDSError as GPUDDSError
from .planning import choose
from .source_port import inspect_source, port_project, verify_port
from .source_audit import inspect_source_project
from .port_assessment import assess_project, load_controls, control_coverage
from .build_diagnostics import diagnose_file
from .field_lab import analyze_frames, audit_field_manifest
from .performance import diagnose as perf_diagnose, compare as perf_compare
from .session_performance import analyze_session
from .scene_integrity import audit_pack, compare_events
from .fsm_compile import compile_file as compile_fsm_file
from .mesh_lod import simplify as mesh_lod
from .geometry_budget import compact_mesh, budget_file as texture_budget_file
from .port_build import native_build, package_native
from .screens import load_profile, assess_profile, write_header
from .translation import parse, verify_host, write_c
from .resource_pack import build_pack, verify_pack
from .residency import analyze_residency
from .legacy_probe import inspect_legacy
from .mips_lift import lift_file
from .mips_memory import lift_memory_file
from .psx_pipeline import fixture as psx_fixture, prepare_psx
from .recipes import run_recipe
from .frontier import platform_matrix, route as frontier_route, probe as frontier_probe, rpf_header, rage_inventory, obj_to_ppmg
from .ppc_block import lift_file as lift_ppc_file
from .ppc_memory import lift_file as lift_ppc_memory
from .isa_blocks import lift_file as lift_isa_file, ISAS
from .image_map import image_map, extract_code
from .retro_blocks import lift_file as lift_retro_file, ISAS as RETRO_ISAS
from .port_workflow import investigate, record_attempt, project_status, proof_gate
from subprocess import TimeoutExpired
from .community import catalog, inspect_local, preflight
from .community_qa import azahar_test, luma_snapshot
from .community_native import stereo_shift, rt64_build
from .reconstruction import reconstruct_ds
from .updater import check_update, update
from . import function_project as fp
from .asset_lz4 import encode_asset
from .mips_relocate import relocate_file as relocate_mips

ROOT = Path(__file__).resolve().parent.parent


def _project_source(args: argparse.Namespace) -> tuple[Path, dict]:
    p = Path(args.manifest)
    return manifest_path(p)


def run(args: argparse.Namespace) -> dict:
    if args.cmd == "mips-relocate":
        return relocate_mips(args.input,args.manifest,args.out)
    if args.cmd == "asset-lz4":
        return encode_asset(args.input,args.out)
    if args.cmd == "lift-function":
        return fp.lift_file(args.input,args.out,args.isa,args.abi,args.base,args.entry,args.endian)
    if args.cmd == "function-project":
        return fp.create(args.input,args.out,isa=args.isa,abi=args.abi,base=args.base,entry=args.entry,
                         endian=args.endian,ram_base=args.ram_base,ram_bytes=args.ram_bytes,
                         image=args.ram_image,args=args.arg,expected=args.expect,steps=args.steps)
    if args.cmd == "executable-project":
        from .executable import create
        return create(args.input,args.out,indirect_targets=args.indirect_target,args=args.arg,expected=args.expect,steps=args.steps,services=args.ppa_services,asset=args.asset)
    if args.cmd == "function-build":
        return fp.build(args.project,native=args.native,trusted=args.execute_trusted_build,timeout=args.timeout)
    if args.cmd == "pack-audit":
        return audit_pack(Path(args.contract), Path(args.manifest), Path(args.root))
    if args.cmd == "scene-compare":
        return compare_events(Path(args.reference), Path(args.candidate), args.tolerance_ms)
    if args.cmd == "check-update":
        return check_update(ROOT)
    if args.cmd == "update":
        return update(ROOT)
    if args.cmd == "reconstruct-ds":
        return reconstruct_ds(args.checkout, args.out, game=args.game, runtime_only=args.runtime_only, trusted=args.execute_trusted_tools, timeout=args.timeout)
    if args.cmd == "stereo-shift":
        return stereo_shift(args.depth, args.convergence, args.separation, slider=args.slider)
    if args.cmd == "rt64-build":
        return rt64_build(args.cmake, args.source, args.toolchain, args.out, trusted=args.execute_trusted_tools, timeout=args.timeout)
    if args.cmd == "azahar-test":
        return azahar_test(args.binary, args.app, args.sequence, args.out, elf=args.elf, trusted=args.execute_trusted_tools, timeout=args.timeout)
    if args.cmd == "luma-snapshot":
        return luma_snapshot(args.bridge, args.out, trusted=args.execute_trusted_tools, timeout=args.timeout)
    if args.cmd == "community-tools":
        return catalog(args.platform)
    if args.cmd == "community-inspect":
        return inspect_local(args.tool, Path(args.root))
    if args.cmd == "community-preflight":
        return preflight()
    if args.cmd == "investigate":
        return investigate(Path(args.input), args.target, args.source, args.game, args.max_files)
    if args.cmd == "project-note":
        return record_attempt(Path(args.journal), args.id, args.stage, args.outcome, args.summary, args.evidence)
    if args.cmd == "project-status":
        return project_status(Path(args.journal))
    if args.cmd == "proof-gate":
        return proof_gate(Path(args.manifest))
    if args.cmd == "image-map":
        return image_map(Path(args.file))
    if args.cmd == "extract-code":
        return extract_code(Path(args.file), Path(args.out), args.segment, args.offset, args.count)
    if args.cmd == "lift-retro":
        return lift_retro_file(Path(args.file), Path(args.out), args.isa)
    if args.cmd == "frontier-platforms":
        return platform_matrix()
    if args.cmd == "frontier-route":
        return frontier_route(args.source, args.target, has_source=args.has_source)
    if args.cmd == "frontier-probe":
        return frontier_probe(Path(args.file))
    if args.cmd == "rage-rpf":
        return rpf_header(Path(args.file))
    if args.cmd == "rage-inventory":
        return rage_inventory(Path(args.directory), max_files=args.max_files)
    if args.cmd == "mesh-obj":
        return obj_to_ppmg(Path(args.file), Path(args.out))
    if args.cmd == "lift-isa":
        return lift_isa_file(Path(args.file), Path(args.out), args.isa)
    if args.cmd == "lift-ppc64":
        return lift_ppc_file(Path(args.file), Path(args.out), 64)
    if args.cmd == "lift-ppc-memory":
        return lift_ppc_memory(Path(args.file), Path(args.out), args.bits)
    if args.cmd == "lift-ppc32":
        return lift_ppc_file(Path(args.file), Path(args.out))
    if args.cmd == "run-recipe":
        return run_recipe(Path(args.manifest), Path(args.source), Path(args.cache), trusted=args.execute_trusted_tools)
    if args.cmd == "psx-fixture":
        return {"status": "owned-fixture-generated", "code_bytes": psx_fixture(Path(args.output)), "output": args.output}
    if args.cmd == "prepare-psx":
        return prepare_psx(Path(args.file), Path(args.out), args.code_bytes)
    if args.cmd == "lift-mips-memory":
        return lift_memory_file(Path(args.file), Path(args.out), args.endian)
    if args.cmd == "lift-mips":
        return lift_file(Path(args.file), Path(args.out), args.endian)
    if args.cmd == "inspect-legacy":
        return inspect_legacy(Path(args.file), args.format)
    if args.cmd == "pack-resources":
        return build_pack(Path(args.manifest), Path(args.out))
    if args.cmd == "verify-resource-pack":
        return verify_pack(Path(args.pack))
    if args.cmd == "residency-budget":
        return analyze_residency(Path(args.manifest))
    if args.cmd == "doctor":
        return doctor()
    if args.cmd == "mesh-lod":
        return mesh_lod(args.file,args.out,args.tool,args.triangles,args.error,args.execute_trusted_tools)
    if args.cmd == "mesh-compact":
        return compact_mesh(Path(args.file),Path(args.out))
    if args.cmd == "texture-budget":
        return texture_budget_file(Path(args.manifest))
    if args.cmd == "fsm-compile":
        return compile_fsm_file(Path(args.file),Path(args.out))
    if args.cmd == "perf-diagnose":
        reserve={k:v for k,v in (("heap_free_kb",args.heap_reserve),("linear_free_kb",args.linear_reserve),("vram_free_kb",args.vram_reserve)) if v is not None}
        return perf_diagnose(Path(args.csv),args.target_fps,reserve)
    if args.cmd == "perf-session":
        return analyze_session(Path(args.csv), args.target_fps, args.lifecycle_budget_ms)
    if args.cmd == "perf-compare":
        return perf_compare(Path(args.before),Path(args.after),args.target_fps)
    if args.cmd == "profile-frames":
        return analyze_frames(Path(args.csv), target_fps=args.target_fps)
    if args.cmd == "field-audit":
        return audit_field_manifest(Path(args.manifest))
    if args.cmd == "diagnose-build":
        return diagnose_file(Path(args.log))
    if args.cmd == "port-assess":
        return assess_project(Path(args.source), target=args.target,
                              controls=load_controls(Path(args.controls)) if args.controls else None)
    if args.cmd == "control-coverage":
        return control_coverage(load_controls(Path(args.controls)), args.target)
    if args.cmd == "source-audit":
        return inspect_source_project(Path(args.directory), target=args.target,
                                      max_files=args.max_files)
    if args.cmd == "inspect-source":
        data = inspect_source(Path(args.source))
        if args.out:
            write_json(Path(args.out), data)
            return {"report": str(Path(args.out).resolve()),
                    "source_files": data["files"]["source_files"],
                    "findings": len(data["findings"]),
                    "status": data["status"]}
        return data
    if args.cmd == "port":
        return port_project(Path(args.source), Path(args.out),
                            target=args.target, adapter=args.adapter,
                            copy_assets=args.copy_assets)
    if args.cmd == "verify-port":
        return verify_port(Path(args.workspace))
    if args.cmd == "port-build":
        return native_build(Path(args.workspace),
                            execute_trusted_build=args.execute_trusted_build,
                            timeout=args.timeout)
    if args.cmd == "port-package":
        return package_native(Path(args.workspace), Path(args.out),
                              redistribution_authorized=args.redistribution_authorized)
    if args.cmd == "screen-assess":
        profile = load_profile(Path(args.profile))
        evidence = None
        if args.evidence:
            source = Path(args.evidence)
            if source.is_symlink() or not source.is_file() or source.stat().st_size > 8192:
                raise ValueError("Invalid screen evidence JSON")
            evidence = json.loads(source.read_text(encoding="utf-8"))
        return assess_profile(profile, evidence)
    if args.cmd == "screen-header":
        return write_header(Path(args.out), load_profile(Path(args.profile)))
    if args.cmd == "detect-engine":
        return detect_engine(Path(args.directory), max_files=args.max_files)
    if args.cmd == "inspect-executable":
        return inspect_executable(Path(args.file))
    if args.cmd == "research":
        return research_game(args.game)
    if args.cmd == "discover-ports":
        if args.live:
            return search_repositories(args.game, limit=args.limit)
        entry = research_game(args.game)
        return {"game": entry["game"], "status": entry["status"],
                "known_ports": entry.get("known_ports", []),
                "sources": entry.get("sources", []),
                "discovery_scope": entry["discovery_scope"]}
    if args.cmd == "compatibility":
        return compatibility(Path(args.directory), args.target,
                             available_application_bytes=args.application_bytes)
    if args.cmd == "demo":
        return run_original_demo(Path(args.out))
    if args.cmd == "inspect-nup":
        return inspect_nup(Path(args.file))
    if args.cmd == "skyrim-inspect-bsa":
        return inspect_bsa(Path(args.file))
    if args.cmd == "skyrim-inspect-plugin":
        return inspect_plugin(Path(args.file))
    if args.cmd == "skyrim-convert-dds":
        return convert_dds(Path(args.file), Path(args.out))
    if args.cmd == "skyrim-convert-scene":
        return convert_plugin(Path(args.file), Path(args.out),
                              cell_id=(int(args.cell_id, 0) if args.cell_id else None))
    if args.cmd == "skyrim":
        if args.skyrim_cmd == "test-scene":
            return generate_fixture(Path(args.output))
        if args.skyrim_cmd == "convert":
            return convert_game(Path(args.game_dir), Path(args.output),
                                cell_id=int(args.cell, 0),
                                max_instances=args.max_instances,
                                triangle_limit=args.triangle_limit)
        raise ValueError("Unknown Skyrim subcommand")
    if args.cmd == "skyrim-convert-texture":
        return convert_t3x(Path(args.file), Path(args.out), max_dimension=args.max_dimension)
    if args.cmd == "skyrim-convert-nif":
        return convert_nif(Path(args.file), Path(args.out))
    if args.cmd == "skyrim-validate-mesh":
        p = Path(args.file)
        if p.is_symlink() or not p.is_file() or p.stat().st_size > 300000:
            raise NIFError("Invalid or oversized PPMG mesh")
        mesh = decode_mesh(p.read_bytes())
        return {"status":"valid","vertices":len(mesh.vertices),
                "triangles":len(mesh.triangles)}
    if args.cmd == "skyrim-validate-scene":
        path = Path(args.file)
        if path.is_symlink() or path.stat().st_size > 50000:
            raise ValueError("Scene file invalid or exceeds 50 KB cap")
        return {"status": "valid", "scene": read_scene(path.read_bytes())}
    if args.cmd == "hash":
        p = Path(args.file)
        if not p.is_file() or p.is_symlink():
            raise ValueError(f"Missing or symlinked regular file: {p}")
        return {"path": str(p.resolve()), "sha256": sha256(p), "bytes": p.stat().st_size}
    if args.cmd == "inspect":
        data = inventory(Path(args.directory), max_files=args.max_files)
        if args.out:
            write_json(Path(args.out), data)
        return data
    if args.cmd == "manifest":
        data = inventory(Path(args.directory), max_files=args.max_files)
        data["game"] = args.game
        data["target"] = args.target
        write_json(Path(args.out), data)
        return {"manifest": str(Path(args.out).resolve()), "file_count": data["file_count"], "sha256": sha256(Path(args.out))}
    if args.cmd == "init":
        dest = Path(args.directory).resolve()
        if dest.exists() and any(dest.iterdir()):
            raise ValueError("Destination is not empty. Refusing to overwrite user files.")
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "work-private").mkdir(exist_ok=True)
        (dest / "output").mkdir(exist_ok=True)
        (dest / ".gitignore").write_text("work-private/\noutput/\n*.3ds\n*.cia\n*.nup\n*.sav\n", encoding="utf-8")
        doc = {"schema_version": 1, "game": args.game, "target": args.target,
               "asset_root": "work-private", "evidence": {}, "state": "identified-only"}
        write_json(dest / "project.json", doc)
        return {"workspace": str(dest), "manifest": str(dest / "project.json"),
                "note": "Private game files belong in work-private/; no source/game compatibility is assumed."}
    if args.cmd == "plan":
        target = args.target
        if args.evidence:
            evidence_path = Path(args.evidence)
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        else:
            evidence = {}
        result = choose(evidence, target)
        result["investigated_directory"] = str(Path(args.directory).resolve())
        return result
    if args.cmd == "scaffold":
        dest = Path(args.destination)
        if dest.exists() and any(dest.iterdir()):
            raise ValueError("Refusing to overwrite existing scaffold directory")
        shutil.copytree(ROOT / "templates" / "3ds-homebrew", dest, dirs_exist_ok=True)
        return {"destination": str(dest.resolve()), "target": "Nintendo 3DS",
                "status": "source scaffold copied; build NOT executed"}
    if args.cmd == "translate":
        ir = parse(Path(args.program).read_text(encoding="utf-8"))
        header, code = write_c(ir, Path(args.out))
        return {"function": ir.name, "instructions": len(ir.body), "header": str(header),
                "code": str(code), "status": "C source generated; not a machine binary or compiled executable"}
    if args.cmd == "verify-ir":
        program = parse(Path(args.program).read_text(encoding="utf-8"))
        return verify_host(program)
    if args.cmd == "optimize":
        root, doc = _project_source(args)
        if "asset_root" not in doc:
            raise ValueError("Manifest missing asset_root. Source-port project has no image asset pipeline.")
        return optimize(root / doc["asset_root"], Path(args.out), args.profile, args.encode_3ds)
    if args.cmd == "build":
        return build_project(Path(args.manifest), "console" if args.console else "host")
    if args.cmd == "test":
        return test_project(Path(args.manifest), "host" if args.host else "console")
    if args.cmd == "report":
        result = report_project(Path(args.manifest))
        if args.out:
            write_json(Path(args.out), result)
        return result
    raise ValueError(f"Command not implemented: {args.cmd}")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pocketport", description="Evidence-first Nintendo 3DS porting framework")
    commands = p.add_subparsers(dest="cmd", required=True)
    reloc=commands.add_parser("mips-relocate",help="Relocate an explicit MIPS32 overlay with resolved symbols")
    reloc.add_argument("input")
    reloc.add_argument("manifest")
    reloc.add_argument("--out",required=True)
    lz4=commands.add_parser("asset-lz4",help="Encode a resource for the native bounded LZ4 streaming cache")
    lz4.add_argument("input")
    lz4.add_argument("--out",required=True)
    def number(x): return int(x,0)
    for command,help_text in (("lift-function","Decode raw CPU code and generate C99 with a control-flow report"),
                              ("function-project","Generate a buildable guest-function project with RAM inputs")):
        lift=commands.add_parser(command,help=help_text)
        lift.add_argument("input")
        lift.add_argument("--out",required=True)
        lift.add_argument("--isa",required=True,choices=("arm64","x86-64","mips32"))
        lift.add_argument("--abi",choices=("aapcs64","sysv","win64","o32"))
        lift.add_argument("--base",type=number,default=0x1000)
        lift.add_argument("--entry",type=number)
        lift.add_argument("--endian",choices=("big","little"),default="big")
        if command=="function-project":
            lift.add_argument("--ram-base",type=number,default=0x8000)
            lift.add_argument("--ram-bytes",type=number,default=65536)
            lift.add_argument("--ram-image")
            lift.add_argument("--arg",type=number,action="append",default=[])
            lift.add_argument("--expect",type=number)
            lift.add_argument("--steps",type=number,default=100000)
    exe=commands.add_parser("executable-project",help="Load fixed-address ELF64/PE64 and discover reachable code")
    exe.add_argument("input")
    exe.add_argument("--out",required=True)
    exe.add_argument("--indirect-target",type=number,action="append",default=[])
    exe.add_argument("--arg",type=number,action="append",default=[])
    exe.add_argument("--expect",type=number)
    exe.add_argument("--steps",type=number,default=100000)
    exe.add_argument("--ppa-services",action="store_true",help="Enable explicit PPA trap ABI, not an OS syscall ABI")
    exe.add_argument("--asset",help="Embed one read-only file for the PPA service ABI")
    fb=commands.add_parser("function-build",help="Build and execute host or cross-compile native function project")
    fb.add_argument("project")
    fb.add_argument("--native",action="store_true")
    fb.add_argument("--execute-trusted-build",action="store_true")
    fb.add_argument("--timeout",type=int,default=300)
    pack_audit = commands.add_parser("pack-audit", help="Verify local pack ABI, required assets, headers and hashes")
    for name in ("contract", "manifest", "root"):
        pack_audit.add_argument(name)
    trace = commands.add_parser("scene-compare", help="Compare ordered instrumented scene events and timing")
    trace.add_argument("reference")
    trace.add_argument("candidate")
    trace.add_argument("--tolerance-ms", type=int, default=0)
    commands.add_parser("check-update", help="Check the official Git revision (network, no local changes)")
    commands.add_parser("update", help="Explicitly fast-forward a clean official main checkout")
    reconstruction = commands.add_parser("reconstruct-ds", help="Build reviewed DarkSouls3DS runtime or private game adaptation")
    reconstruction.add_argument("checkout")
    reconstruction.add_argument("out")
    mode = reconstruction.add_mutually_exclusive_group(required=True)
    mode.add_argument("--game")
    mode.add_argument("--runtime-only", action="store_true")
    reconstruction.add_argument("--execute-trusted-tools", action="store_true")
    reconstruction.add_argument("--timeout", type=int, default=3600)
    st = commands.add_parser("stereo-shift", help="Calculate bounded symmetric stereo pixel shifts")
    for name in ("depth", "convergence", "separation"):
        st.add_argument(name, type=float)
    st.add_argument("--slider", type=float, default=1.0)
    rt = commands.add_parser("rt64-build", help="Build reviewed existing RT64-3DS game CMake project")
    for name in ("cmake", "source", "toolchain", "out"):
        rt.add_argument(name)
    rt.add_argument("--timeout", type=int, default=900)
    rt.add_argument("--execute-trusted-tools", action="store_true")
    az = commands.add_parser("azahar-test", help="Run reviewed MCP-Azahar sequence in an isolated session")
    for name in ("binary", "app", "sequence", "out"):
        az.add_argument(name)
    az.add_argument("--elf")
    az.add_argument("--timeout", type=int, default=120)
    az.add_argument("--execute-trusted-tools", action="store_true")
    lu = commands.add_parser("luma-snapshot", help="Capture authorized console QA snapshot via existing remote bridge")
    lu.add_argument("bridge")
    lu.add_argument("out")
    lu.add_argument("--timeout", type=int, default=30)
    lu.add_argument("--execute-trusted-tools", action="store_true")
    community = commands.add_parser("community-tools", help="List community integration candidates")
    community.add_argument("--platform", choices=("any", "ps1", "n64", "xbox360"), default="any")
    inspect_community = commands.add_parser("community-inspect", help="Hash local upstream metadata without execution")
    inspect_community.add_argument("tool")
    inspect_community.add_argument("root")
    commands.add_parser("community-preflight", help="Discover installed tool executable paths")
    inv = commands.add_parser("investigate", help="Generate structured, read-only port investigation tasks")
    inv.add_argument("input")
    inv.add_argument("--target", required=True)
    inv.add_argument("--source", default="auto")
    inv.add_argument("--game")
    inv.add_argument("--max-files", type=int, default=5000)
    note = commands.add_parser("project-note", help="Record a unique immutable operator-reported attempt")
    note.add_argument("journal")
    note.add_argument("--id", required=True)
    note.add_argument("--stage", required=True)
    note.add_argument("--outcome", required=True)
    note.add_argument("--summary", required=True)
    note.add_argument("--evidence")
    status = commands.add_parser("project-status", help="Read recorded attempt history")
    status.add_argument("journal")
    gate = commands.add_parser("proof-gate", help="Require same-build emulator and hardware evidence packets")
    gate.add_argument("manifest")
    im = commands.add_parser("image-map", help="Map bounded ELF, PE, DOL, 3DSX, XBE, NSO, NRO and PBP")
    im.add_argument("file")
    ex = commands.add_parser("extract-code", help="Extract an explicitly named file-backed code range")
    ex.add_argument("file")
    ex.add_argument("--segment", required=True)
    ex.add_argument("--offset", type=lambda x:int(x,0), required=True)
    ex.add_argument("--count", type=lambda x:int(x,0), required=True)
    ex.add_argument("--out", required=True)
    retro = commands.add_parser("lift-retro", help="Translate scoped SM83 or Thumb register/flag operations")
    retro.add_argument("file")
    retro.add_argument("--isa", choices=RETRO_ISAS, required=True)
    retro.add_argument("--out", required=True)
    commands.add_parser("frontier-platforms", help="Multi-platform research profiles")
    fr = commands.add_parser("frontier-route", help="Plan a source-to-destination investigation")
    fr.add_argument("source")
    fr.add_argument("target")
    fr.add_argument("--has-source", action="store_true")
    fp = commands.add_parser("frontier-probe", help="Read-only multi-platform header probe")
    fp.add_argument("file")
    rpf = commands.add_parser("rage-rpf", help="Inspect RPF archive header, without extraction")
    rpf.add_argument("file")
    rage = commands.add_parser("rage-inventory", help="Inventory private RAGE assets and archive headers")
    rage.add_argument("directory")
    rage.add_argument("--max-files", type=int, default=10000)
    obj = commands.add_parser("mesh-obj", help="Convert strict triangular OBJ to PPMG")
    obj.add_argument("file")
    obj.add_argument("--out", required=True)
    isa = commands.add_parser("lift-isa", help="Translate a documented ARM32/ARM64/x86/x64 register subset to C99")
    isa.add_argument("file")
    isa.add_argument("--isa", choices=ISAS, required=True)
    isa.add_argument("--out", required=True)
    p64 = commands.add_parser("lift-ppc64", help="Translate scoped 64-bit PowerPC register operations")
    p64.add_argument("file")
    p64.add_argument("--out", required=True)
    pm = commands.add_parser("lift-ppc-memory", help="Translate bounded PPC32/PPC64 scalar RAM operations")
    pm.add_argument("file")
    pm.add_argument("--bits", choices=(32,64), type=int, required=True)
    pm.add_argument("--out", required=True)
    ppc = commands.add_parser("lift-ppc32", help="Translate scoped big-endian PPC32 GPR block to C99")
    ppc.add_argument("file")
    ppc.add_argument("--out", required=True)
    commands.add_parser("doctor", help="Discover installed toolchains without changing your system")
    mips = commands.add_parser("lift-mips", help="Generate C99 for a bounded register-only MIPS-I block")
    mips.add_argument("file")
    mips.add_argument("--out", required=True)
    mips.add_argument("--endian", choices=("little", "big"), required=True)
    recipe = commands.add_parser("run-recipe", help="Execute an explicitly trusted resumable file conversion recipe")
    recipe.add_argument("manifest")
    recipe.add_argument("--source", required=True)
    recipe.add_argument("--cache", required=True)
    recipe.add_argument("--execute-trusted-tools", action="store_true")
    fixture_psx = commands.add_parser("psx-fixture", help="Generate the original synthetic PS-X EXE benchmark")
    fixture_psx.add_argument("output")
    prepare = commands.add_parser("prepare-psx", help="Generate C99 for a bounded PS-X EXE code region")
    prepare.add_argument("file")
    prepare.add_argument("--out", required=True)
    prepare.add_argument("--code-bytes", required=True, type=int)
    mem = commands.add_parser("lift-mips-memory", help="Generate C99 for a scoped MIPS-I block with RAM and load delays")
    mem.add_argument("file")
    mem.add_argument("--out", required=True)
    mem.add_argument("--endian", choices=("little", "big"), required=True)
    legacy = commands.add_parser("inspect-legacy", help="Read-only PS-X EXE, N64 and DOL header inspection")
    legacy.add_argument("file")
    legacy.add_argument("--format", choices=("auto", "psx", "n64", "dol"), default="auto")
    pack = commands.add_parser("pack-resources", help="Build a deterministic indexed local resource pack")
    pack.add_argument("manifest")
    pack.add_argument("--out", required=True)
    verify_pack_cmd = commands.add_parser("verify-resource-pack", help="Verify pack structure and payload checksums")
    verify_pack_cmd.add_argument("pack")
    residency = commands.add_parser("residency-budget", help="Analyze declared scene and transition memory budgets")
    residency.add_argument("manifest")
    ml = commands.add_parser("mesh-lod",help="Generate a protected visual LOD using a trusted meshoptimizer adapter")
    ml.add_argument("file")
    ml.add_argument("--out",required=True)
    ml.add_argument("--tool",required=True)
    ml.add_argument("--triangles",type=int,required=True)
    ml.add_argument("--error",type=float,default=.01)
    ml.add_argument("--execute-trusted-tools",action="store_true")
    mc = commands.add_parser("mesh-compact",help="Deduplicate exact static PPMG vertices preserving ordered triangle attributes")
    mc.add_argument("file")
    mc.add_argument("--out",required=True)
    tb = commands.add_parser("texture-budget",help="Estimate texture payload and required-first residency selection")
    tb.add_argument("manifest")
    fs = commands.add_parser("fsm-compile",help="Compile an explicit state/event table to scoped C99 dispatch")
    fs.add_argument("file")
    fs.add_argument("--out",required=True)
    pd = commands.add_parser("perf-diagnose",help="Identify measured bottleneck candidates and next experiments")
    pd.add_argument("csv")
    pd.add_argument("--target-fps",type=int,choices=(20,30,60),default=30)
    pd.add_argument("--heap-reserve",type=float)
    pd.add_argument("--linear-reserve",type=float)
    pd.add_argument("--vram-reserve",type=float)
    ps = commands.add_parser("perf-session", help="Analyze repeated gameplay cycles and lifecycle latency")
    ps.add_argument("csv")
    ps.add_argument("--target-fps", type=int, choices=(20,30,60), default=30)
    ps.add_argument("--lifecycle-budget-ms", type=float, default=1000)
    pc = commands.add_parser("perf-compare",help="Compare matched-phase telemetry captures")
    pc.add_argument("before")
    pc.add_argument("after")
    pc.add_argument("--target-fps",type=int,choices=(20,30,60),default=30)
    profile = commands.add_parser("profile-frames", help="Analyze measured per-frame CSV from an actual run (no capture performed)")
    profile.add_argument("csv")
    profile.add_argument("--target-fps", type=int, choices=(30, 60), default=30)
    field = commands.add_parser("field-audit", help="Check native 3DSX hash and same-build evidence references (no gameplay observation)")
    field.add_argument("manifest")
    diag = commands.add_parser("diagnose-build",help="Classify real compiler/linker log lines without running them")
    diag.add_argument("log")
    pa = commands.add_parser("port-assess", help="Structured game source and controls compatibility report")
    pa.add_argument("source")
    pa.add_argument("--target",choices=("old3ds","new3ds"),default="new3ds")
    pa.add_argument("--controls",help="Optional verified required-actions JSON")
    cc = commands.add_parser("control-coverage",help="Analyze explicitly declared gameplay control accessibility")
    cc.add_argument("controls")
    cc.add_argument("--target",choices=("old3ds","new3ds"),default="old3ds")
    audit = commands.add_parser("source-audit", help="Read-only detailed C/C++ platform API audit")
    audit.add_argument("directory")
    audit.add_argument("--target", choices=("old3ds","new3ds"), default="new3ds")
    audit.add_argument("--max-files",type=int,default=2500)
    source = commands.add_parser("inspect-source", help="Bounded static inspection of a real C/C++ game project")
    source.add_argument("source")
    source.add_argument("--out", help="Write complete JSON findings to disk, print concise summary")
    port = commands.add_parser("port", help="Copy authorized game source to an isolated, reviewable 3DS adaptation workspace")
    port.add_argument("source")
    port.add_argument("--out", required=True)
    port.add_argument("--target", choices=("old3ds","new3ds"), default="new3ds")
    port.add_argument("--adapter", choices=("none","edgar-sdl2","abbaye-native-3ds"), default="none",
                      help="Apply only a named, reviewed source change")
    port.add_argument("--copy-assets", action="store_true",
                      help="Copy locally licensed game assets under bounded input limits")
    verify_port_cmd = commands.add_parser("verify-port", help="Validate source copy and all adapted file SHA-256 hashes")
    verify_port_cmd.add_argument("workspace")
    port_build_cmd = commands.add_parser("port-build", help="Explicitly run trusted imported native 3DS Makefile")
    port_build_cmd.add_argument("workspace")
    port_build_cmd.add_argument("--execute-trusted-build", action="store_true",
                                help="Authorize execution of imported game Makefile")
    port_build_cmd.add_argument("--timeout", type=int, default=300)
    port_pkg = commands.add_parser("port-package", help="Bundle valid native 3DSX plus complete corresponding source")
    port_pkg.add_argument("workspace")
    port_pkg.add_argument("--out", required=True)
    port_pkg.add_argument("--redistribution-authorized", action="store_true",
                          help="Confirm all asset, sound, code redistribution rights before packaging")
    screens = commands.add_parser("screen-assess", help="Assess a validated 3DS dual-screen/input profile")
    screens.add_argument("profile")
    screens.add_argument("--evidence", help="Optional independently verified evidence flags JSON")
    header = commands.add_parser("screen-header", help="Generate compile-time 3DS UI layout config")
    header.add_argument("profile")
    header.add_argument("--out", required=True)
    engine = commands.add_parser("detect-engine", help="Detect read-only engine-family candidates")
    engine.add_argument("directory")
    engine.add_argument("--max-files", type=int, default=5000)
    exe = commands.add_parser("inspect-executable", help="Read-only ELF/PE architecture inspection")
    exe.add_argument("file")
    research = commands.add_parser("research", help="Query curated offline AAA investigation entries")
    research.add_argument("game")
    ports = commands.add_parser("discover-ports", help="Curated or optional public GitHub port discovery")
    ports.add_argument("game")
    ports.add_argument("--live", action="store_true", help="Search public GitHub metadata")
    ports.add_argument("--limit", type=int, default=5)
    comp = commands.add_parser("compatibility", help="Investigate engine evidence and memory gaps")
    comp.add_argument("directory")
    comp.add_argument("--target", choices=("old3ds", "new3ds"), default="new3ds")
    comp.add_argument("--application-bytes", type=int, help="User-measured process application RAM")
    demo = commands.add_parser("demo", help="Exercise integrated original game inspect->plan->translate->optimize->build->test")
    demo.add_argument("--out", required=True)
    nupcmd = commands.add_parser("inspect-nup", help="Read-only authenticated NUP v1 header and package index")
    nupcmd.add_argument("file")
    sk_bsa = commands.add_parser("skyrim-inspect-bsa", help="Skyrim 2011 BSA v104 safe index inspection")
    sk_bsa.add_argument("file")
    sk_esm = commands.add_parser("skyrim-inspect-plugin", help="Limited TES5 STAT/CELL/REFR scanner")
    sk_esm.add_argument("file")
    sk_dds = commands.add_parser("skyrim-convert-dds", help="Convert DXT1 DDS to RGB565 intermediate")
    sk_dds.add_argument("file")
    sk_dds.add_argument("--out", required=True)
    sk_scene = commands.add_parser("skyrim-convert-scene", help="Serialize authentic TES5 static placements to PPSC")
    sk_scene.add_argument("file")
    sk_scene.add_argument("--out", required=True)
    sk_scene.add_argument("--cell-id", help="Cell FormID decimal or 0x hexadecimal")
    skyrim = commands.add_parser("skyrim", help="Skyrim LE/SE local conversion pipeline")
    sk_cmd = skyrim.add_subparsers(dest="skyrim_cmd", required=True)
    sk_fixture = sk_cmd.add_parser("test-scene", help="Original reproducible 3D test scene and SD-card folder")
    sk_fixture.add_argument("--output",required=True)
    sk_convert = sk_cmd.add_parser("convert", help="Convert one authentic cell and static NIF from local Skyrim files")
    sk_convert.add_argument("--game-dir", required=True)
    sk_convert.add_argument("--cell", required=True, help="TES5 cell FormID (decimal or 0xhex)")
    sk_convert.add_argument("--target", choices=("new3ds",), default="new3ds")
    sk_convert.add_argument("--output", required=True)
    sk_convert.add_argument("--max-instances", type=int, default=128)
    sk_convert.add_argument("--triangle-limit", type=int, default=1024)
    sk_tex = commands.add_parser("skyrim-convert-texture", help="Convert BC1/BC3 DDS to PICA200 tex3ds .t3x")
    sk_tex.add_argument("file")
    sk_tex.add_argument("--out", required=True)
    sk_tex.add_argument("--max-dimension",type=int,choices=(32,64,128,256),default=128)
    sk_nif = commands.add_parser("skyrim-convert-nif", help="Convert limited static BSTriShape NIF to PPMG")
    sk_nif.add_argument("file")
    sk_nif.add_argument("--out", required=True)
    sk_mesh = commands.add_parser("skyrim-validate-mesh", help="Validate a PPMG v1 geometry package")
    sk_mesh.add_argument("file")
    sk_verify = commands.add_parser("skyrim-validate-scene", help="Validate PPSC scene package without execution")
    sk_verify.add_argument("file")
    hashcmd = commands.add_parser("hash", help="SHA-256 hash an existing file")
    hashcmd.add_argument("file")
    inspect = commands.add_parser("inspect", help="Read-only file inventory and signature identification")
    inspect.add_argument("directory")
    inspect.add_argument("--max-files", type=int, default=5000)
    inspect.add_argument("--out")
    manifest = commands.add_parser("manifest", help="Write read-only asset inspection manifest with hashes")
    manifest.add_argument("directory")
    manifest.add_argument("--out", required=True)
    manifest.add_argument("--game", default="Unknown game")
    manifest.add_argument("--target", choices=("old3ds", "new3ds"), default="new3ds")
    manifest.add_argument("--max-files", type=int, default=5000)
    init = commands.add_parser("init", help="Create a new isolated game working directory")
    init.add_argument("directory")
    init.add_argument("--game", required=True)
    init.add_argument("--target", choices=("old3ds", "new3ds"), default="new3ds")
    plan = commands.add_parser("plan", help="Route selection gated by independently supplied evidence JSON")
    plan.add_argument("directory")
    plan.add_argument("--target", choices=("old3ds", "new3ds"), default="new3ds")
    plan.add_argument("--evidence", help="JSON with verified, explicit boolean route evidence")
    scaffold = commands.add_parser("scaffold", help="Copy original Nintendo 3DS project without building")
    scaffold.add_argument("destination")
    translate = commands.add_parser("translate", help="Compile PocketPort IR v1 to C99 (NOT arbitrary CPU instructions)")
    translate.add_argument("program")
    translate.add_argument("--out", required=True)
    verify = commands.add_parser("verify-ir", help="Compile generated host C and compare against the IR interpreter")
    verify.add_argument("program")
    optimize_cmd = commands.add_parser("optimize", help="Prepare PNGs; optionally invoke real tex3ds")
    optimize_cmd.add_argument("manifest")
    optimize_cmd.add_argument("--out", required=True)
    optimize_cmd.add_argument("--profile", choices=sorted(PROFILES), default="balanced")
    optimize_cmd.add_argument("--encode-3ds", action="store_true")
    build = commands.add_parser("build", help="Compile original source-port game using host C compiler or devkitARM")
    build.add_argument("manifest")
    target = build.add_mutually_exclusive_group(required=True)
    target.add_argument("--host", action="store_true")
    target.add_argument("--console", action="store_true")
    test = commands.add_parser("test", help="Run deterministic host game regressions; never invent emulator tests")
    test.add_argument("manifest")
    testgroup = test.add_mutually_exclusive_group(required=True)
    testgroup.add_argument("--host", action="store_true")
    testgroup.add_argument("--console", action="store_true")
    report = commands.add_parser("report", help="Make a truthful evidence classification report")
    report.add_argument("manifest")
    report.add_argument("--out")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        data = run(args)
    except (OSError, KeyError, ValueError, RuntimeError, AssertionError, TimeoutExpired,
            BSAError, TES5Error, DDSError, SceneError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(data, indent=2, sort_keys=True))
    if "returncode" in data and data["returncode"] != 0:
        return 1
    return 0
