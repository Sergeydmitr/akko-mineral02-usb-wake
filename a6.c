// Akko Mineral 02 REV0009 only. Caller has masked interrupts.
// State exists only across this invocation of the factory Stop procedure.
#include <stdint.h>
#define W(a) (*(volatile uint32_t *)(a))
#define B(a) (*(volatile uint8_t *)(a))
#define APB W(0x40010c48)
#define RST W(0x40010c90)
#define AHB W(0x40010c40)
#define PHY W(0x40010490)
#define DET W(0x40014c44)
#define STATUS W(0x40014c48)
#define IM W(0x40001800)
#define EM W(0x40001804)
#define RISE W(0x40001808)
#define FALL W(0x4000180c)
#define PR W(0x40001814)
#define IE W(0xe000e104)
#define IP W(0xe000e204)
#define L (1u<<18)
#define USB B(0x20004aec)
#define SYNC() __asm volatile("dsb sy\n isb sy":::"memory")
#define WAIT() __asm volatile("dsb sy\n wfi\n isb sy":::"memory")
static unsigned wired(void){
    return B(0x200014c6)==0 && B(0x20000c88)==1 && B(0x20001e78) &&
           USB==5 && W(0x20004af0)==0x080115a8;
}
static unsigned accessible(void){
    return !(RST&0x600) && (APB&0x600)==0x600 && (AHB&256);
}
// 10974 already opened the analog registers before this point.
// 40C4 resets both sensing bits on the OEM restoration path.
unsigned wait_usb(void){
    unsigned pm;
    __asm volatile("mrs %0,primask":"=r"(pm));
    if(!pm || !wired() || B(0x200014cc)!=2 || !(W(0xe000ed10)&4) ||
       (RST&0x600) || !(AHB&256) || ((IE|IP)&8))goto original;
    // The stock keyboard wake path normally enabled these at F92C.
    if((APB&0x600)!=0x600){APB|=0x600;SYNC();}
    if(!accessible() || ((IM|EM|RISE|FALL|PR)&L) || (DET&0xf0f) ||
       (PHY&24))goto original;
    PHY|=24;
    SYNC();
    if((PHY&24)!=24 || (STATUS&63)!=0x32){
        PHY&=~24u;
        goto original;
    }
    RISE|=L;
    FALL|=L;
    IM|=L;
    DET=0x500;
    SYNC();
    // The stock loop clearing pending requests is already behind us.
    if(!(RISE&FALL&IM&L) || (DET&0xf00)!=0x500){
        DET=0; IM&=~L; RISE&=~L; FALL&=~L; PHY&=~24u;
        SYNC();
        goto original;
    }
    IE=8;
    SYNC();
    if((IE&8) && wired() && (STATUS&63)==0x32 &&
       !(DET&5) && !(PR&0x7ffff) && !(IP&8) && !(W(0xe000e200)&(1u<<14)))
        WAIT();
    unsigned pending=IP&8;
    W(0xe000e184)=8;
    SYNC();
    return 1|pending;
original:
    WAIT();
    return 0;
}
// After factory clock and GPIO restoration, still under PRIMASK.
// Only bit 18 was acquired, with EMR/IMR/edges initially clear.
void release_usb(unsigned token){
    if(!accessible())return;
    unsigned event=(token&8)|(IP&8)|(PR&L)|(DET&5);
    DET=0;
    IM&=~L;
    RISE&=~L;
    FALL&=~L;
    SYNC();
    if(PR&L)PR=L;
    SYNC();
    if(IP&8)W(0xe000e284)=8;
    SYNC();
    // Let factory IRQ14 process the first frame only on USB activity.
    if(event && wired() && (AHB&2) && B(0x4001400b)==7)
        B(0x4001400b)=15;
}
