"""Local text-to-image generation via Hugging Face `diffusers`, running
fully offline on CPU -- the no-API-key, no-billing replacement for the
old Google AI Studio image path.

Model: stabilityai/sd-turbo, a distilled Stable Diffusion checkpoint
that only needs 1-4 inference steps instead of the usual ~50. That step
count is what makes CPU generation workable at all -- a normal SD model
at 50 steps would take minutes per image on CPU; sd-turbo takes a
fraction of that. Weights get pulled from the Hugging Face Hub once on
first use (a couple GB) and are cached locally after that (usually
~/.cache/huggingface) -- every generation after the first call makes no
network requests at all.

License note: sd-turbo ships under Stability AI's non-commercial
research license. Fine for a personal/local project like this one, but
don't reuse this model in anything commercial without checking the
license first.
"""
from __future__ import annotations

import io
import sys
import threading

from backend.config import (
    LLM_PROVIDER,
    LOCAL_IMAGE_CACHE_DIR,
    LOCAL_IMAGE_GUIDANCE_SCALE,
    LOCAL_IMAGE_MODEL,
    LOCAL_IMAGE_SIZE,
    LOCAL_IMAGE_STEPS,
    LOCAL_IMAGE_UNLOAD_OLLAMA,
    OLLAMA_HOST,
)
from backend.logging_utils import get_logger

logger = get_logger(__name__)

# Loaded once per process and reused for every image after that --
# reloading the weights on every call would tack another 10-20s of
# dead time onto each single image, on top of generation itself.
_pipe = None
_device = "cpu"
_pipe_lock = threading.Lock()


def _get_pipeline():
    global _pipe, _device
    if _pipe is not None:
        return _pipe

    with _pipe_lock:
        if _pipe is None:
            import torch
            from diffusers import AutoPipelineForText2Image

            # Use the NVIDIA GPU when this torch build can see one
            # (needs a CUDA build of torch -- a "+cpu" build never will);
            # fall back to CPU otherwise.
            use_cuda = torch.cuda.is_available()
            _device = "cuda" if use_cuda else "cpu"
            dtype = torch.float16 if use_cuda else torch.float32

            logger.info(
                "Loading local image model %s on %s (first call only, may take a "
                "minute and download weights the very first time)...",
                LOCAL_IMAGE_MODEL, _device,
            )
            if not use_cuda:
                logger.warning(
                    "Image generation is running on CPU (torch %s has no CUDA). "
                    "Install a CUDA build of torch for faster, higher-quality images.",
                    torch.__version__,
                )
            kwargs = {"torch_dtype": dtype, "cache_dir": LOCAL_IMAGE_CACHE_DIR}
            try:
                # Half-precision weights on GPU: half the download and VRAM.
                pipe = AutoPipelineForText2Image.from_pretrained(
                    LOCAL_IMAGE_MODEL, variant="fp16" if use_cuda else None, **kwargs
                )
            except (OSError, ValueError) as exc:
                # Only fall back when the model simply has no fp16 variant;
                # any other error (network, missing files) is re-raised so
                # we don't silently download a second, full-size copy.
                if not use_cuda or "variant" not in str(exc).lower():
                    raise
                pipe = AutoPipelineForText2Image.from_pretrained(LOCAL_IMAGE_MODEL, **kwargs)
            pipe.to(_device)
            _pipe = pipe
    return _pipe


def _free_gpu_for_images() -> None:
    """Best-effort: unload Ollama's model from VRAM before generating.

    Only when images run on CUDA with the local Ollama provider. Checks
    /api/ps first so it never triggers a load just to unload. Any error
    is logged and ignored -- worst case generation is slower, not broken.
    """
    if not LOCAL_IMAGE_UNLOAD_OLLAMA or LLM_PROVIDER != "ollama":
        return
    try:
        import torch

        if not torch.cuda.is_available():
            return
        import httpx

        loaded = httpx.get(f"{OLLAMA_HOST}/api/ps", timeout=3).json().get("models") or []
        for m in loaded:
            name = m.get("name") or m.get("model")
            if name:
                httpx.post(
                    f"{OLLAMA_HOST}/api/generate",
                    json={"model": name, "keep_alive": 0},
                    timeout=30,
                )
                logger.info("Unloaded Ollama model %s to free VRAM for images", name)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Couldn't unload Ollama before image generation: %s", exc)


def generate_image_bytes(prompt: str) -> bytes:
    """Runs local text-to-image generation and returns PNG bytes.

    Raises RuntimeError on any failure (missing deps, out-of-memory,
    a corrupted/incomplete cached download, etc.) --
    generate_and_place_images in backend/reducer/images.py catches this
    and drops a visible "[IMAGE GENERATION FAILED]" note into the post
    instead of failing the whole run.
    """
    _free_gpu_for_images()
    try:
        pipe = _get_pipeline()
    except ImportError as exc:
        raise RuntimeError(
            f"Local image generation isn't installed in this Python environment "
            f"({sys.executable}). Run: pip install -r requirements.txt using that "
            f"same environment's pip (e.g. venv\\Scripts\\python -m pip install "
            f"-r requirements.txt on Windows)."
        ) from exc

    steps = LOCAL_IMAGE_STEPS or (4 if _device == "cuda" else 2)
    try:
        result = pipe(
            prompt=prompt,
            num_inference_steps=steps,
            guidance_scale=LOCAL_IMAGE_GUIDANCE_SCALE,
            width=LOCAL_IMAGE_SIZE,
            height=LOCAL_IMAGE_SIZE,
        )
    except Exception as exc:
        raise RuntimeError(f"Local image generation failed: {exc}") from exc

    image = result.images[0]
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()
