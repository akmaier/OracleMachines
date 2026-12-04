#include <algorithm>
// Scalar Wiedemann certificates for a supplied sparse square residue matrix.
// Polynomial bits are in increasing degree. The Python driver verifies the
// field, the chosen root, the matrix construction, and the returned solve.
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <vector>
#if defined(__ARM_FEATURE_CRYPTO) && defined(__aarch64__)
#include <arm_neon.h>
#elif defined(__PCLMUL__)
#include <wmmintrin.h>
#endif

using Word = std::uint64_t;
using Element = unsigned __int128;

static inline Element carryless(Word a, Word b) {
#if defined(__ARM_FEATURE_CRYPTO) && defined(__aarch64__)
    return vmull_p64(a, b);
#elif defined(__PCLMUL__)
    __m128i x = _mm_clmulepi64_si128(_mm_set_epi64x(0, a), _mm_set_epi64x(0, b), 0);
    return static_cast<Element>(static_cast<Word>(_mm_cvtsi128_si64(_mm_srli_si128(x, 8)))) << 64 |
           static_cast<Word>(_mm_cvtsi128_si64(x));
#else
    Element value = 0;
    while (b) {
        value ^= static_cast<Element>(a) << __builtin_ctzll(b);
        b &= b-1;
    }
    return value;
#endif
}

struct Field {
    unsigned degree;
    Word tail;
    Element mask;

    Element multiply(Element a, Element b) const {
        Element low = carryless(static_cast<Word>(a), static_cast<Word>(b));
        Element high = 0;
        if (degree > 64) {
            Word ah = a >> 64, bh = b >> 64;
            Element top = carryless(ah, bh);
            Element middle = carryless(static_cast<Word>(a)^ah, static_cast<Word>(b)^bh) ^ low ^ top;
            low ^= middle << 64;
            high = (middle >> 64) ^ top;
        }
        Element overflow = (low >> degree) | (high << (128-degree));
        Element folded = carryless(static_cast<Word>(overflow), tail);
        if (degree > 64) folded ^= carryless(overflow >> 64, tail) << 64;
        while (folded >> degree) {
            Element excess = folded >> degree;
            folded = (folded & mask) ^ carryless(static_cast<Word>(excess), tail);
        }
        return (low & mask) ^ folded;
    }

    Element inverse(Element x) const {
        if (!x) throw std::invalid_argument("zero denominator");
        Element value = 1;
        for (unsigned i=1; i<degree; ++i) value = multiply(multiply(value, value), x);
        return multiply(value, value);
    }
};

static Element read_element() {
    Word hi, lo;
    if (!(std::cin >> hi >> lo)) throw std::runtime_error("incomplete field element");
    return (static_cast<Element>(hi) << 64) | lo;
}

static void write_element(Element value) {
    std::cout << static_cast<Word>(value >> 64) << ' ' << static_cast<Word>(value) << '\n';
}

struct Term {
    unsigned column;
    unsigned shift;
};

struct Matrix {
    Field field;
    std::vector<unsigned> offsets;
    std::vector<Term> terms;
    std::vector<Element> powers, scales;

    void apply(const std::vector<Element>& input, std::vector<Element>& output) const {
        for (unsigned row=0; row<scales.size(); ++row) {
            Element sum = 0;
            for (unsigned j=offsets[row]; j<offsets[row+1]; ++j) {
                const auto term = terms[j];
                if (term.shift == 0) sum ^= input[term.column];
                else sum ^= field.multiply(powers[term.shift], input[term.column]);
            }
            output[row] = field.multiply(scales[row], sum);
        }
    }
};

