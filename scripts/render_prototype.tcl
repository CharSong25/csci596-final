# Real VMD geometry and per-frame scalar colors, generated from exported MD states.
set root [file normalize $env(MDTS_RENDER)]
set vmax $env(MDTS_COLOR_MAX)
color Display Background white
display projection Orthographic
display depthcue off
display shadows off
display ambientocclusion off
axes location off
stage location off
color scale method BGR
render aasamples TachyonInternal 4
set audit [open [file join $root vmd_audit.csv] w]
puts $audit "stride,frame,atom,x,y,z,kinetic_energy"
foreach stride {1 10 100} {
    set m [mol new [file join $root s$stride.xyz] type xyz waitfor all autobonds off]
    mol delrep 0 $m
    mol representation VDW 0.35 12
    mol color User
    mol selection all
    mol material Opaque
    mol addrep $m
    mol scaleminmax $m 0 0 $vmax
    mol colupdate 0 $m on
    set sel [atomselect $m all]
    set infile [open [file join $root s$stride.energy] r]
    set frame 0
    while {[gets $infile values]>=0} {
        $sel frame $frame
        $sel set user $values
        incr frame
    }
    close $infile
    if {$frame != 60} {error "Expected 60 display frames"}
    display resetview
    rotate x by -18
    rotate y by -28
    scale by 0.88
    for {set i 0} {$i<60} {incr i} {
        animate goto $i
        $sel frame $i
        set atom 0
        foreach coord [$sel get {x y z}] kinetic [$sel get user] {
            puts $audit [join [concat [list $stride $i $atom] $coord [list $kinetic]] ,]
            incr atom
        }
        display update
        render TachyonInternal [file join $root [format "s%d_%03d.tga" $stride $i]]
    }
    $sel delete
    mol delete $m
}
close $audit
puts "MDTS_RENDER_SUCCESS"
exit
