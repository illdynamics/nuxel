import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
# sanity: IpcTxDoUiccAuth
print('usa', emu.run('IpcTxDoUiccAuth',[2,STR,16,STR+32,16]))
