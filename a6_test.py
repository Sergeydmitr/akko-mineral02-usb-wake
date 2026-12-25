from pathlib import Path
from hashlib import sha256
from struct import pack,unpack_from
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_MCLASS,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
import sys
if not __debug__: raise RuntimeError('Assertions required')
orig=Path(sys.argv[1]).read_bytes()
assert sha256(orig).hexdigest()=='16af4ed9986adb00383764feffc9811d402231def8a475699d4268f3f383e0b7'
B=0x08000000
code=Path('a6.raw').read_bytes()
assert 80<len(code)<=0x800 and not any(orig[0x12400:0x12400+len(code)])
im=bytearray(orig)
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
assert orig[0x35f0:0x35fc].hex()=='00f010fe00f066fd04f01efb'
for pos,dest,old,kind in [(0x35f0,0x12400,'00f010fe','b.w'),(0x41da,0x12440,'236130bf','bl')]:
    assert orig[pos:pos+4]==bytes.fromhex(old)
    delta=dest-pos-4
    branch=pack('<HH',0xf000|(delta>>12),(0xb800 if kind=='b.w' else 0xf800)|((delta>>1)&2047))
    op,=md.disasm(branch,B+pos)
    assert op.mnemonic==kind and int(op.op_str[1:],0)==B+dest
    im[pos:pos+4]=branch
im[0x12400:0x12400+len(code)]=code
image=bytes(im)
changed=[i for i in range(len(orig)) if orig[i]!=image[i]]
assert len(image)==262144 and all(0x35f0<=i<0x35f4 or 0x41da<=i<0x41de or 0x12400<=i<0x12400+len(code) for i in changed)
assert image[:0x35f0]==orig[:0x35f0] and image[0x41de:0x12400]==orig[0x41de:0x12400]
usb=0x20004aec
enable=0x4001400b
phase=0x200014cc
req=0x200014d5
end=B+0x30000
log=[]
class Bench:
    def __init__(self,b=image):
        m=self.m=Uc(UC_ARCH_ARM,UC_MODE_MCLASS|UC_MODE_THUMB)
        for a,n in [(B,len(b)),(0x20000000,0x9000),(0x40000000,0x20000),(0xe000e000,0x2000)]:
            m.mem_map(a,n)
        m.mem_write(B,b)
        self.now=100

        def hook(c,pc,size,_):
            if pc==B+0xcf18:
                c.reg_write(UC_ARM_REG_R0,self.now & 0xffffffff)
                c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
            # Board threads and RTOS queues aren't instantiated on this bench.
            if pc in (B+0xe3f6,B+0xe800,B+0xe6ac):
                c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

        m.hook_add(UC_HOOK_CODE,hook)
        self.put(usb+4,B+0x115a8,4)
        for addr,v in [(usb,4),(enable,7),(0x20001e78,1),(0x20000c88,1)]:self.put(addr,v)
    def put(self,a,x,n=1):self.m.mem_write(a,x.to_bytes(n,'little'))
    def get(self,a):return self.m.mem_read(a,1)[0]
    def call(self,off,stop=end):
        m=self.m
        m.reg_write(UC_ARM_REG_LR,end|1)
        m.reg_write(UC_ARM_REG_SP,0x20003000)
        mask=m.reg_read(UC_ARM_REG_PRIMASK)
        regs=[UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11]
        for j,r in enumerate(regs):m.reg_write(r,0xabcd0000+j)
        m.emu_start((B+off)|1,stop,count=10000)
        assert m.reg_read(UC_ARM_REG_PC)==stop and m.reg_read(UC_ARM_REG_SP)==0x20003000,hex(m.reg_read(UC_ARM_REG_PC))
        assert m.reg_read(UC_ARM_REG_PRIMASK)==mask
        assert all(m.reg_read(r)==0xabcd0000+j for j,r in enumerate(regs))
    def irq(self,flags):
        self.put(0x40014006,flags)
        self.call(0x10098,B+0xe5bc)
        self.put(0x40014006,0)
    def suspend(self):
        self.irq(1)
        assert self.get(usb)==5 and self.get(usb+0x50)==4
        self.call(0x320e)
        self.now+=9999
        self.call(0x320e)
        assert self.get(req)==0
        self.now+=1
        self.call(0x320e)
        assert self.get(req)==1
        self.call(0x3794)
        assert self.get(req)==0


