"""Build scoped STM32Cube graphs with the installed Graphify package."""

import argparse
import json
import os
import re
import sys
from collections import Counter
from contextlib import redirect_stderr
from importlib.metadata import version
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import networkx as nx
from graphify.build import build_from_json
from graphify.cluster import cluster, score_all
from graphify.detect import save_manifest
from graphify.export import to_json
from graphify.exporters.html_large import to_large_html
from graphify.extract import extract


VERSIONS = {"F1": "1.8.7", "F4": "1.28.3", "G4": "1.6.3", "H7": "1.13.0"}
CORES = {"F1": "3", "F4": "4", "G4": "4", "H7": "7"}
UTILITY_DIRS = {
    "F1": ("CPU", "Fonts", "Log"),
    "F4": ("CPU", "Fonts", "Log"),
    "G4": ("Fonts", "TRACER_EMB"),
    "H7": ("CPU", "Fonts", "Lcd_Trace"),
}


def dsp_dirs(family):
    if family in ("F1", "G4"):
        return ("Include", "Source")
    return ("Include", "PrivateInclude", "Source", "ComputeLibrary")


PACK = Path("Packs/STMicroelectronics/X-CUBE-ALGOBUILD/1.5.0")
PACK_DSP = PACK / "Middlewares/Third_Party/ARM/DSP"
PACK_TEMPLATES = PACK / "Middlewares/ST/AlgoBuilder/FirmwareTemplate"
C_EXTENSIONS = {".c", ".h", ".cpp", ".hpp"}
INVENTORY_EXTENSIONS = {".s", ".icf", ".ld", ".sct", ".ftl", ".a", ".lib"}
EXCLUDED = {"projects", "bsp", "examples", "example", "tests", "test", "dsp_lib_testsuite"}


def tree(root, relative):
    directory = root / relative
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    return sorted(
        path for path in directory.rglob("*")
        if path.is_file()
        and path.suffix.lower() in C_EXTENSIONS | INVENTORY_EXTENSIONS
        and EXCLUDED.isdisjoint(part.lower() for part in path.relative_to(root).parts)
    )


def inventory(root, package, family):
    cmsis = Path("Drivers/CMSIS")
    device = cmsis / f"Device/ST/STM32{family}xx"
    core_number = CORES[family]
    for name, roots in {
        "HAL / LL": [f"Drivers/STM32{family}xx_HAL_Driver/Inc", f"Drivers/STM32{family}xx_HAL_Driver/Src"],
        "USB Device": ["Middlewares/ST/STM32_USB_Device_Library"],
        "FatFs": ["Middlewares/Third_Party/FatFs/src"],
        "Utilities": [Path("Utilities") / part for part in UTILITY_DIRS[family]],
        "Cube CMSIS-DSP": [cmsis / "DSP" / part for part in dsp_dirs(family)],
    }.items():
        yield name, [path for subroot in roots for path in tree(package, subroot)]
    if family in ("F4", "H7"):
        yield "USB Host", tree(package, "Middlewares/ST/STM32_USB_Host_Library")

    # Cube publishes a parallel CMSIS Include directory. Index the Core copy.
    yield "CMSIS Core", [
        path for path in tree(package, cmsis / "Core/Include")
        if path.name == f"core_cm{core_number}.h" or path.name.startswith("cmsis_")
        or (family != "F1" and path.name == "mpu_armv7.h")
        or (family in ("F4", "H7") and path.name == "cachel1_armv7.h")
    ]
    device_files = tree(package, device / "Include") + tree(package, device / "Source/Templates")
    if family == "F1":
        device_files = [path for path in device_files if "stm32f103xb" in path.name.lower()
                        or path.name in {"stm32f1xx.h", "system_stm32f1xx.c", "system_stm32f1xx.h"}]
    yield "CMSIS Device", device_files

    if family in ("F1", "G4"):
        lib = cmsis / ("Lib" if family == "F1" else "DSP/Lib")
        yield "Cube DSP archives", [path for path in tree(package, lib)
                                   if f"cortexm{core_number}" in path.name.lower()]
    yield "X-CUBE-ALGOBUILD DSP", [
        root / PACK_DSP / "Inc/arm_math.h",
        root / PACK_TEMPLATES / "Inc/ab_fft.h",
        root / PACK_TEMPLATES / "Src/ab_fft.c",
        root / PACK_TEMPLATES / "Inc/ab_signal.h",
        root / PACK_TEMPLATES / "Src/ab_signal.c",
        root / PACK_TEMPLATES / "Inc/ab_sensor_hub.h",
        root / PACK_TEMPLATES / "Inc/ab_libraries.h",
        root / PACK / "CubeMX/templates/ab_math_h.ftl",
        root / PACK / "CubeMX/templates/app_algobuild_h.ftl",
    ]
    archives = [path for path in tree(root, PACK_DSP / "Lib") if f"cortexm{core_number}" in path.name.lower()]
    if archives:
        yield "X-CUBE-ALGOBUILD archives", archives


