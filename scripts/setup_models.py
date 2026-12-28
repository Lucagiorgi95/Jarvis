"""Scarica e verifica i modelli di Jarvis (idempotente: rieseguirlo non rifà nulla).

Uso: uv run python scripts/setup_models.py [--skip-voice]
- LLM (ADR-004): `ollama pull qwen3.5:9b` se manca, poi l'alias da config/ollama/*.Modelfile.
- TTS (ADR-013): Pocket TTS italiano e voce "giovanni" in <models_dir>/pocket; Kokoro v1.0
  (alternativa, usato dai benchmark) in <models_dir>/kokoro. Verificati con SHA-256.
- STT (ADR-005): Parakeet TDT v3 (onnx-asr) nella cache HF <models_dir>/hf.
- Ricerca web (ADR-014), solo con `integrations.web.enabled`: SearXNG in <models_dir>/searxng.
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
POCKET_URL = "https://huggingface.co/kyutai/pocket-tts-without-voice-cloning/resolve/"
POCKET = {  # nome locale: (revisione/percorso, SHA-256)
    "model.safetensors": (
        "1e08e6a23401048648a9fdcfde2f89348215c2a7/languages/italian_24l/model.safetensors",
        "6a751f14c46c6d623d5bfc105cd816c1b96d37dd4566553032d940187bfd2944",
    ),
    "tokenizer.json": (
        "4e1e0a3e611c51c0b4ed8174fc10f32a54644303/languages/italian_24l/tokenizer.json",
        "4bc1c0d4d54f9480183e94c94cfabf74fd89b0912537d4ef607d1982c4a381ec",
    ),
    "giovanni.safetensors": (
        "a7056f505a4a8ca72d8b5fb1440071d6f1a35739/languages/italian_24l/embeddings/"
        "giovanni.safetensors",
        "5f393cc6b48c14dfacb7f802a02a72f4f5bb06bc8f07c11efc781b2ef68421ae",
    ),
}
PARAKEET = "nemo-parakeet-tdt-0.6b-v3"
SEARXNG_URL = "https://github.com/searxng/searxng"
SEARXNG_COMMIT = "34c191342322802232b0769e07c3bf5c48e22a93"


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


def _fetch(label: str, root: Path, files: dict[str, tuple[str, str]]) -> str:
    """`files`: nome locale → (URL, SHA-256). Scarica solo ciò che manca o non corrisponde."""
    root.mkdir(parents=True, exist_ok=True)
    done = []
    for name, (url, sha) in files.items():
        path = root / name
        if path.exists() and _sha256(path) == sha:
            continue
        with httpx.stream("GET", url, follow_redirects=True, timeout=60) as resp:
            resp.raise_for_status()
            with path.open("wb") as fh:
                for chunk in resp.iter_bytes():
                    fh.write(chunk)
        if _sha256(path) != sha:
            path.unlink()
            raise SystemExit(f"hash errato per {name}: file rimosso, riprova")
        done.append(name)
    return f"TTS: {label} {'scaricato ' + ', '.join(done) if done else 'già presente e verificato'}"


def setup_kokoro(root: Path) -> str:
    return _fetch("Kokoro", root, {name: (KOKORO_URL + name, sha) for name, sha in KOKORO.items()})


def setup_pocket(root: Path) -> str:
    files = {name: (POCKET_URL + path, sha) for name, (path, sha) in POCKET.items()}
    return _fetch("Pocket TTS", root, files)


def setup_parakeet(root: Path) -> str:
    os.environ["HF_HOME"] = str(root / "hf")
    import onnx_asr  # noqa: PLC0415  (extra voice)

    onnx_asr.load_model(PARAKEET)
    return f"STT: {PARAKEET} pronto in {root / 'hf'}"


def setup_searxng(root: Path) -> str:
    """Il commit fissato fa da hash. Solo `searx/`: altrove ci sono nomi non validi su Windows."""
    done = root / "installed-commit"
    if done.exists() and done.read_text() == SEARXNG_COMMIT:
        return "Ricerca web: SearXNG già presente"
    # git controlla anche i nomi che sparse-checkout non scrive
    git = ["git", "-C", str(root), "-c", "core.protectNTFS=false"]
    venv = str(root / ".venv")
    for cmd in (
        ["git", "init", "-q", str(root)],
        [*git, "sparse-checkout", "set", "searx"],
        [*git, "fetch", "-q", "--depth", "1", SEARXNG_URL, SEARXNG_COMMIT],
        [*git, "checkout", "-q", "FETCH_HEAD"],
        ["uv", "venv", "-q", "--allow-existing", "--python", "3.12", venv],
    ):
        subprocess.run(cmd, check=True)
    pip = ["uv", "pip", "install", "-q", "--python", venv, "-r", str(root / "requirements.txt")]
    # l'antivirus a volte blocca gli .exe appena scritti da uv: ripetendo, installa ciò che manca
    if all(subprocess.run(pip, check=False).returncode for _ in range(3)):
        raise SystemExit("dipendenze di SearXNG non installate: rilancia questo script")
    done.write_text(SEARXNG_COMMIT)
    return f"Ricerca web: SearXNG {SEARXNG_COMMIT[:7]} installato in {root}"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-voice", action="store_true")
    ns = ap.parse_args()
    cfg = load()
    print(setup_llm(cfg.llm.model))
    if cfg.integrations.web.enabled:
        print(setup_searxng(cfg.app.models_dir / "searxng"))
    if not ns.skip_voice:
        print(setup_pocket(cfg.app.models_dir / "pocket"))
        print(setup_kokoro(cfg.app.models_dir / "kokoro"))
        print(setup_parakeet(cfg.app.models_dir))


if __name__ == "__main__":
    main()
