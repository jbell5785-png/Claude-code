CXX = $(shell command -v clang++ || echo g++)
# fp-contract=off and a fixed instruction set keep results identical across compilers and x86-64 machines
CXXFLAGS ?= -O3 -march=x86-64-v3 -ffp-contract=off -std=c++20 -Wall -Wextra -pthread
HDR = $(wildcard engine/*.hpp engine/*.inc)
# the sanitizer build uses g++ because clang's sanitizer library is often not installed
SANCXX ?= g++
all: build/carc build/carc2 build/test_rules
build/carc: engine/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $<
build/carc2: engine/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -DNPLAYERS=2 -o $@ $<
build/carc_san: engine/main.cpp $(HDR)
	mkdir -p build && $(SANCXX) -O1 -g -std=c++20 -pthread -fsanitize=address,undefined -fno-sanitize-recover=all -o $@ $<
build/test_rules: tests/test_rules.cpp engine/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $<
.PHONY: all
