#!/bin/sh
# Native ARM64 build from an immutable upstream revision, no model weights.
set -eu
output=${1:?Usage: build-runtime.sh OUTPUT_DIRECTORY}
source_dir=${2:?Source checkout directory required}
revision=de32b268c4ad55d45f3b7b16c029f4e077f4ba74
if [ ! -d "$source_dir/.git" ]; then
    git init "$source_dir"
    git -C "$source_dir" remote add origin https://github.com/ggml-org/llama.cpp.git
    git -C "$source_dir" fetch --depth 1 origin "$revision"
    git -C "$source_dir" checkout --detach FETCH_HEAD
fi
test "$(git -C "$source_dir" rev-parse HEAD)" = "$revision"
test -z "$(git -C "$source_dir" status --porcelain --untracked-files=no)"
cmake -S "$source_dir" -B "$source_dir/build" \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
    -DGGML_NATIVE=OFF -DGGML_CPU_ARM_ARCH=armv8-a \
    -DGGML_CUDA=OFF -DGGML_VULKAN=OFF -DGGML_OPENMP=OFF \
    -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF
# Job-count policy. The GitHub runner has several cores, but the arm64 userland
# runs under qemu binfmt (not native), and C++ translation units under qemu are
# memory-hungry. An unbounded "nproc" would oversubscribe RAM and get the OOM
# killer invoked; the old hard-coded -j2 is what made the PenGuru runtime build
# (llama.cpp) take hours and pushed the whole S10+ job past its 6h timeout
# (run 48553832400, cancelled at 6h0m16s while still compiling). Default to
# min(nproc, 4); the caller may override NUXEL_BUILD_JOBS (e.g. from CI).
if [ -n "${NUXEL_BUILD_JOBS:-}" ]; then
    jobs=$NUXEL_BUILD_JOBS
else
    jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc 2>/dev/null || echo 2)
    [ "$jobs" -ge 4 ] 2>/dev/null && jobs=4
    [ "$jobs" -ge 1 ] 2>/dev/null || jobs=2
fi
cmake --build "$source_dir/build" --target llama -j "$jobs"
mkdir -p "$output"
cp -a "$source_dir/build/bin/"*.so* "$output/"
worker_dir=$(CDPATH= cd -- "$(dirname -- "$0")/../runtime/llama_cpp" && pwd)
cc -std=c11 -O2 -Wall -Wextra -Werror \
    -I"$source_dir/include" -I"$source_dir/ggml/include" \
    "$worker_dir/worker.c" -L"$output" -Wl,-rpath,/opt/nuxel-llama \
    -lllama -o "$output/penguru-llama-worker"
printf '%s\n' "$revision" > "$output/SOURCE_REVISION"
(cd "$output" && sha256sum *.so* penguru-llama-worker > SHA256SUMS)
