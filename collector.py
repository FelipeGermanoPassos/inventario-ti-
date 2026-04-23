"""Coleta de inventário de TI (macOS e Windows)."""
from __future__ import annotations

import json
import platform
import re
import shutil
import socket
import subprocess
import sys
import uuid
from typing import Any


def _run(cmd: list[str], timeout: int = 20) -> str:
    try:
        out = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return out.stdout or ""
    except Exception:
        return ""


def _safe_json(s: str) -> Any:
    try:
        return json.loads(s)
    except Exception:
        return None


def _mac_address() -> str:
    system = platform.system()
    if system == "Darwin":
        iface = ""
        out = _run(["route", "-n", "get", "default"])
        m = re.search(r"interface:\s*(\S+)", out)
        if m:
            iface = m.group(1)
        for candidate in ([iface] if iface else []) + ["en0", "en1"]:
            if not candidate:
                continue
            mac = _run(["ifconfig", candidate])
            m = re.search(r"ether\s+([0-9a-f:]{17})", mac)
            if m:
                return m.group(1)
    if system == "Windows":
        out = _run([
            "powershell", "-NoProfile", "-Command",
            "Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | "
            "Select-Object -First 1 -ExpandProperty MacAddress"
        ])
        out = out.strip()
        if out:
            return out.lower().replace("-", ":")
    n = uuid.getnode()
    return ":".join(f"{(n >> i) & 0xff:02x}" for i in range(40, -1, -8))


def _hostname() -> str:
    return socket.gethostname()


def _username() -> str:
    import getpass
    return getpass.getuser()


def _disk_total_gb() -> float:
    try:
        total, _, _ = shutil.disk_usage("/")
        return round(total / (1024 ** 3), 1)
    except Exception:
        return 0.0


# ---------------- macOS ----------------

def _mac_collect() -> dict[str, Any]:
    hw = _safe_json(_run(["system_profiler", "-json", "SPHardwareDataType"])) or {}
    sw = _safe_json(_run(["system_profiler", "-json", "SPSoftwareDataType"])) or {}
    disp = _safe_json(_run(["system_profiler", "-json", "SPDisplaysDataType"])) or {}
    # macOS 13+ uses SPUSBHostDataType; older uses SPUSBDataType.
    usb = _safe_json(_run(["system_profiler", "-json", "SPUSBHostDataType"])) or {}
    usb_items = usb.get("SPUSBHostDataType")
    if not usb_items:
        usb = _safe_json(_run(["system_profiler", "-json", "SPUSBDataType"])) or {}
        usb_items = usb.get("SPUSBDataType")
    bt = _safe_json(_run(["system_profiler", "-json", "SPBluetoothDataType"])) or {}

    hw_item = (hw.get("SPHardwareDataType") or [{}])[0]
    sw_item = (sw.get("SPSoftwareDataType") or [{}])[0]

    ram_raw = hw_item.get("physical_memory", "")
    ram_gb = 0.0
    m = re.match(r"([\d.]+)\s*(GB|MB)", ram_raw, re.I)
    if m:
        val = float(m.group(1))
        ram_gb = val if m.group(2).upper() == "GB" else round(val / 1024, 1)

    # Monitores
    monitores = []
    for gpu in disp.get("SPDisplaysDataType", []) or []:
        for d in gpu.get("spdisplays_ndrvs", []) or []:
            name = d.get("_name") or "Desconhecido"
            resolution = d.get("_spdisplays_resolution") or d.get("spdisplays_resolution") or ""
            serial = d.get("_spdisplays_display-serial-number") or ""
            monitores.append(f"{name} ({resolution}) sn:{serial}".strip())

    # GPU
    gpus = []
    for gpu in disp.get("SPDisplaysDataType", []) or []:
        g_name = gpu.get("sppci_model") or gpu.get("_name") or ""
        if g_name:
            gpus.append(g_name)

    # Teclados/mouses via USB (recursivo)
    teclados: list[str] = []
    mouses: list[str] = []

    def _walk_usb(items):
        for it in items or []:
            name = (it.get("_name") or "").strip()
            low = name.lower()
            has_kb = any(k in low for k in ("keyboard", "teclado"))
            has_ms = any(k in low for k in ("mouse", "trackpad", "pointing"))
            if has_kb:
                teclados.append(name)
            if has_ms:
                mouses.append(name)
            _walk_usb(it.get("_items"))

    _walk_usb(usb_items)

    # Bluetooth — extrai tanto conectados quanto pareados
    bluetooth: list[str] = []

    def _extract_bt_names(lst):
        for entry in lst or []:
            if isinstance(entry, dict):
                for k in entry.keys():
                    if k and k not in bluetooth:
                        bluetooth.append(k)

    for bt_ctrl in bt.get("SPBluetoothDataType", []) or []:
        _extract_bt_names(bt_ctrl.get("device_connected"))
        _extract_bt_names(bt_ctrl.get("device_not_connected"))
        _extract_bt_names(bt_ctrl.get("device_title"))
        _extract_bt_names(bt_ctrl.get("devices_list"))

    # Também captura teclado/mouse Bluetooth pelo nome
    for b in bluetooth:
        lb = b.lower()
        if any(k in lb for k in ("keyboard", "teclado", "magic keyboard")):
            teclados.append(f"{b} (BT)")
        if any(k in lb for k in ("mouse", "magic mouse", "trackpad")):
            mouses.append(f"{b} (BT)")

    return {
        "fabricante_pc": "Apple",
        "modelo_pc": hw_item.get("machine_model", "") or hw_item.get("model_name", ""),
        "serial_pc": hw_item.get("serial_number", ""),
        "cpu": hw_item.get("chip_type") or hw_item.get("cpu_type") or "",
        "ram_gb": ram_gb,
        "so": "macOS",
        "so_versao": sw_item.get("os_version", ""),
        "gpu": " / ".join(dict.fromkeys(gpus)),
        "monitores": " | ".join(dict.fromkeys(monitores)),
        "teclados": " | ".join(dict.fromkeys(teclados)) or "—",
        "mouses": " | ".join(dict.fromkeys(mouses)) or "—",
        "bluetooth": " | ".join(dict.fromkeys(bluetooth)),
    }


