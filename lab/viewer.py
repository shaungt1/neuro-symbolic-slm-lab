"""Netron, served on its own loopback port, for one known file at a time."""

from . import folders
from .models import ggufs, homes, locate, manifest, registry

PORT = 8091
KINDS = ("*.onnx", "*.gguf", "*.safetensors")


def files(model):
    """A model's own files, after any ONNX graphs that were exported from it."""
    if model not in {m["id"] for m in registry()}:
        raise KeyError(model)
    graphs = [p for folder, _ in homes() if manifest(folder).get("base") == model
              for p in sorted(folder.glob("*.onnx"))]  # fmt: skip
    entry = folders.read()["models"].get(model)
    if entry and entry["file"]:
        return graphs + [p for p in ggufs(model) if p.suffix == ".gguf"]  # Netron goes by the ending.
    return graphs + [p for kind in KINDS for p in sorted(locate(model).glob(kind))]


def listing(model):
    rows = []
    for f in files(model):
        meta = manifest(f.parent)
        rows.append(dict(
            name=f"{f.parent.name}/{f.name}", bytes=f.stat().st_size,
            graph=f.suffix == ".onnx", note=meta.get("graph"),
        ))  # fmt: skip
    return rows


def show(model, name):
    file = next((f for f in files(model) if f"{f.parent.name}/{f.name}" == name), None)
    if not file:
        raise ValueError("Unknown file")
    import netron

    netron.stop(("127.0.0.1", PORT))
    netron.start(str(file), address=("127.0.0.1", PORT), browse=False)
    return dict(url=f"http://127.0.0.1:{PORT}")