def rd(b,a):return int.from_bytes(b.m.mem_read(a,4),'little')
for drv in (1,2):
 for mode in (0,1,6):
  for cable in (0,1):
   for state in range(6):
    for request in (0,1):
     results=[]
     for rom in (orig,image):
        b=Bench(rom)
        for addr,v in [(0x20000c88,drv),(0x200014c6,mode),(0x20001e78,cable),(usb,state),(req,request)]:b.put(addr,v)
        b.call(0x3794)
        results.append((b.get(phase),b.get(req),b.get(enable),b.get(usb)))
     assert results[0]==results[1]
     log.append(f'factory gate {drv} {mode} {cable} {state} {request}')
for rom in (orig,image):
    b=Bench(rom);b.suspend()
    assert b.get(phase)==1 and b.get(enable)==7
    log.append('stock 10s timer')
def query(b,idx):
    a=0x200038f0
    b.m.reg_write(UC_ARM_REG_R0,usb)
    b.put(usb+0x46,idx);b.put(usb+0x47,3);b.put(usb+0x48,9);b.put(usb+0x49,4)
    b.call(0xd358)
    return bytes(b.m.mem_read(rd(b,a+4),rd(b,a))) if rd(b,a) else b''

s=Bench(orig);b=Bench()
for i in range(256):
    assert query(s,i)==query(b,i)
    log.append(f'string {i}')
clk,phy,det,stat,ext=0x40010c40,0x40010490,0x40014c44,0x40014c48,0x40001800
ie,ip,apb=0xe000e104,0xe000e204,0x40010c48
L=1<<18
def board(rom=image):
    b=Bench(rom);b.put(clk,0x102,4);b.put(phy,3,4);b.put(stat,0x32)
    b.put(usb,5);b.put(usb+0x50,4);b.put(phase,2)
    b.m.mem_map(0x1fffe000,0x2000)
    from unicorn import UC_HOOK_MEM_WRITE,UC_HOOK_MEM_INVALID
    b.clear=0
    def posted(cpu,t,a,n,v,_):
        if a==ext+20:b.clear=v
    b.m.hook_add(UC_HOOK_MEM_WRITE,posted,begin=ext+20,end=ext+23)
    b.m.hook_add(UC_HOOK_MEM_INVALID,lambda c,t,a,n,v,_:print(hex(a),hex(c.reg_read(UC_ARM_REG_PC))))
    b.events=[];b.sign=0;b.race=False;b.restore=False;b.wfi=[]
    def hw(cpu,pc,size,_):
        off=pc-B
        if off in (0x4214,0x40c4,0x7c38,0x10974,0x10940):
            b.events.append(off)
            if off==0x7c38 and b.restore:
                for a in (ext,ext+8,ext+12):b.put(a,rd(b,a)|L,4)
        if off in (0x3f9c,0xd70c,0x2e90,0x2ee0,0x3724,0x3774):
            cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
        if off==0xd5fc:raise AssertionError('unexpected USB restart')
        if b.clear:b.put(ext+20,0,4);b.clear=0
        if rd(b,ie+128)&8:b.put(ie,rd(b,ie)&~8,4);b.put(ie+128,0,4)
        if rd(b,ip+128)&8:b.put(ip,rd(b,ip)&~8,4);b.put(ip+128,0,4)
        if b.race and rd(b,ie)&8:b.put(ip,8,4)
        if bytes(cpu.mem_read(pc,2))==bytes.fromhex('30bf'):
            assert cpu.reg_read(UC_ARM_REG_PRIMASK)==1 and rd(b,0xe000ed10)&4
            armed=bool(rd(b,ie)&8 and rd(b,det)==0x500)
            b.wfi.append(armed)
            if armed:
                assert rd(b,ext)&rd(b,ext+8)&rd(b,ext+12)&L and rd(b,phy)==27
                b.put(ip,8 if b.sign&8 else 0,4)
                b.put(ext+20,L if b.sign&2 else 0,4)
                b.put(det,0x500|(b.sign&5),4)
                b.put(clk,0,4);b.put(apb,0,4)
            cpu.reg_write(UC_ARM_REG_PC,pc+3)
    b.m.hook_add(UC_HOOK_CODE,hw)
    return b