# ---------------- Windows ----------------

def _ps(script: str) -> str:
    return _run([
        "powershell", "-NoProfile", "-NonInteractive", "-Command", script
    ], timeout=30)


def _win_collect() -> dict[str, Any]:
    # Info geral via CIM/WMI em JSON
    sysinfo_raw = _ps(
        "Get-CimInstance Win32_ComputerSystem | "
        "Select-Object Manufacturer,Model,TotalPhysicalMemory | ConvertTo-Json"
    )
    bios_raw = _ps("Get-CimInstance Win32_BIOS | Select-Object SerialNumber | ConvertTo-Json")
    os_raw = _ps(
        "Get-CimInstance Win32_OperatingSystem | "
        "Select-Object Caption,Version | ConvertTo-Json"
    )
    cpu_raw = _ps("Get-CimInstance Win32_Processor | Select-Object Name | ConvertTo-Json")
    gpu_raw = _ps(
        "Get-CimInstance Win32_VideoController | Select-Object Name | ConvertTo-Json"
    )
    mon_raw = _ps(
        "Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorID | "
        "ForEach-Object { "
        "  $mfg = -join ($_.ManufacturerName | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}); "
        "  $prod = -join ($_.UserFriendlyName | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}); "
        "  $sn = -join ($_.SerialNumberID | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}); "
        "  [PSCustomObject]@{mfg=$mfg; product=$prod; serial=$sn} "
        "} | ConvertTo-Json"
    )
    kb_raw = _ps("Get-CimInstance Win32_Keyboard | Select-Object Description,Name | ConvertTo-Json")
    ms_raw = _ps(
        "Get-CimInstance Win32_PointingDevice | Select-Object Description,Name,Manufacturer | ConvertTo-Json"
    )
    bt_raw = _ps(
        "Get-PnpDevice -Class Bluetooth -Status OK | "
        "Select-Object FriendlyName | ConvertTo-Json"
    )

    def _as_list(v):
        if v is None:
            return []
        return v if isinstance(v, list) else [v]

    si = _safe_json(sysinfo_raw) or {}
    bios = _safe_json(bios_raw) or {}
    osj = _safe_json(os_raw) or {}
    cpuj = _safe_json(cpu_raw) or {}
    gpuj = _as_list(_safe_json(gpu_raw))
    monj = _as_list(_safe_json(mon_raw))
    kbj = _as_list(_safe_json(kb_raw))
    msj = _as_list(_safe_json(ms_raw))
    btj = _as_list(_safe_json(bt_raw))

    ram_bytes = si.get("TotalPhysicalMemory") or 0
    try:
        ram_gb = round(int(ram_bytes) / (1024 ** 3), 1)
    except Exception:
        ram_gb = 0.0

    monitores = []
    for m in monj:
        if not isinstance(m, dict):
            continue
        mfg = m.get("mfg", "") or ""
        prod = m.get("product", "") or ""
        sn = m.get("serial", "") or ""
        label = f"{mfg} {prod}".strip() or "Monitor"
        if sn:
            label += f" sn:{sn}"
        monitores.append(label)

    teclados = [f"{k.get('Description','')} ({k.get('Name','')})".strip() for k in kbj if isinstance(k, dict)]
    mouses = [
        f"{p.get('Manufacturer','')} {p.get('Description','')}".strip()
        for p in msj if isinstance(p, dict)
    ]
    bluetooth = [b.get("FriendlyName", "") for b in btj if isinstance(b, dict)]

    gpus = [g.get("Name", "") for g in gpuj if isinstance(g, dict)]
    cpu_name = cpuj.get("Name", "") if isinstance(cpuj, dict) else ""
    if isinstance(cpuj, list) and cpuj:
        cpu_name = cpuj[0].get("Name", "")

    return {
        "fabricante_pc": si.get("Manufacturer", "") if isinstance(si, dict) else "",
        "modelo_pc": si.get("Model", "") if isinstance(si, dict) else "",
        "serial_pc": bios.get("SerialNumber", "") if isinstance(bios, dict) else "",
        "cpu": cpu_name,
        "ram_gb": ram_gb,
        "so": "Windows",
        "so_versao": (osj.get("Caption", "") + " " + osj.get("Version", "")).strip() if isinstance(osj, dict) else "",
        "gpu": " / ".join([g for g in gpus if g]),
        "monitores": " | ".join(monitores),
        "teclados": " | ".join([t for t in teclados if t]) or "—",
        "mouses": " | ".join([m for m in mouses if m]) or "—",
        "bluetooth": " | ".join([b for b in bluetooth if b]),
    }


# ---------------- API ----------------

def collect() -> dict[str, Any]:
    base = {
        "usuario": _username(),
        "hostname": _hostname(),
        "disco_gb": _disk_total_gb(),
        "mac_address": _mac_address(),
    }
    system = platform.system()
    if system == "Darwin":
        base.update(_mac_collect())
    elif system == "Windows":
        base.update(_win_collect())
    else:
        base.update({
            "fabricante_pc": "", "modelo_pc": "", "serial_pc": "",
            "cpu": platform.processor(), "ram_gb": 0.0,
            "so": system, "so_versao": platform.release(), "gpu": "",
            "monitores": "", "teclados": "—", "mouses": "—", "bluetooth": "",
        })
    return base


if __name__ == "__main__":
    data = collect()
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    print()
