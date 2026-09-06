"""Audit original source with the sole explicit C114 0.15 mm translation exception."""
from pathlib import Path
import sys,re,collections,json,hashlib
R=Path.cwd();sys.path[:0]=[str(R/'scripts'),str(R/'build/routing-deps'),str(R/'build/card-completion-general-final')]
import import_eight_general_rework as a
from eight_finish_helpers import *
src=R/'build/card-completion-eight-manual-eedata16/candidate.kicad_pcb';dst=Path(sys.argv[1])
def scoped(source,candidate):
 def rows(path):
  result=[];moved=[]
  for block in a.token_guard.top(Path(path).read_text(encoding='utf8')):
   kind=a.token_guard.tokens(block)[1]
   if kind in ('segment','arc','via'):continue
   if kind=='zone':block=a.token_guard.without_fill(block)
   if kind=='footprint' and re.search(r'\(property\s+"Reference"\s+"C114"',block):
    match=re.search(r'\(at\s+[^)]+\)',block);moved.append(match.group(0));block=block[:match.start()]+'(at C114_EXPLICIT_X C114_EXPLICIT_Y 180)'+block[match.end():]
   result.append(a.token_guard.tokens(block))
  return collections.Counter(result),moved
 aa,old=rows(source);zz,new=rows(candidate)
 assert old==['(at 106.27 114.1875 180)'],old
 assert new==['(at 106.27 114.3375 180)'],new
 assert aa==zz,'Changed nonCu tokens beyond explicitly allowed C114 footprint position'
 return {'pass':True,'all_non_copper_tokens_exact_except_C114_footprint_at':True,'C114_original_at':old[0],'C114_candidate_at':new[0],'C114_side_orientation_reference_value_all_pad_geometry_local_positions_nets_fields_models_and_other_tokens_exact':True,'other306_footprints_and_all_zones_stack_drawings_exact':True,'source_was_original_65e_not_normalized':True}
a.non_copper_token_guard=scoped
report={'source':str(src),'source_sha256':sha(src),'candidate':str(dst),'candidate_sha256':sha(dst),'scope':'Explicit C114 +0.15 mm Y translation; all electrical/full partition audits compare actual original source.'}
a.full_audit(src,dst,report);write(dst.with_suffix('.audit.json'),report);print('FULL_PASS',report['candidate_sha256'],report['counts'],flush=True)
