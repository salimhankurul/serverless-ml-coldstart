"""Write a deterministic image layer (tar) that places a package directory under var/task/.

Owner root:root, fixed mtime, sorted entries, no macOS metadata, so the same package gives the
same layer bytes. Usage: python scripts/make_layer.py <package-dir> <layer.tar>
"""
import os
import sys
import tarfile

MTIME = 1796083200  # 2026-12-01T00:00:00Z, fixed for reproducible layers


def add(tar, path, arcname):
    info = tar.gettarinfo(path, arcname)
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    info.mtime = MTIME
    if info.isdir():
        info.mode = 0o755
        tar.addfile(info)
    else:
        info.mode = (info.mode & 0o111) | 0o644
        with open(path, "rb") as f:
            tar.addfile(info, f)


def main():
    src, out = sys.argv[1], sys.argv[2]
    with tarfile.open(out, "w", format=tarfile.GNU_FORMAT) as tar:
        add(tar, src, "var/task")
        for root, dirs, files in os.walk(src):
            dirs.sort()
            rel = os.path.relpath(root, src)
            for name in dirs + sorted(files):
                full = os.path.join(root, name)
                arc = os.path.normpath(os.path.join("var/task", rel, name))
                add(tar, full, arc)
    print(out)


if __name__ == "__main__":
    main()