// Shortest scalar recurrence on the observed prefix, in lag order.
static std::vector<Element> berlekamp_massey(const Field& field, const std::vector<Element>& values) {
    std::vector<Element> current{1}, previous{1};
    unsigned degree = 0, distance = 1;
    Element inverse_discrepancy = 1;
    for (unsigned i=0; i<values.size(); ++i) {
        Element discrepancy = values[i];
        for (unsigned j=1; j<=degree; ++j) discrepancy ^= field.multiply(current[j], values[i-j]);
        if (!discrepancy) {
            ++distance;
            continue;
        }
        bool extend = 2*degree <= i;
        std::vector<Element> saved;
        if (extend) saved = current;
        Element scale = field.multiply(discrepancy, inverse_discrepancy);
        if (current.size() < previous.size()+distance) current.resize(previous.size()+distance);
        for (unsigned j=0; j<previous.size(); ++j)
            current[j+distance] ^= field.multiply(scale, previous[j]);
        if (extend) {
            degree = i+1-degree;
            previous.swap(saved);
            inverse_discrepancy = field.inverse(discrepancy);
            distance = 1;
        } else ++distance;
    }
    current.resize(degree+1);
    return current;
}

// Rank probe on an implicit Schur complement. The triangular equations
// restore eliminated variables before applying the residual rows. For word
// fields accumulate carryless products and reduce only once per row.
template<class Scalar>
static int border_probe(const Field& field, unsigned n, bool solve) {
    constexpr bool small=sizeof(Scalar)==1;
    if (field.degree>(small ? 4u : 63u)) return 2;
    unsigned pivots;
    if (!(std::cin >> pivots)) return 2;
    const Word size=Word(1)<<field.degree;
    std::uint8_t product[256]{};
    if constexpr (small) {
        for (unsigned a=0; a<size; ++a) for (unsigned b=0; b<size; ++b)
            product[(a<<4)|b]=static_cast<unsigned>(field.multiply(a,b));
    }
    auto reduce = [&](Element v) {
        Word mask=size-1;
        Element folded=carryless(static_cast<Word>(v>>field.degree),field.tail);
        while (folded>>field.degree)
            folded=(folded&mask)^carryless(static_cast<Word>(folded>>field.degree),field.tail);
        return static_cast<Word>(v&mask)^static_cast<Word>(folded);
    };
    std::vector<unsigned> perm(n),offsets{0},columns;
    std::vector<Scalar> scales(n),dual(n),coeffs,work(n+pivots),next(n);
    std::vector<bool> seen(n,false);
    for (unsigned i=0; i<n; ++i) {
        Word scale,initial,d;
        if (!(std::cin >> perm[i] >> scale >> initial >> d) || perm[i]>=n ||
            seen[perm[i]] || !scale || scale>=size || initial>=size || d>=size) return 2;
        seen[perm[i]]=true;
        scales[i]=scale; work[i]=initial; dual[i]=d;
    }
    for (unsigned i=0; i<pivots+n; ++i) {
        unsigned count;
        if (!(std::cin >> count)) return 2;
        for (unsigned j=0; j<count; ++j) {
            unsigned column;
            Word c;
            if (!(std::cin >> column >> c) || column>=n+std::min(i,pivots) || !c || c>=size ||
                column>(~0u>>4)) return 2;
            if constexpr (small) columns.push_back((column<<4)|static_cast<unsigned>(c));
            else { columns.push_back(column); coeffs.push_back(c); }
        }
        offsets.push_back(columns.size());
    }
    auto apply = [&]() {
        for (unsigned i=0; i<pivots+n; ++i) {
            Scalar value=0;
            if constexpr (small) {
                for (unsigned j=offsets[i]; j<offsets[i+1]; ++j) {
                    unsigned term=columns[j];
                    value ^= product[(work[term>>4]<<4)|(term&15)];
                }
            } else {
                Element sum=0;
                for (unsigned j=offsets[i]; j<offsets[i+1]; ++j)
                    sum ^= carryless(work[columns[j]],coeffs[j]);
                value=reduce(sum);
            }
            if (i<pivots) work[n+i]=value;
            else if constexpr (small) next[perm[i-pivots]]=product[(scales[i-pivots]<<4)|value];
            else next[perm[i-pivots]]=reduce(carryless(scales[i-pivots],value));
        }
    };
    if (solve) {
        std::vector<Scalar> rhs(work.begin(), work.begin()+n);
        for (unsigned j=1; j<n; ++j) {
            Word c;
            if (!(std::cin >> c) || c >= size) return 2;
            apply();
            for (unsigned i=0; i<n; ++i) {
                if constexpr (small) work[i] = next[i] ^ product[(c<<4)|rhs[i]];
                else work[i] = next[i] ^ reduce(carryless(c,rhs[i]));
            }
        }
        Word constant;
        if (!(std::cin >> constant) || !constant || constant >= size) return 2;
        Element inverse = field.inverse(constant);
        for (unsigned i=0; i<n; ++i) write_element(field.multiply(work[i],inverse));
        return 0;
    }
    std::vector<Element> sequence(2*n);
    for (auto& sample : sequence) {
        apply();
        Element sum=0;
        for (unsigned i=0; i<n; ++i) {
            work[i]=next[i];
            if constexpr (small) sum ^= product[(dual[i]<<4)|next[i]];
            else sum ^= carryless(dual[i],next[i]);
        }
        if constexpr (small) sample=sum;
        else sample=reduce(sum);
    }
    auto recurrence=berlekamp_massey(field,sequence);
    std::cout << n << ' ' << recurrence.size()-1 << '\n';
    for (auto v:recurrence) write_element(v);
    write_element(sequence[0]);
    write_element(sequence[1]);
    return 0;
}

