set -eu
for mode in base on off; do
    opts=()
    tree=$BEFORE
    if [ "$mode" != base ];then tree=.;opts=(-DMISTER_ANALOG_ONLY sys/native_vs_guard.v);fi
    if [ "$mode" != off ];then opts+=(-DMISTER_COMPONENT_LUT -DMISTER_COMPONENT_M10K tests/altsyncram_model.sv sys/component_{upload,lut,video}.sv sys/vga_out.sv);fi
    bash tests/analog/interfaces.sh "$tree" "$OUT/$mode-int" "${opts[@]}"
done
