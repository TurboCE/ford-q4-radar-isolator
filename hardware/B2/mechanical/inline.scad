// PCB datum (0,0,0) underside. +Y points to the female plug.
// Guide for fit trials only. Check latch arc, case setback and lead bends.
// Set "piece" from the CLI for separate exports.
piece="assembly";
gap=0.40;
inner=20+2*gap; // A=20 +/-0.25, 18 circuits
start=78; // rear entry plane of female housing
engage=1.5; // trial overlap at wire end; confirm against header skirt
rail=1.4;
module block(x,y,z,w,l,h) { translate([x,y,z]) cube([w,l,h]); }
module base(){
 difference(){
  union(){
   block(-1.8,1,-4,39.6,55,1.4);
   for(i=[0,1]){
    block(i?36.35:-1.8,1,-3,1.45,55,8);
    block(i?34.85:-.4,1,-2.8,1.55,53,2.8);
    block(i?34.85:-.4,54.4,-2.8,1.55,1.6,4.7);
    block(i?36.35:-1.8,56,-4,1.45,9,9);
   }
   block(-1.8,55,-4,39.6,10,1.4);
   hull(){
    block(-1.8,64,-4,39.6,1,1.4);
    block(18-inner/2-rail,start-4,-4,inner+2*rail,1,1.4);
   }
   block(18-inner/2-rail,start-4,-4,inner+2*rail,4+engage,1.4);
   for(x=[18-inner/2-rail,18+inner/2]) block(x,start-4,-3,rail,4+engage,6);
   // two small end stops on wire entry side only
   for(x=[18-inner/2,18+inner/2-1]) block(x,start-1,-3,1,1,2);
  }
  for(x=[3,30.5]) block(x,58,-5,2.5,4,4);
 }
}
module cover(){
 // Full relief for hand soldered tails and optical package. Open both ends.
 block(-1.8,15,10,39.6,49,1.4);
 for(x=[-1.8,36.35])block(x,15,5.05,1.45,49,5.2);
}
if(piece=="base"||piece=="assembly") color("#42586c")base();
if(piece=="cover"||piece=="assembly")color("#8298aa",.4)cover();
if(piece=="assembly"){
 color("#026f5f")block(0,0,0,36,54,1.6);
 color("#eeeeee")block(7,-.5,1.6,22,14.5,8.3);
 color("#eeeeee")block(8,start,-2.6,20,11.05,8.2);
 for(x=[9:1.25:26.6])color("#ca8a04")block(x,51,2,.85,start-51,.85);
 color("#985335")block(32.2,-12,2,1.2,24,1.2);
}
