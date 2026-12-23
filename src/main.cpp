#include "kemeny.hpp"
#include <iostream>
#include <string>
int main(int argc, char **argv) {
    try {
        bool strict = false, profile = false, bottom = false, cert = false, pairs = false;
        kemeny::Controls ctl;
        bool fast = false, polish = false;
        auto count = [](std::string token) {
            if (token.empty() || token.find_first_not_of("0123456789") != std::string::npos)
                throw std::invalid_argument("invalid count");
            return std::stoull(token);
        };
        int limit = 16;
        std::uint64_t budget = 0;
        for (int i = 1; i < argc; ++i) {
            std::string a = argv[i];
            if (a == "--strict")
                strict = true;
            else if (a == "--profile")
                profile = true;
            else if (a == "--limit" && i + 1 < argc)
                limit = std::stoi(argv[++i]);
            else if (a == "--budget" && i + 1 < argc)
                budget = count(argv[++i]);
            else if (a == "--cache" && i + 1 < argc)
                ctl.cache_entries = count(argv[++i]);
            else if (a == "--window" && i + 1 < argc)
                ctl.window = std::stoi(argv[++i]);
            else if (a == "--restarts" && i + 1 < argc)
                ctl.restarts = std::stoi(argv[++i]);
            else if (a == "--polish")
                polish = true;
            else if (a == "--fast")
                fast = true;
            else if (a == "--no-probe")
                ctl.probe = false;
            else if (a == "--bottom")
                bottom = true;
            else if (a == "--pairs")
                pairs = true;
            else if (a == "--certificate")
                cert = true;
            else
                throw std::invalid_argument("unknown option");
        }
        int n;
        if (!(std::cin >> n) || n < 0 || n > 2000)
            throw std::invalid_argument("invalid n");
        kemeny::Costs c(n);
        if ((bottom && !profile) || (profile && pairs))
            throw std::invalid_argument("incompatible input options");
        if (pairs) {
            int m;
            if (!(std::cin >> m) || m < 0)
                throw std::invalid_argument("invalid observation count");
            for (int k = 0; k < m; k++) {
                int i, j, rel;
                kemeny::I w;
                if (!(std::cin >> i >> j >> rel >> w) || i < 0 || j < 0 || i >= n || j >= n ||
                    i == j || rel < -1 || rel > 1 || w < 0 || w > kemeny::INF / 2)
                    throw std::invalid_argument("invalid pair");
                auto add = [](kemeny::I &a, kemeny::I b) {
                    if (a > kemeny::INF - b)
                        throw std::overflow_error("pair cost");
                    a += b;
                };
                add(c.before[i][j], (1 + rel) * w);
                add(c.before[j][i], (1 - rel) * w);
                add(c.tie[i][j], rel ? w : 0);
                c.tie[j][i] = c.tie[i][j];
            }
        } else if (profile) {
            int m;
            if (!(std::cin >> m) || m < 0)
                throw std::invalid_argument("invalid ballot count");
            for (int k = 0; k < m; ++k) {
                kemeny::I w;
                kemeny::Ranking r(n);
                if (!(std::cin >> w))
                    throw std::invalid_argument("missing weight");
                for (int &x : r)
                    if (!(std::cin >> x) || x < -1)
                        throw std::invalid_argument("invalid rank");
                if (bottom && std::find(r.begin(), r.end(), -1) != r.end()) {
                    r = kemeny::normalize(r);
                    // -1, when present, is now the first rank.
                    for (int &v : r)
                        if (v == 0)
                            v = n;
                }
                c.ballot(r, w);
            }
        } else
            for (int i = 0; i < n; ++i)
                for (int j = i + 1; j < n; ++j) {
                    if (!(std::cin >> c.before[i][j] >> c.tie[i][j] >> c.before[j][i]))
                        throw std::invalid_argument("missing costs");
                    c.tie[j][i] = c.tie[i][j];
                }
        std::cin >> std::ws;
        if (!std::cin.eof())
            throw std::invalid_argument("unexpected trailing data");
        if ((fast && polish) || ((fast || polish) && (budget || ctl.window || ctl.restarts)))
            throw std::invalid_argument("fast mode has no search budget, windows or restarts");
        auto r = polish ? kemeny::polish(c, strict)
                 : fast ? kemeny::fast(c, strict)
                        : kemeny::solve(c, strict, limit, budget, ctl);
        if (cert && n > 128)
            throw std::invalid_argument("certificate requires n <= 128");
        std::cout << "{\"lower\":" << r.lower << ",\"upper\":" << r.upper
                  << ",\"exact\":" << (r.exact() ? "true" : "false") << ",\"ranks\":[";
        for (int i = 0; i < n; ++i)
            std::cout << (i ? "," : "") << r.rank[i];
        std::cout << "]";
        if (cert) {
            auto p = kemeny::pack(c, strict);
            std::cout << ",\"pair\":" << kemeny::pair_bound(c, strict)
                      << ",\"disjoint\":" << kemeny::triple_bound(c, strict)
                      << ",\"packed\":" << p.lower << ",\"charges\":[";
            bool first = true;
            for (auto [i, j, k, g] : p.charges) {
                std::cout << (first ? "" : ",") << "[" << i << "," << j << "," << k << "," << g
                          << "]";
                first = false;
            }
            std::cout << "]";
        }
        std::cout << "}\n";
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
