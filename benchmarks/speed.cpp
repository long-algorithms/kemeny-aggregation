// Independent implementation of the procedure described on W. H. Press's
// 2012 page. No Numerical Recipes code. Strict ballots only.
#include "../src/kemeny.hpp"
#include <chrono>
#include <iostream>
using namespace kemeny;
using Clock = std::chrono::steady_clock;
Ranking invert(const Ranking &order) {
    Ranking r(order.size());
    for (int i = 0; i < int(r.size()); ++i)
        r[order[i]] = i;
    return r;
}
Ranking press_style(const Costs &c, const Ranking &initial) {
    std::mt19937 rng(420);
    Ranking best;
    I optimum = INF;
    for (int trial = 0; trial < 4; trial++) {
        Ranking p = initial, ids = initial;
        I value = score(c, invert(p));
        for (;;) {
            I old = value;
            std::shuffle(ids.begin(), ids.end(), rng);
            for (int i : ids) {
                p.erase(std::find(p.begin(), p.end(), i));
                I d = 0, low = 0;
                Ranking options{0};
                for (int j = 0; j < int(p.size()); ++j) {
                    d += c.before[p[j]][i] - c.before[i][p[j]];
                    if (d < low) {
                        low = d;
                        options.clear();
                    }
                    if (d == low)
                        options.push_back(j + 1);
                }
                int k = std::uniform_int_distribution<int>(0, int(options.size()) - 1)(rng);
                p.insert(p.begin() + options[k], i);
            }
            int width = std::min(c.n, 7);
            for (int i = 0; i + width <= c.n; i++) {
                Ranking q(p.begin() + i, p.begin() + i + width);
                std::sort(q.begin(), q.end());
                I low = INF;
                do {
                    I cost = 0;
                    for (int a = 0; a < width; a++)
                        for (int b = 0; b < a; b++)
                            cost += c.before[q[b]][q[a]];
                    if (cost < low) {
                        low = cost;
                        std::copy(q.begin(), q.end(), p.begin() + i);
                    }
                } while (std::next_permutation(q.begin(), q.end()));
            }
            value = score(c, invert(p));
            if (value >= old)
                break;
        }
        if (value < optimum) {
            optimum = value;
            best = invert(p);
        }
    }
    return best;
}
int main(int argc, char **) {
    bool strict = argc > 1;
    int n, m;
    if (!(std::cin >> n >> m) || n < 2 || m <= 0)
        return 1;
    Costs c(n);
    std::vector<double> sum(n), num(n);
    for (int k = 0; k < m; k++) {
        Ranking r(n);
        I w;
        if (!(std::cin >> w))
            return 1;
        for (int i = 0; i < n; i++) {
            if (!(std::cin >> r[i]))
                return 1;
            if (r[i] >= 0) {
                sum[i] += w * r[i];
                num[i] += w;
            }
        }
        c.ballot(r, w);
    }
    Ranking initial(n);
    std::iota(initial.begin(), initial.end(), 0);
    for (int i = 0; i < n; i++)
        sum[i] = num[i] ? sum[i] / num[i] : n;
    std::stable_sort(initial.begin(), initial.end(), [&](int i, int j) { return sum[i] < sum[j]; });
    auto measure = [&](const char *label, int reps, auto fn) {
        Ranking witness = fn();
        std::vector<double> times;
        for (int j = 0; j < reps; ++j) {
            auto t = Clock::now();
            auto r = fn();
            times.push_back(std::chrono::duration<double, std::micro>(Clock::now() - t).count());
            if (r != witness)
                throw std::logic_error("unexpected change");
        }
        std::sort(times.begin(), times.end());
        std::cout << label << "," << times[reps / 2] << "," << score(c, witness) << ",";
        for (int i = 0; i < n; i++)
            std::cout << (i ? " " : "") << witness[i];
        std::cout << "\n";
    };
    measure("fast", 101, [&]() { return fast(c, strict).rank; });
    measure("polish",11,[&](){return polish(c,strict).rank;});
    measure("relocate", 31, [&]() { return heuristic(c, strict); });
    if (strict)
        measure("press_style", 3, [&]() { return press_style(c, initial); });
}
