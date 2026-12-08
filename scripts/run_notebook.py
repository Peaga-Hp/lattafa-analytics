"""Runs a notebook from top to bottom and saves its outputs, using only jupyter_client (already installed).

    python scripts/run_notebook.py notebooks/lead_scoring.ipynb

Warnings (stderr) are not saved, and the run fails if an output would carry the home folder of whoever ran it.
"""

import json
import sys
from pathlib import Path

from jupyter_client.manager import start_new_kernel


def run(path: Path) -> None:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    manager, client = start_new_kernel(cwd=str(path.resolve().parent))
    try:
        count = 0
        for cell in notebook["cells"]:
            if cell["cell_type"] != "code":
                continue
            count += 1
            outputs = []

            def keep(message, outputs=outputs, count=count):
                kind, content = message["msg_type"], message["content"]
                if kind == "stream" and content["name"] == "stdout":
                    outputs.append({"output_type": "stream", "name": "stdout", "text": content["text"]})
                elif kind in ("display_data", "execute_result"):
                    out = {"output_type": kind, "data": content["data"], "metadata": content.get("metadata", {})}
                    if kind == "execute_result":
                        out["execution_count"] = count
                    outputs.append(out)

            reply = client.execute_interactive("".join(cell["source"]), timeout=900, output_hook=keep)
            if reply["content"]["status"] != "ok":
                raise SystemExit(f"cell {count} failed: {reply['content'].get('ename')}")
            cell["outputs"], cell["execution_count"] = outputs, count
    finally:
        client.stop_channels()
        manager.shutdown_kernel(now=True)

    text = json.dumps(notebook, ensure_ascii=False, indent=1) + "\n"
    home = Path.home()
    if any(h in text for h in (str(home), str(home).replace("\\", "\\\\"), home.as_posix())):
        raise SystemExit("an output carries the home folder: notebook not saved")
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{path}: {count} code cells executed")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
