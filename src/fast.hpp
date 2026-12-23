#pragma once
#include <random>
// Included by kemeny.hpp. Only the input costs require quadratic storage.
namespace kemeny {
// Dynamic programming for an optimal partition of a fixed permutation.
// delta[j] = excess cost for tying positions j..end instead of keeping
// them in their current strict order. Each unordered pair is visited once.
inline Ranking partition(const Costs &c, const Ranking &order) {
    std::vector<I> dp(c.n + 1), delta(c.n);
    Ranking start(c.n + 1), r(c.n);
    for (int end = 0; end < c.n; ++end) {
        I extra = 0;
        dp[end + 1] = dp[end];
        start[end + 1] = end;
        for (int j = end - 1; j >= 0; --j) {
            int a = order[j], b = order[end];
            extra += c.tie[a][b] - c.before[a][b];
            delta[j] += extra;
            I v = dp[j] + delta[j];
            if (v < dp[end + 1]) {
                dp[end + 1] = v;
                start[end + 1] = j;
            }
        }
    }
    int k = c.n, groups = 0;
    while (k) {
        for (int j = start[k]; j < k; ++j)
            r[order[j]] = groups;
        ++groups;
        k = start[k];
    }
    for (auto &x : r)
        x = groups - 1 - x;
    return r;
}

// One pass of strict relocations takes O(n^2). Refit ties after each
// pass, retaining the best weak order even if later strict passes hurt it.
inline Result fast(const Costs &c, bool strict = false, int sweeps = 3) {
    c.validate();
    if (sweeps < 0)
        throw std::invalid_argument("negative sweep count");
    Ranking order(c.n), r(c.n);
    std::iota(order.begin(), order.end(), 0);
    std::vector<I> net(c.n);
    for (int i = 0; i < c.n; ++i)
        for (int j = i + 1; j < c.n; ++j) {
            I d = c.before[i][j] - c.before[j][i];
            net[i] += d;
            net[j] -= d;
        }
    std::stable_sort(order.begin(), order.end(), [&](int i, int j) { return net[i] < net[j]; });
    Result best{pair_bound(c, strict), INF, {}};
    for (int pass = 0;; ++pass) {
        if (strict) {
            for (int i = 0; i < c.n; ++i)
                r[order[i]] = i;
        } else
            r = partition(c, order);
        I cost = score(c, r);
        if (!pass || cost < best.upper) {
            best.upper = cost;
            best.rank = r;
        }
        if (pass == sweeps || best.exact())
            break;
        bool changed = false;
        for (int i = 0; i < c.n; ++i) {
            int pos = int(std::find(order.begin(), order.end(), i) - order.begin());
            order.erase(order.begin() + pos);
            I change = 0, low = 0, old = 0;
            int place = 0;
            for (int j = 0; j < c.n - 1; ++j) {
                int a = order[j];
                change += c.before[a][i] - c.before[i][a];
                if (j + 1 == pos)
                    old = change;
                if (change < low) {
                    low = change;
                    place = j + 1;
                }
            }
            if (low >= old)
                place = pos;
            changed |= place != pos;
            order.insert(order.begin() + place, i);
        }
        if (!changed)
            break;
    }
    // A final weak-order sweep considers a join or an insertion in each
    // gap. Buckets are renumbered by counting, without sorting per move.
    if (!strict && sweeps && !best.exact()) {
        auto &rank = best.rank;
        std::vector<I> left(c.n), right(c.n), join(c.n);
        Ranking ids(c.n);
        for (int pass = 0; pass < sweeps; ++pass) {
            bool changed = false;
            for (int i = 0; i < c.n; ++i) {
                std::fill(ids.begin(), ids.end(), 0);
                for (int j = 0; j < c.n; ++j)
                    if (j != i)
                        ids[rank[j]] = 1;
                int groups = 0;
                for (int &v : ids)
                    if (v)
                        v = groups++;
                std::fill_n(left.begin(), groups, 0);
                std::fill_n(right.begin(), groups, 0);
                std::fill_n(join.begin(), groups, 0);
                I original = 0, running = 0;
                for (int j = 0; j < c.n; ++j)
                    if (j != i) {
                        int b = ids[rank[j]];
                        running += c.before[i][j];
                        left[b] += c.before[i][j];
                        right[b] += c.before[j][i];
                        join[b] += c.tie[i][j];
                        original += c.pair(i, j, rank[i], rank[j]);
                    }
                I value = original;
                int dest = -1;
                for (int k = 0; k <= groups; ++k) {
                    if (running < value) {
                        value = running;
                        dest = 2 * k;
                    }
                    if (k == groups)
                        break;
                    I merged = running - left[k] + join[k];
                    if (merged < value) {
                        value = merged;
                        dest = 2 * k + 1;
                    }
                    running += right[k] - left[k];
                }
                if (dest < 0)
                    continue;
                changed = true;
                for (int j = 0; j < c.n; ++j)
                    if (j != i) {
                        int b = ids[rank[j]];
                        rank[j] = b + int(dest % 2 == 0 && b >= dest / 2);
                    }
                rank[i] = dest / 2;
                best.upper -= original - value;
            }
            if (!changed)
                break;
        }
    }
    return best;
}
// An intermediate budget. Mix random insertion with exact strict
// windows, then recover the best weak segmentation of each permutation.
inline Result polish(const Costs &c, bool strict = false) {
    Result best = fast(c, strict);
    if (best.exact())
        return best;
    Ranking seed(c.n), ids(c.n);
    std::iota(ids.begin(), ids.end(), 0);
    seed = ids;
    std::stable_sort(seed.begin(), seed.end(),
                     [&](int i, int j) { return best.rank[i] < best.rank[j]; });
    std::mt19937 rng(47);
    Ranking gaps;
    for (int attempt = 0; attempt < 4; ++attempt) {
        Ranking order = seed;
        if (attempt)
            std::shuffle(order.begin(), order.end(), rng);
        for (int sweep = 0; sweep < 4; ++sweep) {
            std::shuffle(ids.begin(), ids.end(), rng);
            for (int i : ids) {
                order.erase(std::find(order.begin(), order.end(), i));
                I delta = 0, low = 0;
                gaps.assign(1, 0);
                for (int j = 0; j < int(order.size()); ++j) {
                    int a = order[j];
                    delta += c.before[a][i] - c.before[i][a];
                    if (delta < low) {
                        low = delta;
                        gaps.clear();
                    }
                    if (delta == low)
                        gaps.push_back(j + 1);
                }
                order.insert(order.begin() + gaps[rng() % gaps.size()], i);
            }
            // Overlap consecutive windows by half their width.
            int k = std::min(c.n, 8);
            for (int i = 0;; i = std::min(c.n - k, i + std::max(1, k / 2))) {
                Ranking items(order.begin() + i, order.begin() + i + k);
                auto r = subset_dp(restrict_to(c, items), true).rank;
                for (int j = 0; j < k; ++j)
                    order[i + r[j]] = items[j];
                if (i + k == c.n)
                    break;
            }
            Ranking r(c.n);
            if (strict) {
                for (int i = 0; i < c.n; i++)
                    r[order[i]] = i;
            } else {
                r = partition(c, order);
            }
            if (I val = score(c, r); val < best.upper) {
                best.upper = val;
                best.rank = r;
                if (best.exact())
                    return best;
            }
        }
    }
    return best;
}
} // namespace kemeny
