"""Scarica e verifica i modelli di Jarvis (idempotente: rieseguirlo non rifà nulla).

Uso: uv run python scripts/setup_models.py [--skip-voice]
- LLM (ADR-004): `ollama pull qwen3.5:9b` se manca, poi l'alias da config/ollama/*.Modelfile.
- TTS (ADR-005): file Kokoro v1.0 in <models_dir>/kokoro, verificati con SHA-256.
- STT (ADR-005): Parakeet TDT v3 (onnx-asr) nella cache HF <models_dir>/hf.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import httpx

from jarvis.core.config import load

BASE_MODEL = "qwen3.5:9b"
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
PARAKEET = "nemo-parakeet-tdt-0.6b-v3"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _ollama_models() -> set[str]:
    out = subprocess.run(["ollama", "list"], capture_output=True, text=True, check=True).stdout
    return {line.split()[0] for line in out.splitlines()[1:] if line.strip()}


def setup_llm(alias: str) -> str:
    models = _ollama_models()
    if BASE_MODEL not in models:
        subprocess.run(["ollama", "pull", BASE_MODEL], check=True)
    if alias in models or f"{alias}:latest" in models:
        return f"LLM: {alias} già presente"
    modelfile = Path(f"config/ollama/{alias}.Modelfile")
    subprocess.run(
        ["ollama", "create", alias, "-f", str(modelfile)], check=True, capture_output=True
    )
    return f"LLM: alias {alias} creato da {modelfile}"


def setup_kokoro(root: Path) -> str:
    root.mkdir(parents=True, exist_ok=True)
    done = []
    for name, sha in KOKORO.items():
        path = root / name
        if path.exists() and _sha256(path) == sha:
            continue
        with httpx.stream("GET", KOKORO_URL + name, follow_redirects=True, timeout=60) as resp:
            resp.raise_for_status()
            with path.open("wb") as fh:
                for chunk in resp.iter_bytes():
                    fh.write(chunk)
        if _sha256(path) != sha:
            path.unlink()
            raise SystemExit(f"hash errato per {name}: file rimosso, riprova")
        done.append(name)
    return f"TTS: Kokoro {'scaricato ' + ', '.join(done) if done else 'già presente e verificato'}"


def setup_parakeet(root: Path) -> str:
    os.environ["HF_HOME"] = str(root / "hf")
    import onnx_asr  # noqa: PLC0415  (extra voice)

    onnx_asr.load_model(PARAKEET)
    return f"STT: {PARAKEET} pronto in {root / 'hf'}"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-voice", action="store_true")
    ns = ap.parse_args()
    cfg = load()
    print(setup_llm(cfg.llm.model))
    if not ns.skip_voice:
        print(setup_kokoro(cfg.app.models_dir / "kokoro"))
        print(setup_parakeet(cfg.app.models_dir))


if __name__ == "__main__":
    main()
