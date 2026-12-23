#pragma once
#include <array>
// Included by kemeny.hpp after the dense DP implementation.
#include <random>
#include <stop_token>
#include <unordered_map>
namespace kemeny {
struct Triangle {
    int i, j, k;
    I gain;
};
struct Packing {
    I lower = 0;
    Costs slack;
    std::vector<Triangle> charges;
    explicit Packing(int n) : slack(n) {}
};

// Subtract pair minima, then spend only the part of each state penalty
// needed to certify this triple. Later triangles can reuse the balance.
inline Packing pack(const Costs &c, bool strict) {
    Packing p(c.n);
    Costs &z = p.slack;
    for (int i = 0; i < c.n; i++)
        for (int j = i + 1; j < c.n; j++) {
            I m = minimum(c, i, j, strict);
            p.lower += m;
            z.before[i][j] = c.before[i][j] - m;
            z.before[j][i] = c.before[j][i] - m;
            z.tie[i][j] = z.tie[j][i] = strict ? 0 : c.tie[i][j] - m;
        }
    if (c.n > 128)
        return p;
    for (int i = 0; i < c.n; i++)
        for (int j = i + 1; j < c.n; j++)
            for (int k = j + 1; k < c.n; k++) {
                I gain = INF;
                // Choose a first singleton or a first tied pair, or tie all three.
                for (auto [a, b, d] :
                     {std::array{i, j, k}, std::array{j, k, i}, std::array{k, i, j}}) {
                    gain =
                        std::min(gain, z.before[a][b] + z.before[a][d] + minimum(z, b, d, strict));
                    if (!strict)
                        gain = std::min(gain, z.tie[a][b] + z.before[a][d] + z.before[b][d]);
                }
                if (!strict)
                    gain = std::min(gain, z.tie[i][j] + z.tie[i][k] + z.tie[j][k]);
                if (!gain)
                    continue;
                p.lower += gain;
                p.charges.push_back({i, j, k, gain});
                for (auto [a, b] : {std::pair{i, j}, std::pair{i, k}, std::pair{j, k}}) {
                    auto spend = [&](I &v) { v -= std::min(v, gain); };
                    spend(z.before[a][b]);
                    spend(z.before[b][a]);
                    spend(z.tie[a][b]);
                    z.tie[b][a] = z.tie[a][b];
                }
            }
    return p;
}

inline M bit(int i) { return M(1) << i; }
inline int low(M s) { return std::countr_zero(s); }
struct Controls {
    std::size_t cache_entries = 65536;
    int window = 0, restarts = 0;
    std::stop_token stop{};
    bool probe = true;
};

inline Ranking improve(const Costs &c, bool strict, const Controls &ctl) {
    Ranking best = heuristic(c, strict);
    I ub = score(c, best);
    std::mt19937 rng(20261223);
    for (int attempt = 0; attempt <= ctl.restarts && !ctl.stop.stop_requested(); ++attempt) {
        Ranking r = best;
        if (attempt) {
            std::iota(r.begin(), r.end(), 0);
            std::shuffle(r.begin(), r.end(), rng);
            r = heuristic(c, strict, 8, r);
        }
        // Optimize consecutive whole groups. Never bisect an existing tie.
        if (ctl.window > 1) {
            for (int start = 0; start < c.n && !ctl.stop.stop_requested(); ++start) {
                Ranking group;
                for (int k = start; k < c.n; k++) {
                    auto sz = group.size();
                    for (int i = 0; i < c.n; i++)
                        if (r[i] == k)
                            group.push_back(i);
                    if (group.size() == sz || int(group.size()) > ctl.window) {
                        group.resize(sz);
                        break;
                    }
                }
                if (group.size() < 2)
                    continue;
                Costs d = restrict_to(c, group);
                Ranking old;
                for (int i : group)
                    old.push_back(r[i]);
                auto x = subset_dp(d, strict);
                if (x.upper >= score(d, old))
                    continue;
                for (int &v : r)
                    v *= ctl.window + 1;
                for (int i = 0; i < d.n; i++)
                    r[group[i]] = start * (ctl.window + 1) + x.rank[i];
                r = normalize(r);
            }
        }
        if (I v = score(c, r); v < ub) {
            best = r;
            ub = v;
        }
    }
    return best;
}

// Search in excess above the sum of pair minima. The cost of a suffix
// depends only on its set, so a cheaper completed prefix dominates.
class Search {
    const Costs &c;
    bool strict;
    const Controls &ctl;
    std::uint64_t remaining;
    const Packing &p;
    Costs excess;
    std::vector<M> adj;
    std::vector<std::pair<M, I>> charges;
    std::unordered_map<M, I> seen;
    Ranking path, order;
    Result ans;
    I base;
    bool stopped = false;
    I open = INF;
    bool finest(M b) const {
        if (std::has_single_bit(b))
            return true;
        for (M t = b; t; t &= t - 1) {
            int i = low(t);
            I f = 0, g = 0;
            for (M u = b ^ bit(i); u; u &= u - 1) {
                int j = low(u);
                f += c.before[i][j] - c.tie[i][j];
                g += c.before[j][i] - c.tie[i][j];
            }
            if (f <= 0 || g <= 0)
                return false;
        }
        return true;
    }

