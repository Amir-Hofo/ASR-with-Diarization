## Preparing Offline Build Dependencies

To build the Docker image without an internet connection, the required Python wheels and Debian packages must be downloaded in advance.

Run the following commands from the project root directory.

### 1. Python Packages (`wheelhouse/`)

Download all Python dependencies specified in `requirements.txt` into the `wheelhouse/` directory:

```bash
mkdir -p wheelhouse

pip download \
    -r requirements.txt \
    --dest ./wheelhouse \
    --extra-index-url https://download.pytorch.org/whl/cu126
```

just for single package:
```bash
pip download pytest==8.3.4 --dest ./wheelhouse
```

The additional package index is used to download PyTorch packages compatible with CUDA 12.6.

### 2. Debian Packages (`debian_packages/`)

Download the required Debian packages and their dependencies using a temporary Docker container:

```bash
mkdir -p debian_packages

docker run --rm \
    -v "$(pwd)/debian_packages:/debian_packages" \
    python:3.10-slim-bookworm \
    bash -c "apt-get update && apt-get install -y --download-only --no-install-recommends ffmpeg libgomp1 vim curl && cp /var/cache/apt/archives/*.deb /debian_packages/"
```

This command downloads `ffmpeg`, `libgomp1`, and their required dependencies without installing them permanently. The downloaded `.deb` files are copied into the project's `debian_packages/` directory.

The temporary container is automatically removed after the command finishes.