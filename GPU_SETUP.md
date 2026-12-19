# GPU embeddings on Windows

The verified setup uses PyTorch 2.14.1 with CUDA 13.0 and sentence-transformers 6.3.0. The PyTorch wheel includes the CUDA runtime.

Run from the project directory.

```powershell
.\.venv-gpu\Scripts\python.exe embedding_gpu.py
```

The example uses all-MiniLM-L6-v2 and caches its model in .hf-cache.

To recreate the environment with Python 3.13.

```powershell
python -m venv .venv-gpu
.\.venv-gpu\Scripts\python.exe -m pip install 'torch==2.14.1+cu130' --index-url https://download.pytorch.org/whl/cu130
.\.venv-gpu\Scripts\python.exe -m pip install 'sentence-transformers==6.3.0'
```
