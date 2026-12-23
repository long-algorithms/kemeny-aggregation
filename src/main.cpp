#include "kemeny.hpp"
#include <iostream>
#include <string>
int main(int argc, char **argv) {
    try {
        bool strict = false, profile = false;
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
                budget = std::stoull(argv[++i]);
            else
                throw std::invalid_argument("unknown option");
        }
        int n;
        if (!(std::cin >> n) || n < 0 || n > 2000)
            throw std::invalid_argument("invalid n");
        kemeny::Costs c(n);
        if (profile) {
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
                c.ballot(r, w);
            }
        } else
            for (int i = 0; i < n; ++i)
                for (int j = i + 1; j < n; ++j) {
                    if (!(std::cin >> c.before[i][j] >> c.tie[i][j] >> c.before[j][i]))
                        throw std::invalid_argument("missing costs");
                    c.tie[j][i] = c.tie[i][j];
                }
        auto r = kemeny::solve(c, strict, limit, budget);
        std::cout << "{\"lower\":" << r.lower << ",\"upper\":" << r.upper
                  << ",\"exact\":" << (r.exact() ? "true" : "false") << ",\"ranks\":[";
        for (int i = 0; i < n; ++i)
            std::cout << (i ? "," : "") << r.rank[i];
        std::cout << "]}\n";
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
