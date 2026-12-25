ENTRY(wrap)
SECTIONS {
 . = 0x08012400;
 .text : {
 KEEP(*(.text.wrap))
 . = 0x08012440;
 KEEP(*(.text.deep))
 *(.text*)
 *(.rodata*)
 }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) }
}
