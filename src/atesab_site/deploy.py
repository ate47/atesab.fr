"""Replace the remote ``~/www`` by the content of ``dist/`` over SFTP.

Credentials come from the environment only: ``DEPLOY_HOST``, ``DEPLOY_USER`` and
``DEPLOY_PASSWORD``. The server key is not pinned. Nothing is printed but file names.
"""

import os
import re
import stat
import sys
from pathlib import Path

import paramiko

REMOTE_DIR = "www"
DIST = Path("dist")
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


def remove_tree(sftp: paramiko.SFTPClient, path: str) -> None:
    """Equivalent of ``rm -rf path``; symlinks are removed, never followed."""
    try:
        mode = sftp.lstat(path).st_mode or 0
    except FileNotFoundError:
        return
    if not stat.S_ISDIR(mode):
        sftp.remove(path)
        return
    for entry in sftp.listdir_attr(path):
        remove_tree(sftp, f"{path}/{entry.filename}")
    sftp.rmdir(path)


def upload_tree(sftp: paramiko.SFTPClient, local: Path, remote: str) -> int:
    """Equivalent of ``put -r local remote``; returns the number of files sent."""
    sftp.mkdir(remote)
    count = 0
    for child in sorted(local.iterdir()):
        target = f"{remote}/{child.name}"
        if child.is_dir():
            count += upload_tree(sftp, child, target)
        else:
            sftp.put(str(child), target)
            count += 1
    return count


def replace_remote(sftp: paramiko.SFTPClient, local: Path, remote: str) -> int:
    """Upload next to the target, delete the old tree, then rename (short downtime)."""
    if not SAFE_NAME.fullmatch(remote):
        msg = f"unsafe remote directory name: {remote!r}"
        raise ValueError(msg)
    if not (local / "index.html").is_file():
        msg = f"{local}/index.html not found, build the site first"
        raise FileNotFoundError(msg)
    staging = f"{remote}.new"
    remove_tree(sftp, staging)
    count = upload_tree(sftp, local, staging)
    remove_tree(sftp, remote)
    sftp.rename(staging, remote)
    return count


def main() -> None:
    names = ("HOST", "USER", "PASSWORD")
    env = {k: os.environ.get(f"DEPLOY_{k}", "") for k in names}
    missing = [f"DEPLOY_{k}" for k, v in env.items() if not v]
    if missing:
        sys.exit(f"missing environment variables: {', '.join(missing)}")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())  # noqa: S507
    client.connect(
        env["HOST"],
        username=env["USER"],
        password=env["PASSWORD"],
        allow_agent=False,
        look_for_keys=False,
        timeout=30,
    )
    try:
        with client.open_sftp() as sftp:
            count = replace_remote(sftp, DIST, REMOTE_DIR)
    finally:
        client.close()
    print(f"deployed {count} files to ~/{REMOTE_DIR}")


if __name__ == "__main__":
    main()
