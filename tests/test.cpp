#include "../src/kemeny.hpp"
#include <cstdlib>
#include <iostream>
#include <random>
using namespace kemeny;
void check(bool b) {
    if (!b) {
        std::cerr << "check failed\n";
        std::exit(1);
    }
}
I brute(const Costs &c, bool strict) {
    Ranking r(c.n);
    I best = INF;
    // independent search over all n^n rank assignments, including holes
    std::function<void(int)> rec = [&](int i) {
        if (i == c.n) {
            I v = 0;
            for (int a = 0; a < c.n; ++a)
                for (int b = a + 1; b < c.n; ++b) {
                    v += r[a] == r[b] ? c.tie[a][b] : r[a] < r[b] ? c.before[a][b] : c.before[b][a];
                }
            best = std::min(best, v);
            return;
        }
        for (int x = 0; x < c.n; ++x) {
            if (strict && std::find(r.begin(), r.begin() + i, x) != r.begin() + i)
                continue;
            r[i] = x;
            rec(i + 1);
        }
    };
    rec(0);
    return best;
}
int main() {
    std::mt19937 g(20261223);
    int cases = 0;
    for (int type = 0; type < 3; ++type)
        for (int n = 0; n <= 6; ++n)
            for (int rep = 0; rep < (n == 6 ? 8 : 30); ++rep) {
                Costs c(n);
                if (type == 0)
                    for (int i = 0; i < n; ++i)
                        for (int j = i + 1; j < n; ++j) {
                            c.before[i][j] = g() % 8;
                            c.before[j][i] = g() % 8;
                            c.tie[i][j] = c.tie[j][i] = g() % 8;
                        }
                else if (type == 1) {
                    for (int k = 0; k < 7; ++k) {
                        Ranking r(n);
                        for (int &x : r)
                            x = int(g() % 5) - 1;
                        c.ballot(r, 1 + g() % 4);
                    }
                } else
                    for (int i = 0; i < n; ++i)
                        for (int j = i + 1; j < n; ++j) {
                            c.before[i][j] = g() % 3;
                            c.before[j][i] = 3 + g() % 3;
                            c.tie[i][j] = g() % 2 == 0 ? 0 : 5;
                            c.tie[j][i] = c.tie[i][j];
                        }
                c.validate();
                for (bool strict : {false, true}) {
                    I opt = brute(c, strict);
                    auto quick = fast(c, strict);
                    auto mid = polish(c, strict);
                    check(mid.upper >= opt && mid.upper <= quick.upper &&
                          score(c, mid.rank) == mid.upper);
                    check(quick.lower <= opt && opt <= quick.upper &&
                          score(c, quick.rank) == quick.upper);
                    auto dp = subset_dp(c, strict);
                    auto a = solve(c, strict);
                    auto bb = branch_bound(c, strict, 1000000);
                    auto bounded = solve(c, strict, 0, 2);
                    check(dp.upper == opt && score(c, dp.rank) == opt);
                    check(a.exact() && a.upper == opt && score(c, a.rank) == opt);
                    check(bb.exact() && bb.upper == opt && score(c, bb.rank) == opt);
                    check(bounded.lower <= opt && opt <= bounded.upper &&
                          score(c, bounded.rank) == bounded.upper);
                    if (strict) {
                        auto r = a.rank;
                        std::sort(r.begin(), r.end());
                        for (int i = 0; i < n; ++i)
                            check(r[i] == i);
                    }
                    ++cases;
                }
            }
    Costs separated(200);
    for (int i = 0; i < 200; ++i)
        for (int j = i + 1; j < 200; ++j) {
            separated.before[j][i] = 4;
            separated.tie[i][j] = separated.tie[j][i] = 2;
        }
    auto s = solve(separated);
    check(s.exact() && s.upper == 0 && components(separated, false).size() == 200);
    Costs missing(3);
    missing.ballot({0, -1, 0}, 3);
    check(missing.tie[0][2] == 0 && missing.before[0][2] == 3 && missing.before[0][1] == 0);
    std::cout
        << cases
        << " differential cases passed; 200-item decomposition and missing-data tests passed\n";
}
