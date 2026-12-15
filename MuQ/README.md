# Optional Agentic Loop adapter

The adapter expects the compatible Toolkit MuQ worker, runtime, and model assets that you obtained separately and are authorized to use. This repository does not include third-party extension source or weights. Place a compatible local bundle in this directory:

- model_manifest.json: array of objects with id, filename, bytes and sha256 for audio, text, frontend, tokenizer (and optional license)
- models/<filename>
- src/song-loop/muq/worker.js
- vendor/muq-onnxruntime/ort.webgpu.min.mjs and the matching runtime WASM / module files

The worker must implement the Toolkit v0.40.0 rank message protocol. This is an optional advanced integration, not a standalone model installer. Model weights used in the original test were licensed CC BY-NC 4.0; respect the actual license of your copy. Do not distribute third-party code or models without permission. Use the original Toolkit separately if these prerequisites are unavailable.
