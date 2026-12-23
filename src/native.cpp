#include "kemeny.hpp"
// Optional C ABI for repeated calls from python/native.py. Caller owns
// m*n ranks, m weights, n output ranks, and two bounds.
extern "C" int kemeny_profile(int n, int m, const int *ranks, const kemeny::I *weights, int strict,
                              int limit, std::uint64_t budget, int *output,
                              kemeny::I *bounds) noexcept {
    if (n < 0 || n > 2000 || m < 0 || !ranks || !weights || !output || !bounds)
        return 1;
    try {
        kemeny::Costs c(n);
        for (int i = 0; i < m; ++i) {
            auto begin = ranks + std::size_t(i) * n;
            kemeny::Ranking r(begin, begin + n);
            if (std::any_of(r.begin(), r.end(), [](int x) { return x < -1; }))
                return 1;
            c.ballot(r, weights[i]);
        }
        auto x = kemeny::solve(c, strict != 0, limit, budget);
        std::copy(x.rank.begin(), x.rank.end(), output);
        bounds[0] = x.lower;
        bounds[1] = x.upper;
        return 0;
    } catch (...) {
        return 1;
    }
}
