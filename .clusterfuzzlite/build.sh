#!/bin/bash -eu
# Constrói os alvos de fuzzing em $OUT, seguindo o exemplo para Python da
# documentação do ClusterFuzzLite. As dependências vêm da lista fixada por
# hash; o pacote entra pelo PYTHONPATH, sem instalação fora da lista.
pip3 install --require-hashes -r requirements-dev.txt
export PYTHONPATH="$SRC/mcp-portal-transparencia/src"

for fuzzer in $(find "$SRC/mcp-portal-transparencia/fuzz" -name '*_fuzzer.py'); do
  fuzzer_basename=$(basename -s .py "$fuzzer")
  fuzzer_package=${fuzzer_basename}.pkg
  pyinstaller --distpath "$OUT" --onefile --name "$fuzzer_package" "$fuzzer"
  # Wrapper de execução. O alvo é Python puro, sem extensões nativas do
  # projeto, então sem LD_PRELOAD do sanitizer (a documentação recomenda
  # retirar nesse caso).
  echo "#!/bin/sh
# LLVMFuzzerTestOneInput for fuzzer detection.
this_dir=\$(dirname \"\$0\")
ASAN_OPTIONS=\$ASAN_OPTIONS:symbolize=1:external_symbolizer_path=\$this_dir/llvm-symbolizer:detect_leaks=0 \
\$this_dir/$fuzzer_package \$@" > "$OUT/$fuzzer_basename"
  chmod +x "$OUT/$fuzzer_basename"
done
