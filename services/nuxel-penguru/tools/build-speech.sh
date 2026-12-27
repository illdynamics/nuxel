#!/bin/sh
set -eu
out=${1:?output directory}; src=${2:?source checkout}
revision=5f9823760117f500ebce2527cbb2314572f5fcd6
if [ ! -d "$src/.git" ]; then
 git init "$src"
 git -C "$src" remote add origin https://github.com/ggml-org/whisper.cpp.git
 git -C "$src" fetch --depth 1 origin "$revision"
 git -C "$src" checkout --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$revision"
test -z "$(git -C "$src" status --porcelain --untracked-files=no)"
cmake -S "$src" -B "$src/build" -DCMAKE_BUILD_TYPE=Release \
 -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_CPU_ARM_ARCH=armv8-a \
 -DGGML_CUDA=OFF -DGGML_VULKAN=OFF -DGGML_OPENMP=OFF -DWHISPER_BUILD_TESTS=OFF
# Job-count policy. The GitHub runner has several cores, but the arm64 userland
# runs under qemu binfmt (not native), and C++ translation units under qemu are
# memory-hungry. An unbounded "nproc" would oversubscribe RAM and get the OOM
# killer invoked; the old hard-coded -j2 is what made the PenGuru runtime
# builds take hours and push the whole S10+ job past its 6h timeout. Default to
# min(nproc, 4); the caller may override NUXEL_BUILD_JOBS (e.g. from CI).
if [ -n "${NUXEL_BUILD_JOBS:-}" ]; then
    jobs=$NUXEL_BUILD_JOBS
else
    jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc 2>/dev/null || echo 2)
    [ "$jobs" -ge 4 ] 2>/dev/null && jobs=4
    [ "$jobs" -ge 1 ] 2>/dev/null || jobs=2
fi
cmake --build "$src/build" --target whisper-cli -j "$jobs"
mkdir -p "$out"
cp "$src/build/bin/whisper-cli" "$out/whisper-cli"
printf '%s\n' "$revision" > "$out/SOURCE_REVISION"
