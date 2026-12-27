#!/bin/sh
# Copy the built models into godot/assets (tbm falls back to godot_dev, then the stub, until build/tbm.glb exists).
# usage: ./sync_assets.sh [--dev]     --dev prefers build/godot_dev.glb
cd "$(dirname "$0")" || exit 1
B=../build
mkdir -p assets
order="tbm godot_dev stub"
[ "$1" = "--dev" ] && order="godot_dev tbm stub"
for s in $order; do
	if [ -f "$B/$s.glb" ]; then
		cp "$B/$s.glb" assets/tbm.glb && cp "$B/$s.json" assets/tbm.json && echo "assets/tbm.glb <- build/$s.glb"
		break
	fi
done
for n in launch ring; do
	if [ -f "$B/$n.glb" ]; then
		cp "$B/$n.glb" "assets/$n.glb" && cp "$B/$n.json" "assets/$n.json" && echo "assets/$n.glb <- build/$n.glb"
	else
		echo "assets/$n.glb: build/$n.glb does not exist yet, skipped"
	fi
done
# Joint names must survive import: Godot would otherwise eat suffixes such as _wheel, _col or _loop.
for n in tbm launch ring; do
	[ -f "assets/$n.glb.import" ] || sed "s/@NAME@/$n/" import_template.txt > "assets/$n.glb.import"
done
