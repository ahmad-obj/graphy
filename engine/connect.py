"""Write a small machine-local skill pointer. No runtime copies or shell profile edits."""
from pathlib import Path
import argparse
import shlex

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('skills_directory', type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
target = args.skills_directory.expanduser().resolve() / 'graphy-studio'
header = (root / 'SKILL.md').read_text().split('---',2)[1]
try:
    target.mkdir(parents=True)
    (target / 'SKILL.md').write_text(f"""---{header}---

Read `{root}/SKILL.md` for the current workflow. Use this checkout for every command.

```sh
cd {shlex.quote(str(root))}
./studio help
```

Resolve user input and output paths against the original workspace before changing directories.
Use absolute paths for those files. Retain the caller's permissions and project instructions.
""")
except OSError as exc:
    parser.error(str(exc))
print(target)
