#!/bin/bash
# Compila paquetes Blood a wasm dentro de WSL, sobre ext4 y en paralelo.
# Uso (Git Bash): scripts/blood.sh wasm hum_audio.root:audio hum_app.root:app
#                 scripts/blood.sh run "check audio"      (cualquier verbo de blood)
# BLOOD_WS cambia la copia de trabajo y la salida (dist-X, target-X), para que dos procesos no compartan almacén.
set -euo pipefail
case "$(uname -s)" in MINGW*|MSYS*)
  root="$(cd "$(dirname "$0")/.." && pwd)"
  win="/mnt${root}"
  exec env -i SYSTEMROOT="${SYSTEMROOT:-C:\\Windows}" MSYS_NO_PATHCONV=1 /c/Windows/System32/wsl.exe -d Ubuntu -- env PATH=/usr/local/bin:/usr/bin:/bin BLOOD_WS="${BLOOD_WS:-}" bash "$win/scripts/blood.sh" "$@" ;;
esac
src="$(cd "$(dirname "$0")/.." && pwd)"
ws="$HOME/human-build/${BLOOD_WS:-main}"
sal="${BLOOD_WS:+-$BLOOD_WS}"; dst="$src/target$sal"; dist="$src/dist$sal"
mkdir -p "$ws/tree/target"
export PATH="$HOME/.blood/bin:$PATH" BLOOD_CALLS=off
rsync -a --delete --exclude=/node_modules --exclude=/work --exclude='/dist*' --exclude='/target*' --exclude=.git --include='*/' --include='*.blood' --include='*.json' --include='*.js' --include='*.css' --include='*.glsl' \
  --include='public/**' --exclude='*' \
  --filter='P /target/' --filter='P /assets/' --filter='P /sitio/public/' "$src/" "$ws/tree/" 2>/dev/null || true
cd "$ws/tree"
mode="$1"; shift
if [ "$mode" = run ]; then
  exec blood --db "$ws/store" $1
fi
mkdir -p "$dst"
if [ "$mode" = sitio ]; then
  # el generador lee copias de los recursos y deja la página lista en dist/
  blood --db "$ws/store-sitio" build hum_sitio.main -o target/sitio >/dev/null
  mkdir -p target/js assets sitio/public
  cp "$dst"/js/*.js target/js/; cp "$dst"/*.wasm target/; cp "$src/sitio/human.css" sitio/human.css
  rsync -a --delete "$src/assets/" assets/; rsync -a --delete "$src/sitio/public/" sitio/public/
  rm -rf "$ws/dist"; ./target/sitio "$ws/dist" "$1"
  mkdir -p "$dist"; rsync -a --delete "$ws/dist/" "$dist/"
  exit 0
fi
pids=()
for spec in "$@"; do
  root="${spec%%:*}"; out="${spec##*:}"
  ( blood --db "$ws/store-$out" build "$root" -o "target/$out.wasm" --emit cdylib --target wasm32-unknown-unknown --opt z \
      && cp "target/$out.wasm" "$dst/$out.wasm" && echo "$out.wasm $(stat -c %s "target/$out.wasm") B" ) & pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait "$p" || rc=1; done; exit $rc