def add_inventory(extraction, groups, root):
    """Add concrete files Graphify cannot parse and explicit template/startup links."""
    nodes, edges = extraction["nodes"], extraction["edges"]
    files = {}
    for node in nodes:
        source = node.get("source_file")
        if source and node.get("label") == Path(source).name:
            files[(root / source).resolve()] = node["id"]
    for component, paths in groups.items():
        for path in paths:
            if path in files:
                continue
            relative = path.relative_to(root).as_posix()
            files[path] = f"file:{relative}"
            kind = {".s": "assembly", ".ftl": "generator", ".a": "archive", ".lib": "archive"}
            nodes.append({"id": files[path], "label": path.name, "file_type": "code",
                          "source_file": relative, "component": component,
                          "inventory_kind": kind.get(path.suffix.lower(), "file")})

    def connect(source, target, relation, pattern, confidence="EXTRACTED"):
        for line, content in enumerate(source.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            if re.search(pattern, content):
                edges.append({"source": files[source], "target": target, "relation": relation,
                              "confidence": confidence, "source_file": source.relative_to(root).as_posix(),
                              "source_location": f"L{line}"})
                return
        raise ValueError(f"Expected {relation} evidence in {source}")

    math_template = root / PACK / "CubeMX/templates/ab_math_h.ftl"
    app_template = root / PACK / "CubeMX/templates/app_algobuild_h.ftl"
    connect(math_template, files[root / PACK_DSP / "Inc/arm_math.h"], "includes",
            r'^\s*#include\s+"arm_math\.h"')
    for header in ("ab_fft.h", "ab_signal.h"):
        connect(root / PACK_TEMPLATES / "Inc" / header, files[math_template],
                "requires_generated_header_from", r'^\s*#include\s+"ab_math\.h"', "INFERRED")
    connect(root / PACK_TEMPLATES / "Inc/ab_sensor_hub.h", files[app_template],
            "requires_generated_header_from", r'^\s*#include\s+"app_algobuild\.h"', "INFERRED")

    system_init = next(node["id"] for node in nodes if node["label"] == "SystemInit()"
                       and re.search(r"/system_stm32(?:f1|f4|g4|h7)xx\.c$", node.get("source_file", "").replace("\\", "/")))
    for source in groups["CMSIS Device"]:
        if source.suffix.lower() == ".s":
            connect(source, system_init, "references", r"(?i)\b(?:BLX?|LDR)\b.*\bSystemInit\b")


def validate_sources(graph, root, groups, package):
    components = {path: component for component, files in groups.items() for path in files}
    represented = set()
    for row in [*graph.nodes.values(), *[data for _, _, data in graph.edges(data=True)]]:
        source = row.get("source_file")
        if not source:
            continue
        path = (root / source).resolve()
        if path not in components:
            raise ValueError(f"Out-of-scope graph source: {source}")
        row["source_file"] = Path(os.path.relpath(path, package)).as_posix()
        row["component"] = components[path]
        represented.add(path)
    if missing := set(components) - represented:
        raise ValueError(f"Sources absent from graph: {', '.join(str(path) for path in sorted(missing))}")


def community_view(graph, communities, labels):
    membership = {node: cid for cid, members in communities.items() for node in members}
    overview = nx.Graph()
    counts = {}
    partition = {}
    for cid, members in communities.items():
        node = str(cid)
        counts[cid] = len(members)
        partition[cid] = [node]
        overview.add_node(node, label=labels[cid])
    links = Counter(tuple(sorted((membership[a], membership[b])))
                    for a, b in graph.edges if membership[a] != membership[b])
    for (a, b), count in links.items():
        overview.add_edge(str(a), str(b), weight=count, relation=f"{count} cross-community relationships",
                          confidence="AGGREGATED")
    return overview, partition, counts


def report(family, package, groups, graph, communities, cohesion, labels, aggregated, diagnostics):
    f1 = family == "F1"
    core = f"Cortex-M{CORES[family]}"
    device = f"Drivers/CMSIS/Device/ST/STM32{family}xx"
    dsp = "Drivers/CMSIS/DSP"
    usb = "Middlewares/ST/STM32_USB_Device_Library"
    package_scope = (
        "CMSIS device coverage centers on `STM32F103xB`, the selector for STM32F103C8T6. "
        "The target header exposes ADC1/2, DMA1, TIM1–4, USART1–3, SPI1/2, I²C1/2, USB FS device and CAN1. "
        "Confirm pin assignments against the C8T6 package and board. The family HAL/LL also has SDIO and FSMC drivers "
        "for other F1 devices. USB Host middleware is outside this graph's F1 scope."
        if f1 else
        "CMSIS device coverage spans the F4 family. Select the device macro in `stm32f4xx.h` and use matching startup "
        "and linker files. For example, `stm32f401xe.h` exposes USB OTG FS and SDIO. `stm32f429xx.h` also exposes "
        "USB OTG HS, Ethernet, CAN1/2, DCMI, LTDC, DMA2D and FMC. Peripheral and pin availability depend on the "
        "part and package. USB host operation also needs the board's VBUS power and PHY configuration."
    )
    if family == "G4":
        package_scope = ("Station A uses STM32G474VET6 with DRV8302. Select `STM32G474xx` in "
                         "`stm32g4xx.h` to reach `stm32g474xx.h`. The graph includes other G4 parts for reference. "
                         "Check pin routing and peripheral availability for the actual package. "
                         "USB Host disk templates require an external host stack.")
    elif family == "H7":
        package_scope = ("Station C uses STM32H723ZGT6 with DRV8353HR. Select `STM32H723xx` in "
                         "`stm32h7xx.h` to reach `stm32h723xx.h`. Use the single-core Cortex-M7 startup and "
                         "a linker layout matching the target. The wider H7 inventory also includes dual-core variants. "
                         "Check the oscillator, memory placement and DMA cache coherency for the actual board.")
    device_classes = sorted({path.relative_to(package / usb / "Class").parts[0]
                             for path in groups["USB Device"] if (package / usb / "Class") in path.parents} - {"Template"})
    startup_count = sum(path.suffix.lower() == ".s" for path in groups["CMSIS Device"])
    variant = ("`stm32f1xx.h` selects `stm32f103xb.h`. The Arm, GCC and IAR `startup_stm32f103xb.s` "
               "templates reference `SystemInit` in `system_stm32f1xx.c`."
               if f1 else f"`stm32{family.lower()}xx.h` selects the part header. The {startup_count} Arm, GCC and IAR startup "
               f"templates reference `SystemInit`. The graph uses `system_stm32{family.lower()}xx.c` as the default implementation.")
    buckets = {
        "HAL / LL": f"`Drivers/STM32{family}xx_HAL_Driver/Inc` and `Src`",
        "CMSIS Core": f"`Drivers/CMSIS/Core/Include/core_cm{CORES[family]}.h` and compiler support",
        "CMSIS Device": f"`{device}/Include` and `Source/Templates`",
        "USB Device": f"`{usb}/Core` and `Class`",
        "USB Host": "`Middlewares/ST/STM32_USB_Host_Library/Core` and `Class`",
        "FatFs": "`Middlewares/Third_Party/FatFs/src` including `drivers` and `option`",
        "Utilities": ", ".join(f"`Utilities/{part}`" for part in UTILITY_DIRS[family]),
        "Cube CMSIS-DSP": ", ".join(f"`{dsp}/{part}`" for part in dsp_dirs(family)),
        "Cube DSP archives": "`Drivers/CMSIS/Lib/{ARM,GCC,IAR}`" if f1 else "`Drivers/CMSIS/DSP/Lib/{ARM,GCC,IAR}`",
        "X-CUBE-ALGOBUILD DSP": "Pack `Middlewares/Third_Party/ARM/DSP/Inc`, `FirmwareTemplate/{Src,Inc}` and `CubeMX/templates`",
        "X-CUBE-ALGOBUILD archives": "Pack `Middlewares/Third_Party/ARM/DSP/Lib`",
    }
    rows = "\n".join(f"| {name} | {len(paths):,} | {buckets[name]} |" for name, paths in groups.items())
    archives = "\n".join(f"- `{Path(os.path.relpath(path, package)).as_posix()}`"
                         for component, paths in groups.items() if component.endswith("archives") for path in paths)
    top = sorted(communities, key=lambda cid: (-len(communities[cid]), cid))[:10]
    community_rows = "\n".join(f"| {labels[cid]} | {len(communities[cid]):,} | {cohesion[cid]:.4f} |" for cid in top)
    host = ("" if "USB Host" not in groups else "\n- **USB Host** covers the core and Audio, CDC, HID, MSC and MTP classes. "
            "Supply `usbh_conf.h`, connect the `USBH_LL_*` hooks to the HCD and handle VBUS and host processing in the application.")
    utilities = {
        "G4": "include bitmap fonts and serial tracing. Adapt `tracer_emb_conf_template.h` to `tracer_emb_conf.h` with the selected USART or LPUART, pins and interrupt.",
        "H7": "include CPU load measurement, fonts and LCD tracing. Supply `main.h`, RTOS tick and idle hooks, `utilities_conf.h` and the `stm32_lcd.h` drawing interface.",
    }.get(family, "include CPU load measurement, bitmap fonts and LCD logging. CPU support expects the application header and RTOS tick and idle integration. LCD logging expects `lcd_log_conf.h` and a compatible LCD drawing interface. The supplied configuration template contains a placeholder evaluation-board include to replace during integration.")
    math_config = f"It selects `ARM_MATH_CM{CORES[family]}` for this family."
    archive_note = f"The matching {core} archives are inventoried below."
    if family == "H7":
        math_config = "The pack template lacks a Cortex-M7 branch. Supply a compatible M7 math configuration and DSP implementation before using these templates."
        archive_note = "The installed pack has no Cortex-M7 archive. The indexed Cube DSP sources provide a source-build option."
        archives = "No matching Cortex-M7 archives in this scope."
    bench = ""
    if family in ("G4", "H7"):
        bench = (f"\n### BLDC capture integration\n\nUse `startup_stm32{ 'g474' if family == 'G4' else 'h723' }xx.s` for the chosen compiler. "
                 "Trace TIM1 compare triggers into the three ADC1 injected ranks, handle JEOS once per sequence and read TIM2 for timestamps. "
                 "The application supplies `main.h`, the `STM_CAPTURE` callback into `capture_stm`, and the board-specific break and fault wiring. "
                 "The bench recorder and generated board project are outside the library graph.\n")
        if family == "G4":
            bench += "\nThe G474 also exposes CORDIC and FMAC through HAL and LL. These hardware accelerators are separate from CMSIS-DSP software kernels.\n"
    pack_path = Path(os.path.relpath(package.parent / PACK, package)).as_posix()
    view = ("The HTML view has one node per community, with weighted links for relationships between communities. "
            "The full graph is in JSON." if aggregated else "The HTML view renders the full graph.")
    return f"""# STM32Cube {family} V{VERSIONS[family]} codebase summary

[Interactive graph](graph.html) · [Full graph JSON](graph.json) · [Scoped manifest](manifest.json)

{package_scope}

## Features and integration

- **HAL and LL** include the family driver headers, implementation, legacy headers, and generic HAL configuration and MSP templates. The application selects modules in `stm32{family.lower()}xx_hal_conf.h` and provides peripheral clocks, pin mux, IRQ and DMA setup through its MSP hooks or LL initialization.
- **CMSIS** covers {core} core and compiler headers, device declarations, vector tables and system initialization. {variant}
- **USB Device** includes the core and {', '.join(device_classes)}. Supply `usbd_conf.h`, descriptors and class callbacks, and map the `USBD_LL_*` hooks to the PCD on the selected controller.{host}
- **FatFs** includes the filesystem core, `diskio` dispatch, driver registration, optional character conversion and OS hooks, and generic disk adapters. Generate or supply `ffconf.h`, link the chosen `Diskio_drvTypeDef` with `FATFS_LinkDriver`, and supply the medium and synchronization hooks for the selected adapter. The USB disk adapter requires USB Host MSC. SD, SRAM and SDRAM adapters rely on board or application hooks.
- **Utilities** {utilities}
- **DSP** includes Cube CMSIS-DSP source for transforms, filtering, arithmetic and other kernel groups. The installed **X-CUBE-ALGOBUILD 1.5.0** DSP `arm_math.h`, `ab_fft.c`/`ab_fft.h` and `ab_signal.c`/`ab_signal.h` cover real FFT and magnitude, plus FIR and IIR biquad filtering. {archive_note}
{bench}
### AlgoBuilder application headers

- `ab_math_h.ftl` generates `ab_math.h`, which includes the generated `main.h` and the pack's `arm_math.h`. {math_config}
- `ab_sensor_hub.h` includes `main.h`, `ab_libraries.h` and `app_algobuild.h`. The latter comes from `app_algobuild_h.ftl`. FFT and filter templates use the sensor-hub interface. Optional motion headers and demo-serial support depend on the application's enabled features.
- Use the pack header with a compatible archive and match the target CPU, toolchain, endianness and floating-point ABI. The Cube DSP source is a separate implementation snapshot with its own headers. Select one provider for a given DSP symbol when linking.

## Indexed files

Firmware root `{package}`. Installed pack `{pack_path}` relative to that root.

| Component | Files | Source paths relative to firmware root unless marked pack |
| --- | ---: | --- |
{rows}

### Prebuilt {core} archives

{archives}

## Extraction and repeat runs

Graphify {version('graphifyy')} indexed {sum(map(len, groups.values())):,} files in {len(groups)} component batches, then resolved relationships across the family corpus. The graph has **{graph.number_of_nodes():,} nodes**, **{graph.number_of_edges():,} directed edges** and **{len(communities):,} communities**. {view} Both HTML and JSON are self-contained files. Semantic extraction used 0 input and 0 output tokens.

Graphify parsed C and headers structurally. {diagnostics} Conditional branches remain visible together. Call and include resolution is best-effort across the selected sources, with external and generated references lacking a local definition where applicable. The graph does not preprocess a target build, establish link-time behavior, expand FreeMarker, derive macro-level peripheral availability or disassemble archives. Assembly and linker scripts are file entries, with source citations linking startup references to `SystemInit`. The math and application header generator relationships are marked inferred. Archive entries identify files by name and path.

Scope excludes `Projects`, board BSP sources and board configuration, examples and tests. Generic middleware adapters and configuration templates stay in scope for their integration hooks. Graph `source_file` values resolve from the firmware root, including sibling pack paths. `manifest.json` keys resolve from the shared STM32Cube `Repository` directory. Repeat with `build_graphs.py {family}` from the summary workspace using the installed Python environment with Graphify. The script reapplies the same scope to current files and rewrites the four artifacts in the package's root-level `graphify-out`.

### Largest communities

| Community | Nodes | Cohesion |
| --- | ---: | ---: |
{community_rows}
"""


def build(repository, family):
    package = repository / f"STM32Cube_FW_{family}_V{VERSIONS[family]}"
    groups = dict(inventory(repository, package, family))
    for component, files in groups.items():
        if not files or any(not path.is_file() for path in files):
            raise FileNotFoundError(f"Incomplete source inventory for {component} in {package}")
    sources = [path for files in groups.values() for path in files]
    if len(set(sources)) != len(sources):
        raise ValueError("Component batches overlap")
    source_bytes = sum(path.stat().st_size for path in sources)
    print(f"{family}: {len(sources):,} files, {source_bytes / 2**20:.1f} MiB, {len(groups)} component batches",
          flush=True)

    output = package / "graphify-out"
    output.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        staging = Path(temporary)
        code = [path for path in sources if path.suffix.lower() in C_EXTENSIONS]
        # Graphify parallelizes per-file AST work, then resolves the combined corpus.
        warnings = StringIO()
        try:
            with redirect_stderr(warnings):
                extraction = extract(code, root=repository, cache_root=staging, max_workers=4)
        finally:
            sys.stderr.write(warnings.getvalue())
        partial = re.search(r"(\d+) file\(s\) had syntax errors", warnings.getvalue())
        no_symbols = re.search(r"(\d+) code file\(s\) yielded no symbols", warnings.getvalue())
        diagnostics = []
        if partial:
            diagnostics.append(f"Graphify flagged {partial[1]} files for possible partial parsing.")
        if no_symbols:
            diagnostics.append(f"Another {no_symbols[1]} parsed files yielded file entries without symbols.")
        add_inventory(extraction, groups, repository)
        graph = build_from_json(extraction, directed=True, root=repository)
        validate_sources(graph, repository, groups, package)
        undirected = graph.to_undirected()
        communities = cluster(undirected)
        labels = {}
        for cid, members in communities.items():
            component = Counter(graph.nodes[node].get("component", "External references")
                                for node in members).most_common(1)[0][0]
            anchor = max(members, key=lambda node: (undirected.degree[node], str(node)))
            labels[cid] = f"{component} · {graph.nodes[anchor].get('label', anchor)}"
        cohesion = score_all(undirected, communities)
        graph.graph.update({"firmware": package.name, "source_path_base": str(package),
                            "algobuild": PACK.as_posix(), "manifest_path_base": str(repository)})
        if not to_json(graph, communities, str(staging / "graph.json"), community_labels=labels):
            raise RuntimeError("Graphify JSON export failed")

        if graph.number_of_nodes() > 5000:
            overview, partition, counts = community_view(graph, communities, labels)
        else:
            overview, partition, counts = graph, communities, None
        title = f"STM32Cube {family} V{VERSIONS[family]}" + (" · communities" if counts else "")
        html = staging / "graph.html"
        to_large_html(overview, partition, str(html), community_labels=labels, member_counts=counts, title=title)
        html.write_text(html.read_text(encoding="utf-8").replace(
            '<meta charset="UTF-8">', '<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">',
            1), encoding="utf-8")

        save_manifest({"code": [str(path) for path in sources]}, str(staging / "manifest.json"),
                      kind="ast", root=repository, ast_empty={str(path) for path in set(sources) - set(code)})
        (staging / "GRAPH_REPORT.md").write_text(
            report(family, package, groups, graph, communities, cohesion, labels,
                   counts is not None, " ".join(diagnostics)),
            encoding="utf-8",
        )
        for name in ("graph.json", "graph.html", "manifest.json", "GRAPH_REPORT.md"):
            (staging / name).replace(output / name)
    print(f"{family}: {graph.number_of_nodes():,} nodes, {graph.number_of_edges():,} edges, "
          f"{len(communities):,} communities", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path(r"D:\MCU\STM32Cube\Repository"))
    parser.add_argument("families", nargs="*", metavar="FAMILY", help=f"{', '.join(VERSIONS)} (default: all)")
    args = parser.parse_args()
    for family in args.families or VERSIONS:
        if family not in VERSIONS:
            parser.error(f"Unknown family {family}. Choose from {', '.join(VERSIONS)}.")
        build(args.repository.resolve(), family)


if __name__ == "__main__":
    main()