int main() {
    std::ios::sync_with_stdio(false);
    unsigned n, width, degree, cached;
    Word tail;
    if (!(std::cin >> n >> width >> degree >> tail >> cached) || !n || !width || degree<1 || degree>126 || !tail)
        return 2;
    unsigned tail_degree = 63-__builtin_clzll(tail);
    if (tail_degree>=degree || degree+tail_degree>127) return 2;
    Field field{degree, tail, (static_cast<Element>(1) << degree)-1};
    if (cached==2 || cached==4) return border_probe<std::uint8_t>(field,n,cached==4);
    if (cached==3 || cached==5) return border_probe<Word>(field,n,cached==5);
    if (cached>1) return 2;
    Matrix matrix{field, {0}, {}, std::vector<Element>(width), std::vector<Element>(n)};
    Element root = read_element();
    matrix.powers[0] = 1;
    for (unsigned j=1; j<width; ++j) matrix.powers[j] = field.multiply(root, matrix.powers[j-1]);
    std::vector<Element> state(n), dual(n), rhs(n), next(n);
    for (unsigned i=0; i<n; ++i) {
        matrix.scales[i] = read_element();
        state[i] = read_element();
        dual[i] = read_element();
        rhs[i] = read_element();
        unsigned count;
        if (!(std::cin >> count)) return 2;
        for (unsigned j=0; j<count; ++j) {
            Term term;
            if (!(std::cin >> term.column >> term.shift) || term.column>=n || term.shift>=width) return 2;
            matrix.terms.push_back(term);
        }
        matrix.offsets.push_back(matrix.terms.size());
    }
    std::vector<Element> recurrence;
    if (cached) {
        recurrence.resize(n+1);
        for (auto& coefficient: recurrence) coefficient = read_element();
        if (recurrence.front() != 1 || !recurrence.back()) return 2;
    } else {
        std::vector<Element> sequence(2*n);
        for (Element& value : sequence) {
            matrix.apply(state, next);
            state.swap(next);
            for (unsigned j=0; j<n; ++j) value ^= field.multiply(dual[j], state[j]);
        }
        recurrence = berlekamp_massey(field, sequence);
    }
    std::cout << n << ' ' << recurrence.size()-1 << '\n';
    for (auto v: recurrence) write_element(v);
    if (recurrence.size() == n+1 && recurrence.back()) {
        // Horner evaluation of M^{-1} rhs from the full characteristic polynomial.
        state = rhs;
        for (unsigned j=1; j<n; ++j) {
            matrix.apply(state, next);
            for (unsigned i=0; i<n; ++i) next[i] ^= field.multiply(recurrence[j], rhs[i]);
            next.swap(state);
        }
        Element inv = field.inverse(recurrence.back());
        for (auto v: state) write_element(field.multiply(inv, v));
    }
}
