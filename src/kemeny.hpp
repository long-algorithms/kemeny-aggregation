#pragma once
#include <algorithm>
#include <bit>
#include <cstdint>
#include <functional>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace kemeny {
using I = std::int64_t;
using M = std::uint64_t;
using Ranking = std::vector<int>; // smaller means earlier; equal means tied
constexpr I INF = std::numeric_limits<I>::max() / 8;
struct Costs {
    int n;
    std::vector<std::vector<I>> before, tie;
    explicit Costs(int size) : n(size), before(size, std::vector<I>(size)), tie(before) {}
    I pair(int i, int j, int ri, int rj) const {
        return ri < rj ? before[i][j] : ri > rj ? before[j][i] : tie[i][j];
    }
    void validate() const {
        I sum = 0;
        for (int i = 0; i < n; ++i)
            for (int j = i + 1; j < n; ++j) {
                I a = before[i][j], b = before[j][i], t = tie[i][j];
                if (a < 0 || b < 0 || t < 0 || t != tie[j][i])
                    throw std::invalid_argument("invalid costs");
                I m = std::max({a, b, t});
                if (m > INF - sum)
                    throw std::overflow_error("cost range");
                sum += m;
            }
    }
    void ballot(const Ranking &r, I w = 1) {
        if (int(r.size()) != n || w < 0 || w > INF / 2)
            throw std::invalid_argument("invalid ballot");
        for (int i = 0; i < n; ++i)
            for (int j = i + 1; j < n; ++j) {
                if (r[i] < 0 || r[j] < 0)
                    continue;
                I a = r[i] < r[j] ? 0 : r[i] > r[j] ? 2 * w : w;
                I b = r[i] > r[j] ? 0 : r[i] < r[j] ? 2 * w : w;
                I t = r[i] == r[j] ? 0 : w;
                if (before[i][j] > INF - a || before[j][i] > INF - b || tie[i][j] > INF - t)
                    throw std::overflow_error("ballot costs");
                before[i][j] += a;
                before[j][i] += b;
                tie[i][j] += t;
                tie[j][i] += t;
            }
    }
};
inline I score(const Costs &c, const Ranking &r) {
    I s = 0;
    for (int i = 0; i < c.n; ++i)
        for (int j = i + 1; j < c.n; ++j)
            s += c.pair(i, j, r[i], r[j]);
    return s;
}
inline I minimum(const Costs &c, int i, int j, bool strict) {
    return strict ? std::min(c.before[i][j], c.before[j][i])
                  : std::min({c.before[i][j], c.before[j][i], c.tie[i][j]});
}
inline I pair_bound(const Costs &c, bool strict) {
    I s = 0;
    for (int i = 0; i < c.n; ++i)
        for (int j = i + 1; j < c.n; ++j)
            s += minimum(c, i, j, strict);
    return s;
}
inline I triple_bound(const Costs &c, bool strict) {
    // Edge-disjoint triples: every pair penalty is charged at most once.
    I bound = pair_bound(c, strict);
    if (c.n > 128)
        return bound;
    std::vector<std::vector<bool>> used(c.n, std::vector<bool>(c.n));
    for (int i = 0; i < c.n; ++i)
        for (int j = i + 1; j < c.n; ++j)
            if (!used[i][j])
                for (int k = j + 1; k < c.n; ++k)
                    if (!used[i][k] && !used[j][k]) {
                        I best = INF;
                        for (int a = 0; a < 3; ++a)
                            for (int b = 0; b < 3; ++b)
                                for (int d = 0; d < 3; ++d) {
                                    if (strict && (a == b || b == d || a == d))
                                        continue;
                                    best = std::min(best, c.pair(i, j, a, b) + c.pair(i, k, a, d) +
                                                              c.pair(j, k, b, d));
                                }
                        I gain = best - minimum(c, i, j, strict) - minimum(c, i, k, strict) -
                                 minimum(c, j, k, strict);
                        if (gain > 0) {
                            bound += gain;
                            used[i][j] = used[i][k] = used[j][k] = true;
                            break;
                        }
                    }
    return bound;
}
// Arc i->j means putting j strictly ahead of i fails to achieve the pair minimum.
// Every cross-SCC pair attains its minimum when SCCs are topologically concatenated.
inline std::vector<std::vector<int>> components(const Costs &c, bool strict) {
    std::vector<std::vector<int>> g(c.n), rg(c.n);
    for (int i = 0; i < c.n; ++i)
        for (int j = 0; j < c.n; ++j)
            if (i != j && c.before[j][i] > minimum(c, i, j, strict)) {
                g[i].push_back(j);
                rg[j].push_back(i);
            }
    std::vector<bool> seen(c.n);
    std::vector<int> order;
    std::function<void(int)> visit = [&](int i) {
        seen[i] = true;
        for (int j : g[i])
            if (!seen[j])
                visit(j);
        order.push_back(i);
    };
    for (int i = 0; i < c.n; ++i)
        if (!seen[i])
            visit(i);
    std::fill(seen.begin(), seen.end(), false);
    std::vector<std::vector<int>> out;
    std::function<void(int)> collect = [&](int i) {
        seen[i] = true;
        out.back().push_back(i);
        for (int j : rg[i])
            if (!seen[j])
                collect(j);
    };
    for (auto it = order.rbegin(); it != order.rend(); ++it)
        if (!seen[*it]) {
            out.emplace_back();
            collect(*it);
        }
    return out;
}
inline Costs restrict_to(const Costs &c, const std::vector<int> &v) {
    Costs d(int(v.size()));
    for (int i = 0; i < d.n; ++i)
        for (int j = 0; j < d.n; ++j) {
            d.before[i][j] = c.before[v[i]][v[j]];
            d.tie[i][j] = c.tie[v[i]][v[j]];
        }
    return d;
}
inline Ranking normalize(Ranking r) {
    auto p = r;
    std::sort(p.begin(), p.end());
    p.erase(std::unique(p.begin(), p.end()), p.end());
    for (int &x : r)
        x = int(std::lower_bound(p.begin(), p.end(), x) - p.begin());
    return r;
}
inline Ranking heuristic(const Costs &c, bool strict, int sweeps = 8, Ranking initial = {}) {
    Ranking r(c.n), idx(c.n);
    std::iota(idx.begin(), idx.end(), 0);
    std::vector<I> net(c.n);
    for (int i = 0; i < c.n; ++i)
        for (int j = 0; j < c.n; ++j)
            if (i != j)
                net[i] += c.before[i][j] - c.before[j][i];
    std::stable_sort(idx.begin(), idx.end(), [&](int i, int j) { return net[i] < net[j]; });
    for (int i = 0; i < c.n; ++i)
        r[idx[i]] = i;
    if (!initial.empty())
        r = std::move(initial);
    for (int s = 0; s < sweeps; ++s) {
        bool changed = false;
        for (int i = 0; i < c.n; ++i) {
            // Remove i, compress other ranks, and consider every insertion gap or tie.
            Ranking other;
            for (int j = 0; j < c.n; ++j)
                if (j != i)
                    other.push_back(r[j]);
            other = normalize(other);
            int k = other.empty() ? 0 : 1 + *std::max_element(other.begin(), other.end());
            Ranking base(c.n);
            int p = 0;
            for (int j = 0; j < c.n; ++j)
                if (j != i)
                    base[j] = 2 * other[p++] + 1;
            std::vector<I> left(k), right(k), tied(k);
            I running = 0, old = 0;
            for (int j = 0; j < c.n; ++j)
                if (j != i) {
                    int b = base[j] / 2;
                    left[b] += c.before[i][j];
                    right[b] += c.before[j][i];
                    tied[b] += c.tie[i][j];
                    running += c.before[i][j];
                    old += c.pair(i, j, r[i], r[j]);
                }
            I best = old;
            int pos = -1;
            for (int b = 0; b <= k; ++b) {
                if (running < best) {
                    best = running;
                    pos = 2 * b;
                }
                if (b < k) {
                    I val = running - left[b] + tied[b];
                    if (!strict && val < best) {
                        best = val;
                        pos = 2 * b + 1;
                    }
                    running += right[b] - left[b];
                }
            }
            if (pos >= 0) {
                base[i] = pos;
                r = normalize(base);
                changed = true;
            }
        }
        if (!changed)
            break;
    }
    return r;
}
struct Result {
    I lower = 0, upper = 0;
    Ranking rank;
    bool exact() const { return lower == upper; }
};
inline Result subset_dp(const Costs &c, bool strict) {
    const int n = c.n;
    if (n > 24)
        throw std::invalid_argument("subset DP size exceeds 24");
    M lim = M(1) << n;
    std::vector<M> neighbors(n);
    if (!strict)
        for (int i = 0; i < n; ++i)
            for (int j = i + 1; j < n; ++j)
                if (2 * c.tie[i][j] < c.before[i][j] + c.before[j][i]) {
                    neighbors[i] |= M(1) << j;
                    neighbors[j] |= M(1) << i;
                }
    // With no tie-benefit edges, a permutation attains the weak optimum.
    // Specialized singleton recurrence needs only one byte per backpointer.
    if (std::all_of(neighbors.begin(), neighbors.end(), [](M x) { return !x; })) {
        std::vector<I> dp(lim, INF), q(n);
        std::vector<std::uint8_t> first(lim);
        dp[0] = 0;
        for (M s = 1; s < lim; ++s) {
            for (M d = (s - 1) ^ s; d; d &= d - 1) {
                int j = std::countr_zero(d);
                for (int i = 0; i < n; ++i)
                    if (i != j)
                        q[i] += (s & (M(1) << j)) ? c.before[i][j] : -c.before[i][j];
            }
            for (M t = s; t; t &= t - 1) {
                int i = std::countr_zero(t);
                I v = dp[s ^ (M(1) << i)] + q[i];
                if (v < dp[s] || dp[s] == INF) {
                    dp[s] = v;
                    first[s] = std::uint8_t(i);
                }
            }
        }
        Ranking r(n);
        int rank = 0;
        for (M s = lim - 1; s;) {
            int i = first[s];
            r[i] = rank++;
            s ^= M(1) << i;
        }
        return {dp.back(), dp.back(), r};
    }
    // Each block can be assumed connected in the strict tie-benefit graph.
    std::vector<M> eligible;
    std::vector<I> internal(lim); // tie minus both-direction costs
    std::vector<bool> ok(lim);
    int max_block = 1;
    std::vector<I> front_delta(n), back_delta(n);
    for (M s = 1; s < lim; ++s) {
        for (M d = (s - 1) ^ s; d; d &= d - 1) {
            int j = std::countr_zero(d);
            I sign = (s & (M(1) << j)) ? 1 : -1;
            for (int i = 0; i < n; ++i)
                if (i != j) {
                    front_delta[i] += sign * (c.before[i][j] - c.tie[i][j]);
                    back_delta[i] += sign * (c.before[j][i] - c.tie[i][j]);
                }
        }
        int i = std::countr_zero(s);
        M rest = s & (s - 1);
        I z = internal[rest];
        for (M t = rest; t; t &= t - 1) {
            int j = std::countr_zero(t);
            z += c.tie[i][j] - c.before[i][j] - c.before[j][i];
        }
        internal[s] = z;
        M reached = s ^ rest, front = reached;
        while (front) {
            int j = std::countr_zero(front);
            front &= front - 1;
            M add = neighbors[j] & s & ~reached;
            front |= add;
            reached |= add;
        }
        bool stable = true;
        for (M t = s; t; t &= t - 1) {
            int j = std::countr_zero(t);
            if (rest && (front_delta[j] <= 0 || back_delta[j] <= 0)) {
                stable = false;
                break;
            }
        }
        if (reached == s && stable) {
            ok[s] = true;
            eligible.push_back(s);
            max_block = std::max(max_block, std::popcount(s));
        }
    }
    std::vector<I> dp(lim, INF), q(n);
    std::vector<M> choice(lim);
    dp[0] = 0;
    for (M s = 1; s < lim; ++s) {
        // Incrementally maintain q_i(S)=sum_{j in S} before[i][j].
        M prev = s - 1;
        for (M d = prev ^ s; d; d &= d - 1) {
            int j = std::countr_zero(d);
            for (int i = 0; i < n; ++i)
                if (i != j)
                    q[i] += (s & (M(1) << j)) ? c.before[i][j] : -c.before[i][j];
        }
        auto update = [&](M b, I sum) {
            I val = dp[s ^ b] + sum + internal[b];
            if (val < dp[s] || !choice[s]) {
                dp[s] = val;
                choice[s] = b;
            }
        };
        M count = M(1) << std::popcount(s);
        if (eligible.size() * std::size_t(max_block) < count) {
            for (M b : eligible)
                if ((b & s) == b) {
                    I sum = 0;
                    for (M t = b; t; t &= t - 1)
                        sum += q[std::countr_zero(t)];
                    update(b, sum);
                }
        } else {
            // Ascending submask enumeration changes <2 bits per transition on average.
            M b = 0;
            I sum = 0;
            do {
                M next = (b - s) & s;
                for (M d = b ^ next; d; d &= d - 1) {
                    int j = std::countr_zero(d);
                    sum += (next & (M(1) << j)) ? q[j] : -q[j];
                }
                b = next;
                if (b && ok[b])
                    update(b, sum);
            } while (b);
        }
    }
    Ranking r(n);
    int rank = 0;
    for (M s = lim - 1; s;) {
        M b = choice[s];
        if (!b)
            throw std::logic_error("no DP choice");
        for (M t = b; t; t &= t - 1)
            r[std::countr_zero(t)] = rank;
        s ^= b;
        ++rank;
    }
    return {dp.back(), dp.back(), r};
}
} // namespace kemeny
#include "fast.hpp"
#include "search.hpp"
namespace kemeny {
inline Result initial_result(const Costs &c, bool strict, const Controls &ctl) {
    auto r = improve(c, strict, ctl);
    return {triple_bound(c, strict), score(c, r), r};
}
inline Result branch_bound(const Costs &c, bool strict, std::uint64_t budget,
                           const Controls &ctl = {}) {
    auto x = initial_result(c, strict, ctl);
    if (c.n > 63 || x.exact())
        return x;
    auto p = pack(c, strict);
    x.lower = std::max(x.lower, p.lower);
    if (x.exact() || !budget)
        return x;
    return Search(c, strict, budget, ctl, p, x).run();
}

// Every strict improvement must tie these pairs. Take their transitive
// closure and optimize the restricted instance, retaining the incumbent.
inline Ranking forced_groups(const Packing &p, I upper) {
    int n = p.slack.n;
    Ranking id(n);
    std::iota(id.begin(), id.end(), 0);
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            if (id[i] != id[j] &&
                std::min(p.slack.before[i][j], p.slack.before[j][i]) >= upper - p.lower) {
                int from = id[j], to = id[i];
                std::replace(id.begin(), id.end(), from, to);
            }
    return normalize(id);
}
inline Result component_solve(const Costs &c, bool strict, int limit, std::uint64_t budget,
                              const Controls &ctl, bool contract = true) {
    Result x = initial_result(c, strict, ctl);
    if (x.exact() || c.n > 128 || ctl.stop.stop_requested())
        return x;
    auto p = pack(c, strict);
    x.lower = std::max(x.lower, p.lower);
    if (x.exact())
        return x;
    if (contract && !strict) {
        auto id = forced_groups(p, x.upper);
        int m = id.empty() ? 0 : 1 + *std::max_element(id.begin(), id.end());
        if (m < c.n) {
            Costs d(m);
            I fixed = 0;
            for (int i = 0; i < c.n; i++)
                for (int j = i + 1; j < c.n; j++) {
                    int a = id[i], b = id[j];
                    if (a == b) {
                        fixed += c.tie[i][j];
                        continue;
                    }
                    d.before[a][b] += c.before[i][j];
                    d.before[b][a] += c.before[j][i];
                    d.tie[a][b] += c.tie[i][j];
                    d.tie[b][a] += c.tie[i][j];
                }
            auto y = component_solve(d, false, limit, budget, ctl, false);
            x.lower = std::max(x.lower, std::min(x.upper, fixed + y.lower));
            if (fixed + y.upper < x.upper) {
                x.upper = fixed + y.upper;
                for (int i = 0; i < c.n; i++)
                    x.rank[i] = y.rank[id[i]];
            }
            return x;
        }
    }
    bool dense = c.n <= limit;
    if (dense && ctl.probe && c.n >= 9)
        budget = std::min<M>(250000, bit(c.n - 2));
    if (budget && c.n <= 63 && (!dense || (ctl.probe && c.n >= 9)))
        x = Search(c, strict, budget, ctl, p, x).run();
    if (!x.exact() && dense && !ctl.stop.stop_requested())
        return subset_dp(c, strict);
    return x;
}
inline Result solve(const Costs &c, bool strict = false, int limit = 16, std::uint64_t budget = 0,
                    const Controls &ctl = {}) {
    c.validate();
    if (limit < 0 || limit > 24 || ctl.window < 0 || ctl.window > 12 || ctl.restarts < 0 ||
        ctl.restarts > 10000)
        throw std::invalid_argument("invalid search controls");
    Result out;
    out.rank.resize(c.n);
    int offset = 0;
    for (const auto &ids : components(c, strict)) {
        Costs d = restrict_to(c, ids);
        auto x = component_solve(d, strict, limit, budget, ctl);
        for (int i = 0; i < d.n; i++)
            out.rank[ids[i]] = offset + x.rank[i];
        offset += 1 + *std::max_element(x.rank.begin(), x.rank.end());
        out.lower += x.lower;
        out.upper += x.upper;
    }
    I actual = score(c, out.rank);
    out.lower += actual - out.upper;
    out.upper = actual;
    return out;
}
} // namespace kemeny
