from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
old='''		if (c->busy != NULL && __atomic_load_n(&c->busy->count, __ATOMIC_RELAXED) > 0 &&
		    __atomic_load_n(&c->busy->count, __ATOMIC_RELAXED) <= 2) {
'''
new='''		if (c->busy != NULL && __atomic_load_n(&c->busy->count, __ATOMIC_RELAXED) > 0) {
'''
assert old in s
s=s.replace(old,new,1)
p.write_text(s)
