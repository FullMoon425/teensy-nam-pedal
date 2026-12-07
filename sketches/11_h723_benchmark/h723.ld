/* STM32H723ZG: 코드는 ITCM에서 실행, A2-Lite 상태는 DTCM 또는 AXI */
ENTRY(Reset_Handler)
MEMORY {
  FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 128K
  ITCM  (rwx) : ORIGIN = 0x00000020, LENGTH = 64K - 0x20
  DTCM  (rw)  : ORIGIN = 0x20000000, LENGTH = 128K
  AXI   (rw)  : ORIGIN = 0x24000000, LENGTH = 320K
}
_estack = 0x20020000;
SECTIONS {
  .boot : { KEEP(*(.vectors)) *(.boot*) . = ALIGN(8); } > FLASH
  .itcm : { . = ALIGN(8); _sitcm = .; *(.text*) *(.glue*) . = ALIGN(8); _eitcm = .; } > ITCM AT > FLASH
  _siitcm = LOADADDR(.itcm);
  .init_array : { __init_array_start = .; KEEP(*(SORT(.init_array.*) .init_array)) __init_array_end = .; } > FLASH
  .ARM.exidx : { *(.ARM.exidx* .ARM.extab*) } > FLASH
  .data : { . = ALIGN(8); _sdata = .; *(.rodata*) *(.data*) . = ALIGN(8); _edata = .; } > DTCM AT > FLASH
  _sidata = LOADADDR(.data);
  .bss (NOLOAD) : { *(.bss*) *(COMMON) . = ALIGN(8); *(.dtcm_pool) . = ALIGN(8); _ebss = .; } > DTCM
  .axi (NOLOAD) : { *(.axi*) } > AXI
  ASSERT(_estack - _ebss >= 5K, "스택이 5KB보다 작음")
}
