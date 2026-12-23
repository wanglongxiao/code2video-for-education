"""Set a workspace key interactively without printing or accepting it in arguments."""
import argparse
import getpass
import os
from pathlib import Path
import tempfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path.cwd())
    args=parser.parse_args()
    root=args.workspace.resolve();root.mkdir(parents=True,exist_ok=True)
    path=root/".env"
    if path.is_symlink():raise ValueError("Refusing to overwrite a symlinked environment file.")
    key=getpass.getpass("BytePlus ModelArk API key (hidden): ").strip()
    if not key or any(c.isspace() or c in "'\"#`$" for c in key):
        raise ValueError("Invalid key format; nothing was written.")
    lines=path.read_text().splitlines() if path.exists() else []
    lines=[s for s in lines if not s.strip().startswith("MODELARK_APIKEY=")]
    lines.append("MODELARK_APIKEY="+key)
    ignore=root/".gitignore"
    if ignore.is_symlink():raise ValueError("Refusing to edit a symlinked ignore file.")
    previous=ignore.read_text() if ignore.exists() else ""
    if ".env" not in previous.splitlines():ignore.write_text(previous.rstrip()+"\n.env\n")
    with tempfile.NamedTemporaryFile("w",dir=root,delete=False) as f:
        os.chmod(f.name,0o600);f.write("\n".join(lines)+"\n")
    Path(f.name).replace(path)
    print("Saved the key in the ignored workspace .env. Run verify-provider before production.")


if __name__=="__main__":
    main()
