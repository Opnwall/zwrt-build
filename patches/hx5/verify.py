"""Verify the HX5-FM1Pro sysupgrade image contains the roaming defaults."""
import gzip
import subprocess
import sys
import tarfile
import tempfile
import struct

SQUASHFS_MAGIC = b"hsqs"


def squashfs_from_root(root):
    """Return the SquashFS image from sysupgrade root (raw SquashFS or UBI)."""
    if root.startswith(SQUASHFS_MAGIC):
        return root
    if root[:2] == b"\x1f\x8b":
        return squashfs_from_root(gzip.decompress(root))

    # 兼容 UBI 布局（例如 prod-single-104 双 UBI 固件）
    volumes = {}
    for offset in range(0, len(root), 128 * 1024):
        block = root[offset:offset + 128 * 1024]
        if block[:4] != b"UBI#":
            continue
        vid, data = struct.unpack_from(">II", block, 16)
        if block[vid:vid + 4] != b"UBI!":
            continue
        volume, index = struct.unpack_from(">II", block, vid + 8)
        volumes.setdefault(volume, {})[index] = block[data:]

    candidates = []
    for vol in volumes.values():
        if vol.get(0, b"").startswith(SQUASHFS_MAGIC):
            candidates.append(b"".join(vol[i] for i in sorted(vol)))
    if len(candidates) != 1:
        sys.exit(
            "cannot locate SquashFS in sysupgrade root "
            f"(magic={root[:4]!r}, ubi_volumes={len(volumes)})"
        )
    return candidates[0]


with tarfile.open(sys.argv[1], "r:") as image:
    # BOARD_NAME 在上游可能用下划线或短横线（zte_hx5_fm1pro / zte_hx5-fm1pro），
    # 不硬编码目录名，按 sysupgrade-*/root 匹配。
    roots = [
        m for m in image.getmembers()
        if m.isfile() and m.name.startswith("sysupgrade-") and m.name.endswith("/root")
    ]
    if len(roots) != 1:
        sys.exit(f"expected one sysupgrade-*/root in tar, found {[m.name for m in roots]}")
    root = image.extractfile(roots[0]).read()

sqfs = squashfs_from_root(root)

with tempfile.NamedTemporaryFile() as sq:
    sq.write(sqfs)
    sq.flush()
    roaming = subprocess.check_output(
        ["unsquashfs", "-cat", sq.name, "etc/uci-defaults/99-zz-hx5-roaming"],
        text=True)
    for marker in ("zte,hx5-fm1pro", "radio0 radio1", "ieee80211k", "rrm_neighbor_report",
                   "rrm_beacon_report", "bss_transition", 'ieee80211r" 0', "zmesh.global.roam_11r=0"):
        if marker not in roaming:
            sys.exit("missing HX5 roaming default: " + marker)
    subprocess.run(["sh", "-n"], input=roaming, text=True, check=True)
print("HX5 roaming defaults verified")
