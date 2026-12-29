#pragma once
#include <cmath>
#include <cstdint>
inline uint64_t splitmix(uint64_t& x) {
    uint64_t z = (x += 0x9e3779b97f4a7c15ull);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ull; z = (z ^ (z >> 27)) * 0x94d049bb133111ebull;
    return z ^ (z >> 31);
}
struct Rng {  // xoshiro256**
    uint64_t s[4];
    explicit Rng(uint64_t seed) { for (auto& v : s) v = splitmix(seed); }
    static uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
    uint64_t next() {
        uint64_t r = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
        s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
        return r;
    }
    uint32_t below(uint32_t n) {  // unbiased (Lemire)
        uint64_t m = uint64_t(uint32_t(next() >> 32)) * n; uint32_t l = uint32_t(m);
        if (l < n) { uint32_t t = -n % n; while (l < t) { m = uint64_t(uint32_t(next() >> 32)) * n; l = uint32_t(m); } }
        return uint32_t(m >> 32);
    }
    double uni() { return double(next() >> 11) * 0x1.0p-53; }
    double gauss() { double u = uni(), v = uni(); return std::sqrt(-2 * std::log(1 - u)) * std::cos(6.283185307179586 * v); }
};
