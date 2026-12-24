"""Small independent CPU depth pass + rig checks for the 238-frame inspection."""
from cpu import *
from collections import defaultdict
def groups(machine):
    return {key:np.array([i for i,name in enumerate(machine.names) if test(name)],int)
      for key,test in [('low',lambda n: group(n)==1), ('high',lambda n:group(n)==2),
       ('lp_axis',lambda n:n=='compressor_shaft'),('hp_axis',lambda n:n=='hp_tube'),
       ('lp_rotors',lambda n:n.startswith('compressor') and n[-1].isdigit() and group(n)==1),
       ('hp_rotors',lambda n:n.startswith('compressor') and n[-1].isdigit() and group(n)==2),
       ('bearing',lambda n:n.startswith('bearing')),('casing',lambda n:n.startswith(('spool_shell','stator','fastener_ring'))),
       ('inlet',lambda n:n.startswith('inlet')), ('hood',lambda n:n.startswith('fairing')),
       ('cone',lambda n:n=='carrier0'),('turbine', lambda n:n.startswith('turbine')),
       ('combustors',lambda n:n.startswith('combustion')),('outlet',lambda n:n=='secondary')]}
def survey_cpu():
    rig=Machine()
    labels=groups(rig)
    assert len(set(h['src_id'] for h in rig.parts))==81
    assert len(labels['lp_rotors'])==len(labels['hp_rotors'])==7
    all_rows=[]
    for f in range(238):
        frame=shot(f)
        im,depth,idx=photo(rig,frame,f,480)
        nz=depth>0
        count=np.bincount(idx.ravel(),minlength=len(rig.names)+1)[1:]/depth.size
        row={key:round(float(np.sum(count[value])),5) for key,value in labels.items()}
        row.update(f=f,nearest=round(1/float(depth.max()),6),coverage=round(float(nz.mean()),6))
        all_rows.append(row)
    for start,end in [(0,59),(59,119),(119,178),(178,238)]:
        print(start,end)
        for name in ['coverage','nearest',*labels.keys()]:
            series=[r[name] for r in all_rows[start:end]]
            if max(series)<.0001:continue
            print(f'{name:13s} {min(series):.5f} {max(series):.5f} {start+int(np.argmax(series)):03d}')
    return all_rows
if __name__=='__main__':
    values=survey_cpu()
    (HERE/'projection.json').write_text(json.dumps(values,indent=1),encoding='utf8')
