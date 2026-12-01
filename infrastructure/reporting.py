import json
from pathlib import Path
from .core import verdict,sha256
def save(root,summary):
    out=Path(root)/'results';out.mkdir(exist_ok=True)
    mode=summary['mode']
    name='selftest_summary.json' if mode=='selftest' else 'ci_summary.json'
    (out/name).write_text(json.dumps(summary,indent=2)+'\n')
    if mode=='selftest': return
    (out/'requirement_matrix.md').write_text('# Requirements\n\n'+'\n'.join('- '+k+': '+v for k,v in summary['requirements'].items())+'\n')
    (out/'next_iteration.md').write_text('# Next iteration\n\n'+'\n'.join('- '+c['id']+' ['+c['status']+']: '+c['next_action'] for c in summary['checks'] if c['status']!='PASS')+'\n')
