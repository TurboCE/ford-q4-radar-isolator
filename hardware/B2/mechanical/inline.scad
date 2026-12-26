// B2H fit study, mm. PCB underside at (8,0,0). +Y points toward Box.
// Export base and cover separately. Verify latch, solder and cable clearance.
piece="assembly";
module base(){
 difference(){
  union(){
    translate([6.2,1,-4]) cube([23.6,67.5,1.4]);
    translate([6.2,1,-3]) cube([1.6,53,8]);
    translate([28.2,1,-3]) cube([1.6,53,8]);
    translate([7.75,1,-2.8]) cube([0.6,42,2.8]);
    translate([7.75,43.4,-2.8]) cube([0.6,1.6,4.7]);
    translate([27.65,1,-2.8]) cube([0.6,42,2.8]);
    translate([27.65,43.4,-2.8]) cube([0.6,1.6,4.7]);
    translate([6.2,63,-3]) cube([1.4,5.5,6]);
    translate([28.4,63,-3]) cube([1.4,5.5,6]);
    translate([7.6,66,-3]) cube([1,1,2]);
    translate([27.4,66,-3]) cube([1,1,2]);
  }
    translate([9,47,-5]) cube([2.5,4,4]);
    translate([24.5,47,-5]) cube([2.5,4,4]);
 }
}
module cover(){
    translate([6.2,22,10]) cube([23.6,31,1.4]);
    translate([6.2,22,5.05]) cube([1.6,31,5.1]);
    translate([28.2,22,5.05]) cube([1.6,31,5.1]);
}
if(piece=="base"||piece=="assembly") color("#42586c")base();
if(piece=="cover"||piece=="assembly")color("#8298aa",.4)cover();
if(piece=="assembly"){
 color("#026f5f")translate([8,0,0])cube([20,43,1.6]);
 color("#eeeeee")translate([8,-.5,1.6])cube([20,14.5,8.3]);
 color("#eeeeee")translate([8,67,-2.6])cube([20,11.05,8.2]);
 // Simplified bottom component clearance envelopes
 for(v=[[21.7,19],[17.5,22.8],[24.6,22.5],[20.3,26]])
  color("#212326")translate([v[0],v[1],-1.6])cube([2.6,5.8,1.6]);
}