for sign in range(16):
 for restore in (False,True):
    b=board();b.sign=sign;b.restore=restore
    for a in (ext,ext+8,ext+12):b.put(a,0x81,4)
    b.call(0x35dc)
    assert b.events==[0x4214,0x10974,0x10940,0x40c4,0x7c38],b.events
    assert b.wfi==[True] and rd(b,phy)==3 and rd(b,det)==0
    assert all(rd(b,a)==0x81 for a in (ext,ext+8,ext+12))
    assert not rd(b,ie)&8 and not rd(b,ip)&8
    assert b.get(enable)==(15 if sign else 7)
    if sign:
        b.irq(8)
        assert b.get(usb)==4 and b.get(enable)==7
    log.append(f'USB source {sign} restore {restore}')
for a,v in [(0x200014c6,1),(0x200014c6,6),(usb,1),(usb,4),(0x20000c88,2),(0x20001e78,0),(clk,2),(0x40010c90,512),(ext,L),(ext+4,L),(ext+8,L),(ext+12,L),(ie,8),(det,256),(stat,8),(phy,27),(phase,1),(usb+4,0)]:
    results=[]
    for rom in (orig,image):
        b=board(rom);b.put(a,v,1 if a in (usb,phase,0x200014c6,0x20000c88,0x20001e78) else 4)
        b.call(0x35dc)
        assert b.wfi==[False]
        results.append((b.events,*(rd(b,k) for k in (ext,ext+4,ext+8,ext+12,ie,ip,phy,det,apb,clk)),b.get(enable)))
    assert results[0]==results[1],(a,results)
    log.append(f'factory fallback {a:x} {v}')
b=board();b.race=True;b.call(0x35dc)
assert not b.wfi and b.get(enable)==15 and not rd(b,ie)&8
log.append('pending before WFI')
for rom in (orig,image):
    b=board(rom);b.put(phase,0);b.put(usb,4)
    for cycle in range(6):
        if not cycle:b.suspend()
        else:
            b.call(0x320e);b.now+=10000;b.call(0x320e);b.call(0x3794)
        for expected in (2,3,0):
            b.now+=210;b.call(0x3794)
            assert b.get(phase)==expected,(cycle,b.get(phase),expected)
        assert b.get(usb)==5 and b.get(enable)==7
    assert b.wfi==[rom==image]*6
    log.append('six sleep cycles without host')
b=board();b.put(phase,0);b.put(usb,4);b.restore=True
for cycle in range(4):
    b.suspend()
    for sign in (0,8):
        b.sign=sign
        for expected in (2,3,0):
            b.now+=210;b.call(0x3794)
            assert b.get(phase)==expected
        assert b.wfi[-1] and not ((rd(b,ext)|rd(b,ext+8)|rd(b,ext+12)|rd(b,ext+20))&L)
        if sign:
            assert b.get(enable)==15
            b.irq(8)
            assert b.get(usb)==4 and b.get(enable)==7
        else:
            assert b.get(enable)==7 and b.get(usb)==5
            b.call(0x320e);b.now+=9999;b.call(0x320e)
            assert b.get(req)==0
            b.now+=1;b.call(0x320e);b.call(0x3794)
            assert b.get(phase)==1
    log.append(f'non-USB wake, resleep, USB wake and SOF {cycle}')
Path('A6-tests.txt').write_text(''.join('PASS '+x+'\n' for x in log))
Path('Akko-REV0009-A6-Stock-USB.bin').write_bytes(image)
print('PASS',len(log),'payload',len(code),'diff',len(changed),sha256(image).hexdigest())
