set sats 0
foreach_in_collection c [get_clocks *] {
    set name [get_clock_info $c -name]
    set i [lsearch -exact $saturn_clock_names $name]
    if {$i < 0} {continue}
    incr sats
    set p [get_clock_info $c -period]
    lassign [get_clock_info $c -waveform] rise fall
    set expected [expr {1.0e9/($video_hz*(1+$i))}]
    if {abs($p-$expected)>0.002 || abs($rise)>0.002 || abs($fall-$p/2)>0.002} {
        error "Incorrect effective period $p or waveform $rise $fall for $name"
    }
    puts "Saturn PLL $i effective period=$p expected=$expected waveform=$rise $fall"
}
if {$sats != 2} {error "Expected two fitted Saturn output clocks, found $sats"}
