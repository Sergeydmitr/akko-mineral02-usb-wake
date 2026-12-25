from pathlib import Path
import struct,hashlib,sys
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE
from unicorn.arm_const import *
if not __debug__: raise RuntimeError()
stock=Path(sys.argv[1]).read_bytes()
a6=Path('Akko-REV0009-A6-Stock-USB.bin').read_bytes()
assert hashlib.sha256(stock).hexdigest()=='16af4ed9986adb00383764feffc9811d402231def8a475699d4268f3f383e0b7'
assert len(a6)==262144 and a6[:0x1a0]==stock[:0x1a0]
base=0x8000000
def test(b,keys):
    m=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    for a,n in [(base,0x40000),(0x20000000,0x9000),(0x40000000,0x20000),(0xe000e000,0x2000),(0x1fffe000,0x1000)]:m.mem_map(a,n)
    m.mem_write(base,b)
    def wr(a,v):m.mem_write(a,struct.pack('<I',v))
    def rd(a):return struct.unpack('<I',m.mem_read(a,4))[0]
    rows=struct.unpack_from('<6I',b,0x11270)
    assert b[0x109b4:0x109b6]==b'\x29\0'
    state={'scan':-1,'ms':10}
    log=[]
    def hook(cpu,pc,size,data):
        off=pc-base
        r=m.reg_read
        if off==0x7d4c:state['scan']+=1
        if off==0x7cb2:
            for j,pin in enumerate(rows):
                a=(pin&~15)+16
                mask=1<<(pin&15)
                down=keys[state['scan']]==(j,r(UC_ARM_REG_R6))
                wr(a,(rd(a)&~mask) if down else (rd(a)|mask))
        if off==0xe376:
            assert r(UC_ARM_REG_R0)==400
            state['ms']+=4
        elif off==0xcf18:m.reg_write(UC_ARM_REG_R0,state['ms'])
        elif off==0x7f84:log.append('config')
        elif off==0x7e7a:m.reg_write(UC_ARM_REG_R0,0xfee5)
        elif off==0x7eca:
            assert r(UC_ARM_REG_R0)==0 and r(UC_ARM_REG_R1)==65535
            log.append('invalidate')
        elif off in (0x7c14,0xf8ec,0x7c0c):pass
        elif off==0xcfbe:
            assert rd(0x20006ffc)==0xdeadbeef and rd(0xe000ed0c)&4
            log.append('reset')
            m.emu_stop()
            return
        else:return
        m.reg_write(UC_ARM_REG_PC,r(UC_ARM_REG_LR))
    m.hook_add(UC_HOOK_CODE,hook)
    def execute(at,end):
        m.reg_write(UC_ARM_REG_SP,0x20003000)
        m.reg_write(UC_ARM_REG_LR,base+0x30001)
        m.emu_start(base+at+1,end,count=50000)
        return m.reg_read(UC_ARM_REG_PC)
    pc=execute(0xb834,base+0x30000)
    expected=keys==[(0,0),(0,0)]
    assert state['scan']==1 and log==(['config','invalidate','reset'] if expected else []),(pc,keys,log)
    if not expected:assert pc==base+0x30000
    wr(0x1fffe000,0x20001000)
    wr(0x1fffe004,0x1fffe101)
    dest=0x1fffe100 if expected else base+0x30000
    assert execute(0xd704,dest)==dest and rd(0x20006ffc)==0
    return log
for label,b in [('REV0009',stock),('A6',a6)]:
    for keys in [[None,None],[(0,1)]*2,[(0,0),None],[None,(0,0)],[(0,0)]*2]:
        print(label,keys,test(b,keys))
