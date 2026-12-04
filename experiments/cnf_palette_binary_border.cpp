// Expand a sparse triangular substitution in 256-bit stripes, then eliminate
// its binary residual matrix in eight-column panels. The last column is a RHS.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <vector>

using Word = std::uint64_t;
using Stripe = std::array<Word,4>;

static unsigned byte_at(const Word* row, unsigned col) {
    return static_cast<unsigned>((row[col/64] >> (col%64)) & 255);
}

int main() {
    unsigned m, triangular, nr, limit;
    std::uint64_t budget;
    if (!(std::cin >> m >> triangular >> nr >> limit >> budget)) return 2;
    const unsigned words = m/64+1;  // includes RHS bit m
    const auto dense_words = std::uint64_t(nr)*words;
    const auto table_words = std::uint64_t(256)*words;
    const auto payload = dense_words+table_words+4*(std::uint64_t(m)+triangular);
    if (payload > budget/sizeof(Word)) { std::cerr << "binary border exceeds payload budget\n"; return 3; }
    std::vector<std::vector<unsigned>> source(triangular+nr);
    std::vector<unsigned> target(source.size());
    for (unsigned i=0; i<source.size(); ++i) {
        unsigned count;
        if (!(std::cin >> target[i] >> count) || target[i]>1) return 2;
        source[i].resize(count);
        for (auto& v : source[i])
            if (!(std::cin >> v) || v>=m+std::min(i,triangular)) return 2;
    }
    std::vector<Word> matrix(dense_words), table(table_words);
    std::vector<Stripe> values(m+triangular);
    for (unsigned base=0; base<words; base+=4) {
        std::fill(values.begin(),values.begin()+m,Stripe{});
        for (unsigned j=64*base; j<std::min(m,64*(base+4)); ++j)
            values[j][j/64-base] = Word(1) << (j%64);
        for (unsigned i=0; i<source.size(); ++i) {
            Stripe value{};
            for (auto v : source[i])
                for (unsigned l=0; l<4; ++l) value[l] ^= values[v][l];
            if (target[i] && base<=m/64 && m/64<base+4)
                value[m/64-base] ^= Word(1) << (m%64);
            if (i<triangular) values[m+i] = value;
            else std::copy_n(value.begin(),std::min(4u,words-base),
                             matrix.data()+std::uint64_t(i-triangular)*words+base);
        }
    }

    std::vector<Word*> rows(nr);
    for (unsigned i=0; i<nr; ++i) rows[i]=matrix.data()+std::uint64_t(i)*words;
    std::vector<unsigned> pivots;
    std::uint64_t xored_words=0;
    for (unsigned col=0; col<m && pivots.size()<nr; col+=8) {
        const unsigned head=pivots.size(), width=std::min(8u,m-col);
        const unsigned mask=(1u<<width)-1, start=col/64;
        std::array<unsigned,8> basis{};
        unsigned count=0;
        // Discover independent panel masks without touching full rows.
        for (unsigned i=head; i<nr && count<width; ++i) {
            unsigned v=byte_at(rows[i],col)&mask;
            while (v) {
                unsigned bit=__builtin_ctz(v);
                if (basis[bit]) v ^= basis[bit];
                else {
                    basis[bit]=v;
                    std::swap(rows[i],rows[head+count]);
                    ++count;
                    break;
                }
            }
        }
        if (!count) continue;
        unsigned rank=0;
        std::array<unsigned,256> decode{};
        for (unsigned j=0; j<width && rank<count; ++j) {
            unsigned r=rank;
            while (r<count && !(byte_at(rows[head+r],col)&(1u<<j))) ++r;
            if (r==count) continue;
            std::swap(rows[head+r],rows[head+rank]);
            for (unsigned t=0; t<count; ++t) {
                if (t==rank || !(byte_at(rows[head+t],col)&(1u<<j))) continue;
                for (unsigned w=start; w<words; ++w) rows[head+t][w] ^= rows[head+rank][w];
                xored_words += words-start;
            }
            for (unsigned v=0; v<=mask; ++v) if (v&(1u<<j)) decode[v] |= 1u<<rank;
            pivots.push_back(col+j);
            ++rank;
        }
        if (rank != count) return 4;
        for (unsigned v=1; v<(1u<<rank); ++v) {
            auto out=table.data()+std::uint64_t(v)*words;
            auto prev=table.data()+std::uint64_t(v&(v-1))*words;
            auto row=rows[head+__builtin_ctz(v)];
            for (unsigned w=start; w<words; ++w) out[w]=prev[w]^row[w];
            xored_words += words-start;
        }
        for (unsigned i=head+rank; i<nr; ++i) {
            unsigned v=decode[byte_at(rows[i],col)&mask];
            if (!v) continue;
            auto add=table.data()+std::uint64_t(v)*words;
            for (unsigned w=start; w<words; ++w) rows[i][w] ^= add[w];
            xored_words += words-start;
        }
    }
    std::vector<bool> used(m,false);
    for (auto p : pivots) used[p]=true;
    bool compatible=true;
    for (unsigned i=pivots.size(); i<nr; ++i)
        if ((rows[i][m/64]>>(m%64))&1) compatible=false;
    const unsigned emitted=std::min<unsigned>(limit,m-pivots.size());
    std::cout << pivots.size() << ' ' << emitted << ' ' << compatible << ' '
              << payload << ' ' << xored_words << '\n';
    auto solve = [&](unsigned bit) {
        std::vector<Word> result(words);
        result[bit/64] |= Word(1) << (bit%64);  // bit==m supplies the inhomogeneous RHS
        for (unsigned i=pivots.size(); i-->0;) {
            Word parity=0;
            for (unsigned w=0; w<words; ++w) parity ^= rows[i][w]&result[w];
            if (__builtin_parityll(parity)) result[pivots[i]/64] |= Word(1) << (pivots[i]%64);
        }
        result[m/64] &= ~(Word(1) << (m%64));
        for (auto v : result) std::cout << v << ' ';
        std::cout << '\n';
    };
    for (unsigned j=0,done=0; j<m && done<emitted; ++j)
        if (!used[j]) { solve(j); ++done; }
    if (compatible) solve(m);
}
