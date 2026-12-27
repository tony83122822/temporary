"""Local BLDC inventory. Python 3.9+, standard library only."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--profile", choices=["all", "sim", "stm", "ti"], default="all")
cli.add_argument("--test", action="store_true", help="build and run host-only tests in temporary storage")
args = cli.parse_args()
missing = []


def report(name, value, hint, required=True):
    if not value and required:
        missing.append(name)
    status = "FOUND" if value else ("CHECK" if required else "OPTION")
    print(f"[{status}] {name}  {value or hint}")


def find(key, commands, paths):
    override = os.environ.get(key)
    if override:
        path = Path(override).expanduser()
        return path if path.is_file() else None
    for cmd in commands:
        found = shutil.which(cmd)
        if found:
            return found
    for base in bases:
        for pattern in paths:
            for path in base.glob(pattern):
                if path.is_file():
                    return path
    return None


def tool(key, label, commands, paths, required=True):
    report(label, find(key, commands.split(), paths),
           f"see setup/README.md or set {key} to exact file", required)


win = os.name == "nt"
bases = [Path.home(), Path("/opt"), Path("/Applications")]
if win:
    bases = [Path("C:/"), Path(os.environ.get("ProgramFiles", "C:/Program Files")),
             Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")), Path.home()]
print("BLDC", args.profile, platform.system(), platform.machine())
report("Python", sys.version.split()[0] if sys.version_info >= (3, 9) else None, "install Python 3.9+")
report("Git", shutil.which("git"), "install Git or update PATH")
cc = next((shutil.which(c) for c in ([os.environ["CC"]] if os.getenv("CC")
                                    else ["cc", "gcc", "clang"]) if shutil.which(c)), None)
report("Host C11", cc, "install native GCC/Clang and set CC")
if args.profile in ("all", "stm"):
    tool("STM_IDE", "STM32CubeIDE", "stm32cubeide",
         ["ST/STM32CubeIDE*/STM32CubeIDE/stm32cubeide.exe", "st/stm32cubeide*/stm32cubeide"])
    tool("ARM_GCC", "Arm GCC", "arm-none-eabi-gcc",
         ["ST/STM32CubeIDE*/STM32CubeIDE/plugins/*gnu-tools*/tools/bin/arm-none-eabi-gcc.exe",
          "st/stm32cubeide*/plugins/*gnu-tools*/tools/bin/arm-none-eabi-gcc"])
    for family in ("G4", "H7"):
        tool("HAL_"+family, "Cube"+family, "",
             [f"STM32Cube/Repository/STM32Cube_FW_{family}_V*/Drivers/STM32{family}xx_HAL_Driver/Inc/stm32{family.lower()}xx_hal.h"])
    tool("STM_PROG", "CubeProgrammer CLI", "STM32_Programmer_CLI",
         ["STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin/STM32_Programmer_CLI*"], False)
    tool("STM_MX", "standalone CubeMX", "STM32CubeMX",
         ["STMicroelectronics/STM32Cube/STM32CubeMX/STM32CubeMX.exe"], False)
if args.profile in ("all", "ti"):
    tool("TI_CCS", "Code Composer Studio", "ccstudio",
         [f"ti/ccs*/ccs/{part}/ccstudio{ext}" for part in ("theia", "eclipse")
          for ext in (".exe", "")])
    tool("TI_CGT", "C28x + CLA compiler", "cl2000",
         ["ti/ccs*/ccs/tools/compiler/ti-cgt-c2000*/bin/cl2000*",
          "ti/ti-cgt-c2000*/bin/cl2000*"])
    for chip in ("f28p55x", "f2837xd"):
        tool("TI_"+chip.upper(), "C2000Ware "+chip, "",
             [f"ti/c2000/C2000Ware*/driverlib/{chip}/driverlib/driverlib.h",
              f"ti/c2000/C2000Ware*/driverlib/{chip}/driverlib.h"])
    tool("TI_MOTOR", "MotorControl SDK", "",
         ["ti/c2000/C2000Ware_MotorControl_SDK*/README*"], False)


def run(cmd, folder):
    res = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=120,
                         env=dict(os.environ, CC=cc, PYTHONOPTIMIZE="0"))
    if res.returncode:
        raise RuntimeError((res.stderr or res.stdout)[-800:].decode(errors="replace"))
    return res.stdout.splitlines()


if args.test and cc:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(root / "C", work / "C", ignore=shutil.ignore_patterns("*.csv", "*.txt", "__pycache__"))
        for item in ["examples", "capture", "check.py", "verify_startup.py",
                     "verify_vnh.py", "verify_pad.py", "verify_multi.py",
                     "drive_lab", "coast_lab", "stop_lab", "predict_lab",
                     "control_compare", "modulation_lab", "observer_lab"]:
            try:
                if item.endswith(".py"):
                    run([sys.executable, item], work / "C")
                else:
                    exe = work / (item + (".exe" if win else ""))
                    run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                         str((root / "bench" if item in ("examples", "capture") else work / "C") / (item+".c")),
                         "-lm", "-o", str(exe)], work)
                    lines = run([str(exe)], work)
                    if item == "capture" and len(lines) != 129:
                        raise RuntimeError("expected header + 128 samples")
                print("[PASS]", item)
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                print("[FAIL]", item, exc)
                missing.append(item)
print("Needs attention:", ", ".join(missing) or "none detected")
print("Manual checks still required: SDK builds, debug probes, board wiring. See setup/README.md")
sys.exit(int(bool(missing)))
