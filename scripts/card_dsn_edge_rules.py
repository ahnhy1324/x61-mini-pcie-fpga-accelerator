"""DSN board-edge clearance supplement; never changes board geometry.

Call after route_card_a3.dsn_via_clearance_rules(), before or after fixed wiring.
Freerouting 2.4.1 / KiCad `(unit um)` export only. Inspect in native KiCad after SES.
"""
from pathlib import Path
import argparse,re,json,hashlib

def scope_end(text,start):
 depth=0;quoted=False;escaped=False
 for pos in range(start,len(text)):
  ch=text[pos]
  if quoted:
   if escaped:escaped=False
   elif ch=='\\':escaped=True
   elif ch=='"':quoted=False
  elif ch=='"':quoted=True
  elif ch=='(':depth+=1
  elif ch==')':
   depth-=1
   if depth==0:return pos+1
 raise ValueError('unclosed scope')

def add_edge_rules(text):
 assert '(unit um)' in text
 assert '(clearance_class EDGE)' not in text and not re.search(r'\(class\s+EDGE\b',text)
 start=re.search(r'\(structure\s',text).start();end=scope_end(text,start)
 structure=text[start:end]
 boundary=re.search(r'\(boundary\s',structure);assert boundary
 bstart=start+boundary.start();bend=scope_end(text,bstart)
 assert '(clearance_class ' not in text[bstart:bend], 'Existing boundary class requires explicit review'
 nstart=re.search(r'\(network\s',text).start();nend=scope_end(text,nstart)
 classes=[]
 for match in re.finditer(r'\(class\s+("(?:[^"\\]|\\.)*"|[^\s()]+)',text[nstart:nend]):
  cstart=nstart+match.start();cend=scope_end(text,cstart);body=text[cstart:cend]
  # These preexisting rules guarantee per-item classes are initialized before edge pairs.
  assert '(type wire_via)' in body,'Run reviewed via-clearance helper first'
  widths=[float(v) for v in re.findall(r'\(width\s+([\d.]+)\)',body)];assert widths
  classes.append({'name':match.group(1),'wire_edge_um':501.,'via_edge_um':501.+max(0.,max(widths)/2.-200.)})
 assert classes
 edits=[(bend-1,'\n      (clearance_class EDGE)\n    '),(end-1,'\n    (rule (clearance 125 (type wire_EDGE)))\n  ')]
 rules=['\n    (class EDGE (rule (width 150) (clearance 125)))']
 for c in classes:
  rules.append(f'    (class_class (classes {c["name"]} EDGE)\n      (rule (clearance {c["wire_edge_um"]:g} (type wire_wire))\n            (clearance {c["via_edge_um"]:g} (type via_wire))))')
 edits.append((nend-1,'\n'.join(rules)+'\n  '))
 for offset,addition in sorted(edits,reverse=True):text=text[:offset]+addition+text[offset:]
 return text,classes

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
 assert a.input.resolve()!=a.output.resolve()
 source=a.input.read_text(encoding='utf-8');text,classes=add_edge_rules(source)
 a.output.write_text(text,encoding='utf-8',newline='\n')
 print(json.dumps({'classes':classes,'input_sha256':hashlib.sha256(a.input.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest()},indent=2))
