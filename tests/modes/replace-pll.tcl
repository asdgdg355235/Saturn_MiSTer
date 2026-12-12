# The VCO and its two dependent output counters must use one clock source.
# These records come from the fitted nominal Clock Summary.
set table [open nominal-clock-model.tcl r]
eval [read $table]
close $table
lassign $video_ratio num den
create_generated_clock -name $saturn_vco_name -source $saturn_vco_source \
    -master_clock $saturn_reference -multiply_by [expr {8*$num}] \
    -divide_by $den -duty_cycle 50 $saturn_vco_target
derive_clock_uncertainty
