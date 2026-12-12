set -eu
tb="$PWD/tests/analog/native_tb.sv"
for use in off on; do
    for kind in before after; do
        opts=()
        tree=$BEFORE
        if [ "$kind" = after ];then opts+=(-DMISTER_ANALOG_ONLY sys/native_vs_guard.v);tree=$PWD;fi
        if [ "$use" = on ];then opts+=(-DMISTER_COMPONENT_LUT -DMISTER_COMPONENT_M10K sys/component_{upload,video,lut}.sv tests/altsyncram_model.sv);fi
        dst="$OUT/$kind-$use"
        (cd "$tree"; iverilog -g2012 -i -DMISTER_DISABLE_ALSA -DMISTER_DISABLE_ADAPTIVE -s native_tb -o "$dst.vvp" "${opts[@]}" sys/sys_top.v sys/osd.v sys/scanlines.v sys/vga_out.sv "$tb")
        vvp "$dst.vvp" > "$dst.raw"
        grep -E '^ *[0-9]+ ' "$dst.raw" > "$dst.pins"
        test "$(wc -l < "$dst.pins")" -eq 32736
        sha256sum "$dst.pins"
    done
    cmp "$OUT/before-$use.pins" "$OUT/after-$use.pins"
    echo "PASS $use native pin differential"
done
