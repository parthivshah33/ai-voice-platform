import os
from pathlib import Path

os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parent / ".hf-cache"))

import torch
from sentence_transformers import SentenceTransformer


def main():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Check the NVIDIA driver and PyTorch build.")
    print(f"PyTorch {torch.__version__}, CUDA {torch.version.cuda}")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cuda")
    embeddings = model.encode(
        ["A company representative answers questions.", "The voice agent helps customers."],
        batch_size=8,
        normalize_embeddings=True,
        convert_to_tensor=True,
    )
    print(f"Embedding shape: {tuple(embeddings.shape)}, device: {embeddings.device}")


if __name__ == "__main__":
    main()
