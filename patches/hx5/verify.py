import subprocess
import sys
import tarfile
import tempfile
import struct

with tarfile.open(sys.argv[1], "r:") as image:
    root = image.extractfile("sysupgrade-zte_hx5_fm1pro/root").read()

# Extract the SquashFS volume from the upstream HX5 SPI NAND image.
volumes = {}
for offset in range(0, len(root), 128 * 1024):
    block = root[offset:offset + 128 * 1024]
    if block[:4] != b"UBI#":
        continue
    vid, data = struct.unpack_from(">II", block, 16)
    if block[vid:vid+4] != b"UBI!":
        continue
    volume, index = struct.unpack_from(">II", block, vid + 8)
    volumes.setdefault(volume, {})[index] = block[data:]

with tempfile.NamedTemporaryFile() as sq:
    blocks, = [v for v in volumes.values() if v.get(0, b"").startswith(b"hsqs")]
    for i in range(len(blocks)):
        sq.write(blocks[i])
    sq.flush()
    roaming = subprocess.check_output(
        ["unsquashfs", "-cat", sq.name, "etc/uci-defaults/99-zz-hx5-roaming"],
        text=True)
    for marker in ("zte,hx5-fm1pro", "radio0 radio1", "ieee80211k", "rrm_neighbor_report",
                   "rrm_beacon_report", "bss_transition", 'ieee80211r" 0', "zmesh.global.roam_11r=0"):
        if marker not in roaming:
            sys.exit("missing HX5 roaming default: " + marker)
    subprocess.run(["sh", "-n"], input=roaming, text=True, check=True)