    // B must be in the first group. Every outsider either joins ALL of
    // B or comes after ALL of B. Ignoring its other obligations is safe.
    static I charge(const Costs &z, M s, M b, M allowed) {
        I val = 0;
        for (M t = b; t; t &= t - 1) {
            int i = low(t);
            for (M u = t & (t - 1); u; u &= u - 1)
                val += z.tie[i][low(u)];
        }
        for (M u = s ^ b; u; u &= u - 1) {
            int j = low(u);
            I tie = 0, ahead = 0;
            for (M t = b; t; t &= t - 1) {
                int i = low(t);
                tie += z.tie[i][j];
                ahead += z.before[i][j];
            }
            val += allowed & bit(j) ? std::min(tie, ahead) : ahead;
        }
        return val;
    }

    // Enumerate connected induced sets once, by frontier inclusion/exclusion.
    void grow(M s, M b, M allowed, M front, I prefix, I lb, int rank) {
        if (lb >= ans.upper)
            return;
        if (stopped || !remaining || ctl.stop.stop_requested()) {
            stopped = true;
            open = std::min(open, lb);
            return;
        }
        --remaining;
        I bound =
            std::max(prefix + charge(excess, s, b, allowed), lb + charge(p.slack, s, b, allowed));
        if (bound >= ans.upper)
            return;
        if (finest(b)) {
            I v = prefix + charge(excess, s, b, 0);
            if (v < ans.upper) {
                for (M t = b; t; t &= t - 1)
                    path[low(t)] = rank;
                visit(s ^ b, v, rank + 1);
            }
        }
        while (front && bound < ans.upper) {
            if (stopped) {
                open = std::min(open, bound);
                return;
            }
            int i = low(front);
            front ^= bit(i);
            allowed ^= bit(i);
            grow(s, b | bit(i), allowed, front | (adj[i] & allowed), prefix, lb, rank);
        }
    }
    void visit(M s, I prefix, int rank) {
        if (!s) {
            ans.upper = prefix;
            ans.rank = path;
            return;
        }
        auto it = seen.find(s);
        if (it != seen.end() && it->second <= prefix)
            return;
        I lb = prefix;
        for (auto [mask, gain] : charges)
            if ((s & mask) == mask)
                lb += gain;
        if (lb >= ans.upper)
            return;
        M allowed = s;
        for (int i : order)
            if (s & bit(i)) {
                if (stopped) {
                    open = std::min(open, lb);
                    return;
                }
                allowed ^= bit(i);
                grow(s, bit(i), strict ? 0 : allowed, adj[i] & allowed, prefix, lb, rank);
                if (lb >= ans.upper)
                    break;
            }
        if (!stopped && (seen.size() < ctl.cache_entries || seen.contains(s)))
            seen[s] = prefix;
    }

  public:
    Search(const Costs &costs, bool strict_mode, std::uint64_t budget, const Controls &settings,
           const Packing &packing, Result incumbent)
        : c(costs), strict(strict_mode), ctl(settings), remaining(budget), p(packing), excess(c.n),
          adj(c.n), path(c.n), order(c.n), ans(std::move(incumbent)), base(pair_bound(c, strict)) {
        for (int i = 0; i < c.n; i++)
            for (int j = 0; j < c.n; j++)
                if (i != j) {
                    I m = minimum(c, i, j, strict);
                    excess.before[i][j] = c.before[i][j] - m;
                    if (!strict) {
                        excess.tie[i][j] = c.tie[i][j] - m;
                        if (c.before[i][j] + c.before[j][i] > 2 * c.tie[i][j])
                            adj[i] |= bit(j);
                    }
                }
        for (auto [i, j, k, g] : p.charges)
            charges.emplace_back(bit(i) | bit(j) | bit(k), g);
        std::iota(order.begin(), order.end(), 0);
        std::stable_sort(order.begin(), order.end(),
                         [&](int i, int j) { return ans.rank[i] < ans.rank[j]; });
    }
    Result run() {
        ans.upper -= base;
        visit(bit(c.n) - 1, 0, 0);
        ans.upper += base;
        ans.lower = std::max(ans.lower, base + std::min(open, ans.upper - base));
        return ans;
    }
};
} // namespace kemeny
