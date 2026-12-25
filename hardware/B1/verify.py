"""Run with Python 3 and KiCad 10, from any directory."""
from pathlib import Path
import xml.etree.ElementTree as ET
import tempfile,subprocess,os
os.chdir(Path(__file__).resolve().parent)
def k(*args):subprocess.run(['kicad-cli',*args],check=True)
k('sch','erc','--exit-code-violations','Q4B.kicad_sch','-o','ERC.txt')
k('pcb','drc','--schematic-parity','--all-track-errors','--exit-code-violations','Q4B.kicad_pcb','-o','DRC.txt')
with tempfile.TemporaryDirectory() as d:
 out=str(Path(d)/'nets.xml')
 k('sch','export','netlist','--format','kicadxml','Q4B.kicad_sch','-o',out)
 nets=ET.parse(out).findall('nets/net')
actual=[frozenset(p.get('ref')+'.'+p.get('pin') for p in n.findall('node')) for n in nets]
expected=['J1.1 J1.17','J1.2 J1.14 R1.1','R1.2 D1.1 U1.1','D1.2 U1.2 R2.1','R2.2 J3.1','J2.10 R3.2 D2.1 Q1.2','J2.1 J2.17 U1.3 R5.1','J2.2 J2.14 Q1.3 R5.2','U1.4 R4.1','R4.2 D2.2 R3.1 Q1.1']
expected+=['J1.%d J2.%d'%(i,i) for i in [4,6,7,8,9,11,13,15,16,18]]
expected+=['J1.%d'%i for i in [3,5,10,12]]
want={frozenset(x.split()) for x in expected}
if len(actual)!=len(want) or set(actual)!=want:raise SystemExit(str(set(actual)^want))
print('PASS | 20 nets + 4 explicitly unused pins. No test of real hardware.')
for v in [9,12,14.4,16]:
 i=(v-1.27)/6600
 print('%.1f V -> %.3f mA, each 3k3 %.2f mW'%(v,i*1000,i*i*3300000))
