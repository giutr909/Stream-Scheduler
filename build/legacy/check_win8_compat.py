"""Verifica se os binários de uma pasta carregam no Windows 8 / Server 2012 (NT 6.2).

Lê a tabela de importação (normal e atrasada) de cada .exe/.dll/.pyd e acusa funções que só
existem a partir do Windows 8.1 ou do Windows 10. Não substitui um teste numa máquina real:
cobre as APIs que costumam quebrar compatibilidade (runtime do Rust, CPython, DPI, threads).

Uso: python build/legacy/check_win8_compat.py <pasta> [--allow-delay]
Sai com código 1 se encontrar import incompatível que não seja de carga atrasada (delay-load).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pefile

# Funções presentes só a partir do Windows 8.1 (NT 6.3): não carregam no Windows 8 / Server 2012.
WIN81 = {
    "GetDpiForMonitor", "SetProcessDpiAwareness", "GetProcessDpiAwareness", "GetScaleFactorForMonitor",
}
# Funções presentes só a partir do Windows 10 / Server 2016.
WIN10 = {
    "SetThreadDescription", "GetThreadDescription", "VirtualAlloc2", "VirtualAlloc2FromApp", "MapViewOfFile3",
    "MapViewOfFile3FromApp", "MapViewOfFileNuma2", "UnmapViewOfFile2", "GetSystemCpuSetInformation",
    "GetProcessDefaultCpuSets", "SetThreadSelectedCpuSets", "SetProcessDpiAwarenessContext", "GetDpiForWindow",
    "GetDpiForSystem", "AdjustWindowRectExForDpi", "GetSystemMetricsForDpi", "EnableNonClientDpiScaling",
    "SetThreadDpiAwarenessContext", "GetThreadDpiAwarenessContext", "GetWindowDpiAwarenessContext",
    "AreDpiAwarenessContextsEqual", "SystemParametersInfoForDpi", "GetDpiForShellUIComponent",
    "IsWow64Process2", "GetTempPath2W", "GetTempPath2A", "CreatePseudoConsole", "ResizePseudoConsole",
    "ClosePseudoConsole", "GetMachineTypeAttributes", "GetFileInformationByName", "QueryVirtualMemoryInformation",
    "SetWaitableTimerEx2", "GetSystemTimeAdjustmentPrecise", "SetProcessDynamicEHContinuationTargets",
    "SetProcessDynamicEnforcedCetCompatibleRanges", "GetIntegratedDisplaySize", "RtlGetDeviceFamilyInfoEnum",
    "GetCurrentPackageInfo2", "VirtualAllocFromApp", "OpenFileMappingFromApp",
}
# DLLs que não existem no Windows 8 / Server 2012.
MISSING_DLLS = {"shcore.dll": "8.1", "api-ms-win-core-path-l1-1-1.dll": "10",
                "api-ms-win-core-synch-l1-2-1.dll": "10", "api-ms-win-core-memory-l1-1-3.dll": "10",
                "api-ms-win-core-memory-l1-1-4.dll": "10", "api-ms-win-core-memory-l1-1-5.dll": "10",
                "api-ms-win-core-memory-l1-1-6.dll": "10", "api-ms-win-core-memory-l1-1-7.dll": "10",
                "api-ms-win-core-processthreads-l1-1-3.dll": "10", "api-ms-win-core-sysinfo-l1-2-3.dll": "10",
                "api-ms-win-core-libraryloader-l1-2-0.dll": "10", "api-ms-win-core-file-l1-2-2.dll": "10",
                "api-ms-win-core-file-l2-1-2.dll": "10", "api-ms-win-core-file-l2-1-3.dll": "10"}


def scan(root: Path) -> tuple[list[str], list[str]]:
    hard, soft = [], []
    files = [p for ext in ("*.exe", "*.dll", "*.pyd") for p in root.rglob(ext)]
    for p in sorted(files):
        rel = p.relative_to(root)
        # A WebView2Loader de outras arquiteturas nunca é carregada num Windows x64.
        if "win-arm64" in rel.parts or "win-x86" in rel.parts:
            continue
        try:
            pe = pefile.PE(str(p), fast_load=True)
            pe.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
        except pefile.PEFormatError:
            continue
        if p.suffix.lower() == ".exe":
            sub = (pe.OPTIONAL_HEADER.MajorSubsystemVersion, pe.OPTIONAL_HEADER.MinorSubsystemVersion)
            if sub > (6, 2):
                hard.append(f"{rel}: executável exige subsistema {sub[0]}.{sub[1]}")
        for attr, bucket in (("DIRECTORY_ENTRY_IMPORT", hard), ("DIRECTORY_ENTRY_DELAY_IMPORT", soft)):
            for entry in getattr(pe, attr, []):
                dll = entry.dll.decode(errors="replace").lower()
                if dll in MISSING_DLLS:
                    bucket.append(f"{rel}: {dll} (Windows {MISSING_DLLS[dll]}+)")
                for imp in entry.imports:
                    name = imp.name.decode(errors="replace") if imp.name else ""
                    if name in WIN81:
                        bucket.append(f"{rel}: {dll}!{name} (Windows 8.1+)")
                    elif name in WIN10:
                        bucket.append(f"{rel}: {dll}!{name} (Windows 10+)")
    return hard, soft


def main() -> int:
    root = Path(sys.argv[1])
    hard, soft = scan(root)
    for line in soft:
        print(f"  aviso (carga atrasada, só falha se for chamada): {line}")
    for line in hard:
        print(f"  INCOMPATÍVEL: {line}")
    if hard:
        print(f"{len(hard)} import(s) incompatíveis com Windows 8 / Server 2012.")
        return 1
    print("Nenhum import incompatível com Windows 8 / Server 2012 encontrado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
