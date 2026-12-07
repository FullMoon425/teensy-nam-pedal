# make        펌웨어 빌드 (build/h723_bench.bin)
# make test   PC에서 정확성 검사
# 컴파일러와 CMSIS-DSP는 PlatformIO의 Teensy 패키지 것을 씀 (06과 같은 컴파일러로 비교)
PIO  ?= $(HOME)/.platformio/packages
X    := $(PIO)/toolchain-gccarmnoneeabi-teensy/bin/arm-none-eabi-
CORE := $(PIO)/framework-arduinoteensy/cores/teensy4
CPU  := -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard
FL   := $(CPU) -O2 -std=gnu++17 -Wall -ffunction-sections -fdata-sections -fno-exceptions -fno-rtti -fno-threadsafe-statics \
        -DARM_MATH_CM7 -D__FPU_PRESENT=1 -isystem $(CORE)
BLK  := 128 64 48 32
DEP  := $(wildcard src/*) ../06_nam_benchmark/src/bench_models.h Makefile h723.ld

build/h723_bench.bin: build/h723_bench.elf
	$(X)objcopy -O binary $< $@
	$(X)size -A $< | grep -E "boot|itcm|data|bss|axi"
build/h723_bench.elf: build/main.o $(BLK:%=build/a2_%.o)
	$(X)gcc $(CPU) -nostartfiles -T h723.ld -Wl,--no-warnings,--gc-sections,-Map=build/h723_bench.map --specs=nosys.specs $^ -larm_cortexM7lfsp_math -lm -o $@
build/main.o: $(DEP)
	@mkdir -p build
	$(X)g++ $(FL) -c src/main.cpp -o $@
build/a2_%.o: $(DEP)
	@mkdir -p build
	$(X)g++ $(FL) -DBENCH_MAX_FRAMES=$* -Dbench=bench$* -c src/a2.cpp -o $@
test: $(DEP)
	@mkdir -p build
	for b in $(BLK); do g++ -O2 -std=gnu++17 -DBENCH_MAX_FRAMES=$$b -Dbench=bench$$b -c src/a2.cpp -o build/pc_$$b.o || exit 1; done
	g++ -O2 -std=gnu++17 src/test_pc.cpp $(BLK:%=build/pc_%.o) -o build/test_pc
	./build/test_pc
clean:
	rm -rf build
.PHONY: test clean
