"""Fail before publishing an HX5 image that does not match the R3 contract."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zlib

MIB = 1 << 20
BOARD = "zte_hx5_fm1pro"
PREFIX = "sysupgrade-" + BOARD
PARTS = [
    ("u-boot", 3), ("others", 2), ("parameter tags", 2), ("wlan", 2),
    ("wlan_ext", 4), ("kernel", 12), ("bootmeta", 1), ("rootfs", 104),
    ("rootfs_data", 125), ("bbt_reserved", 1),
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args):
    return subprocess.check_output(args).decode().strip()


def num(data):
    return int.from_bytes(data, "big")


def crc(data):
    return zlib.crc32(data) ^ 0xffffffff


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_fit(fit, tmp):
    image = tmp / "kernel"
    image.write_bytes(fit)
    config = "/configurations/conf@132SG"
    require(run("fdtget", image, "/configurations", "default") == "conf@132SG", "FIT config")
    nodes = run("fdtget", "-l", image, "/images").split()
    for key in ("kernel", "fdt"):
        name = run("fdtget", image, config, key)
        path = "/images/" + name
        target = tmp / key if key == "fdt" else tmp / "linux"
        subprocess.run(["dumpimage", "-T", "flat_dt", "-p", str(nodes.index(name)),
                        "-o", target, image], check=True, stdout=subprocess.DEVNULL)
        data = target.read_bytes()
        hashes = run("fdtget", "-l", image, path).split()
        require(hashes, "missing FIT hashes")
        for node in hashes:
            hp = path + "/" + node
            algo = run("fdtget", image, hp, "algo")
            value = bytes(
                int(x, 16) for x in run("fdtget", "-tbx", image, hp, "value").split())
            got = zlib.crc32(data).to_bytes(4, "big") if algo == "crc32" else hashlib.new(algo, data).digest()
            require(got == value, f"FIT {key} {algo}")
        if key == "kernel":
            for prop in ["load", "entry"]:
                require(run("fdtget", "-tx", image, path, prop).split() == ["0", "80200000"], prop)

    dtb = tmp / "fdt"
    require(run("fdtget", dtb, "/", "compatible").split()[0] == "zte,hx5-fm1pro", "wrong DTB")
    # Resolve the partition node without assuming a particular SPI controller name.
    def find_parts(node):
        for child in run("fdtget", "-l", dtb, node).split():
            full = node.rstrip("/") + "/" + child
            if child == "partitions" and "partition@d00000" in run("fdtget", "-l", dtb, full).split():
                return full
            found = find_parts(full)
            if found:
                return found
        return None

    base = find_parts("/")
    require(base, "no HX5 partitions")
    off = 0
    expected = []
    for label, size in PARTS:
        name = f"partition@{off:x}"
        expected.append(name)
        node = base + "/" + name
        require(run("fdtget", dtb, node, "label") == label, label)
        require(run("fdtget", "-tu", dtb, node, "reg") == f"{off} {size*MIB}", label)
        ro = "read-only" in run("fdtget", "-p", dtb, node).split()
        require(ro == (label not in ("kernel", "rootfs", "rootfs_data")), label + " flags")
        if label == "rootfs":
            require(run("fdtget", dtb, node, "compatible") == "linux,ubi", "UBI attachment")
        off += size * MIB
    require(run("fdtget", "-l", dtb, base).split() == expected, "unexpected MTD order")


def check_ubi(root, tmp):
    block = 131072
    require(len(root) % block == 0 and len(root) <= 104*MIB, "UBI size")
    tables, blocks, seq = [], {}, set()
    for i in range(0, len(root), block):
        p = root[i:i+block]
        ec, vid = p[:64], p[2048:2112]
        for h, magic in [(ec, b"UBI#"), (vid, b"UBI!")]:
            require(h[:4] == magic and crc(h[:60]) == num(h[60:]), "bad UBI header")
        require(num(ec[16:20]) == 2048 and num(ec[20:24]) == 4096, "UBI geometry")
        seq.add(ec[24:28])
        vol, n = num(vid[8:12]), num(vid[12:16])
        if vol == 0x7fffefff:
            tables.append(p[4096:4096+128*172])
        else:
            require(vol == 0 and n not in blocks and vid[5] == 1, "unexpected UBI volume")
            blocks[n] = p[4096:]
    require(len(seq) == 1 and len(tables) == 2 and tables[0] == tables[1], "UBI tables")
    for i in range(128):
        r = tables[0][172*i:172*(i+1)]
        require(crc(r[:168]) == num(r[168:]), "volume record CRC")
        if i == 0:
            require(r[12] == 1 and r[16:16+num(r[14:16])] == b"rootfs"
                    and num(r[:4]) == len(blocks), "rootfs volume")
        else:
            require(num(r[:4]) == 0, "extra volume")
    sq = tmp / "root.sq"
    sq.write_bytes(b"".join(blocks[i] for i in range(len(blocks))))
    roaming = run("unsquashfs", "-cat", sq, "etc/uci-defaults/99-zz-hx5-roaming")
    for marker in ("zte,hx5-fm1pro", "radio0 radio1", "ieee80211k", "rrm_neighbor_report",
                   "rrm_beacon_report", "bss_transition", 'ieee80211r" 0', "zmesh.global.roam_11r=0"):
        require(marker in roaming, "missing HX5 roaming default: " + marker)
    subprocess.run(["sh", "-n"], input=roaming, text=True, check=True)
    for path, marker in [("lib/upgrade/platform.sh", "hx5_check_package"),
                         ("sbin/sysupgrade", "hx5_keep_data"),
                         ("lib/preinit/05_zte_ubi_overlay_prepare", "zte_prepare_dedicated_overlay_mtd")]:
        require(marker in run("unsquashfs", "-cat", sq, path), path)


def verify(image):
    raw = image.read_bytes()
    require(raw[-16:-12] == b"FWx0" and crc(raw[:-16]) == num(raw[-12:-8]), "fwtool CRC")
    meta = json.loads(raw[-num(raw[-4:])+8:-16])
    require(meta["supported_devices"] == ["zte,hx5-fm1pro"] and
            meta["version"]["board"] == BOARD, "device metadata")
    with tarfile.open(image, "r:") as archive:
        require(archive.getnames() == [PREFIX, PREFIX+"/CONTROL", PREFIX+"/kernel", PREFIX+"/root"],
                "unexpected R3 TAR entries")
        ctl, fit, root = [archive.extractfile(PREFIX+"/"+f).read() for f in ("CONTROL", "kernel", "root")]
    require(ctl.decode().splitlines() == ["BOARD="+BOARD, "LAYOUT=prod-single-104",
            "KERNEL_SHA256="+digest(fit), "ROOT_SHA256="+digest(root)], "R3 CONTROL")
    require(4096 <= len(fit) <= 12*MIB, "kernel too large")
    with tempfile.TemporaryDirectory() as d:
        check_fit(fit, Path(d))
        check_ubi(root, Path(d))
    print(f"HX5 prod-single-104 OK: kernel={len(fit)}, UBI={len(root)}, SHA256={digest(raw)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Expected exactly one HX5 sysupgrade image")
    verify(Path(sys.argv[1]))
