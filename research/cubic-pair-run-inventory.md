# What the run lengths reveal about marked SAT cycles

**Odd inflation preserves the exact number of candidate orbits at every size.** Every word sharing an inflated complete profile comes from a word sharing the primitive profile. This rules out a third orbit at any odd inflation of the known two-orbit collisions. A separate set of primitive and interleaved constructions tested below also produced at most two.

There is a positive recognition result at arbitrarily large switch counts. When the run lengths are distinct, close enough in magnitude and have distinct pair sums, a single signed coefficient diagonal recovers their cyclic order in linear arithmetic work. One rule then handles factorially many distinguishable profiles at the same size. This concerns the [marked signed-cycle representation](cubic-pair-profile-fibers.md).

## A marked word is an ordinary cycle with two adjacent odd runs

Let $W$ be a suffix of $n-1$ clean pairs. Set

$$
P=\begin{pmatrix}r&t\\0&1\end{pmatrix},\qquad Q=P^T,\qquad
p^2=(1-r)^2+t^2,\qquad C=\frac1p\begin{pmatrix}r-1&t\\t&1-r\end{pmatrix}.
$$

Then $C^2=I$, $CP=QC$, and the microletters $A=PC,B=CP$ have common trace $p$ and determinant $-r$. The clean pairs $AB,BA$ are $P^2,Q^2$ and the mark $B^2$ is $QP$. Thus the observed marked trace is the ordinary cyclic trace of $QP$ followed by two copies of $P$ or $Q$ per suffix letter. This specialization preserves every homogeneous formal coefficient. Indeed the ratios $q/d=-(r+1/r)$ and $p^2/d=-((1-r)^2+t^2)/r$ are algebraically independent, where $q=\operatorname{tr}(AB)=1+r^2$.

Start the cyclic run list just after the marked $Q$ and end with the run containing that $Q$. The first and last lengths are odd, all interior lengths are even, and the total is $2n$. Halving each length with the integer part gives the original suffix, alternating between $P$ and $Q$. Reversing the length list gives the reverse-complement suffix.

If there are $L$ runs with lengths $\ell_i$, the highest power of $t$ in the trace is $L$, with coefficient

$$
B(r)=\prod_i(1+r+\cdots+r^{\ell_i-1}).
$$

Each run can make at most one off-diagonal transition. Taking all $L$ transitions closes the alternating cycle and produces the displayed product. For a supplied formal table $\sum c_{ij}a^{n-i-j}d^iq^j$ with $a=p^2$, put $h=\min\{i+j:c_{ij}\ne0\}$. Then $L=2(n-h)$ and $B=\sum_{i+j=h}c_{ij}(-r)^i(1+r^2)^j$. The polynomials in this last sum have different lowest powers, so the layer cannot cancel identically.

To recover the multiset, multiply $B$ by $(1-r)^L$. In the resulting product $\prod_i(1-r^{\ell_i})$, the first nonconstant coefficient gives minus the multiplicity of the shortest length. Remove those factors by exact division and repeat. The decoder checks the final constant, total length, number of runs and the two odd endpoints.

With $H=L-2$ even interior lengths of multiplicities $m_j$, write $N=H!/\prod m_j!$. When the odd endpoints differ, exactly $N$ candidate orbits realize the inventory. Fix the smaller odd endpoint first. When they agree, reversal identifies interior lists in pairs, giving $(N+N_{\rm pal})/2$ orbits. Here $N_{\rm pal}=(H/2)!/\prod(m_j/2)!$ when all multiplicities are even and zero otherwise. In particular a common interior length guarantees one orbit for any number of runs.

The general inventory inverse streams multiset permutations, evaluates their run transfers at two calibrated integer points, and checks each survivor in the complete formal coefficients. The number of trials can be factorial. An untrusted signed slice can first be inverted exactly. Convert each symmetric monomial pair to a polynomial in $U=x^2+y^2,T=xy$ by the recurrence for $x^{2j}+y^{2j}$. Shift $U=1-p$. A term $p^{2h}T^e$ determines the powers of $d=T^2$ and $\Delta=-4\epsilon T$ uniquely from $i+j=n-h$ and $2i+j=e$. Two binomial shifts undo $\Delta=q-a+2d$. Invalid parity, degree or divisibility rejects the table. The chart conversion takes $O(n^3)$ integer operations and $O(n^2)$ coefficient slots. This verifies the supplied zero-cross-edge slice. [Formal and signed inverses](../experiments/cnf_cubic_pair_runs.py)

On the 34-pair case with constant interior length, inventory recovery and exact checking took **574,376** steps from a supplied signed slice. A baseline granted the same formal chart, using diagonal candidates and exact formal verification, took **14,416,057**. Generating the supplied slice cost both methods a further 13,206,688 steps. On the mixed 19-pair prime control the inventory admitted 2,520 orders and cost 478,474 steps. The diagonal baseline finished in 130,994. Both signs gave the same costs.

## Why inflation cannot create extra orbits

For odd $g=2h+1$, inflating the suffix appends $h$ zeros at its front, $h$ ones at its end, and repeats each original letter $g$ times. In the doubled cyclic word this multiplies **every run length** by $g$. Any complete-profile mate has the same run-length multiset, hence every one of its lengths is divisible by $g$. Division gives a legal marked word because it preserves the two odd endpoint parities.

On the ordinary trace polynomial this operation substitutes $r^g$ for $r$ and $(1+r+\cdots+r^{g-1})t$ for $t$, from the powers of $P,Q$. The substitution is injective over $\mathbb Q[r,t]$. Thus equality after division is equivalent to equality before division. Inflation is a bijection of fibers commuting with reverse complementation. The gcd of the lengths is odd and gives a **unique maximal deflation**, even when a seed itself was inflated. Computing it from a supplied word takes one run scan. Reading it from a supplied formal profile first requires the inventory calculation.

At 2,727 pairs, certifying an inflated 27-pair collision and emitting its complete orbit list took 143,527 metered steps from the supplied word. The uncompressed divisor-fold search exhausted that same cap. Both routes shared the diagonal filter, the numeric rejection and the exact polynomial check for competing words. The archive covers all 94 known collision classes at circumferences 24 and 27 with multiplier three, and selected classes through multiplier 101. [Metered trials](../experiments/results/cnf-cubic-pair-runs/build.json)

## Recovering cyclic order from one signed diagonal

Put $t=(r-1)\tau$ and take the coefficient $J(r)$ of $\tau^2$ in the ordinary cyclic trace. For a run starting at $i$, let $s_{i,j}$ be the sum of its first $j$ cyclic run lengths. Then

$$
J(r)=\tfrac L2(1+r^{2n})+
       \sum_{i=0}^{L-1}\sum_{j=1}^{L-1}(-1)^j r^{s_{i,j}} .
$$

At degree two a path selects one upper and one lower off-diagonal. These give the factors $(r^{\ell_u}-1)(r^{\ell_v}-1)$. The top-state diagonal steps contribute the interval strictly between the lower and upper transition in cyclic order. Expanding the factors gives a positive contribution for that interval and for the interval including both endpoints, and negative contributions when exactly one endpoint is included. This counts every proper interval once with its displayed sign. Empty and full intervals occur $L/2$ times each.

This entire row is already present in the physical diagonal $b_0,\ldots,b_{2n-2}$ at seam $\epsilon$ through the following identity.

$$
J(r)=(1-r)^2\left(n\sum_{j=0}^{n-1} r^{2j}+
                 \frac{1}{4\epsilon}\sum_{j=0}^{2n-2} b_j(-r)^j\right).
$$

For the [diagonal derivative identity](cubic-pair-mark-decoding.md), set the microdeterminant to $-r$. At $\tau=0$, $a=(1-r)^2$ and $\Delta=0$. Differentiation in $\tau^2$ at fixed $d,q$ gives $(1-r)^2(G_a-G_\Delta)$ in the $(a,d,\Delta)$ chart. The equal-microletter power trace gives $G_a=n(1-r^{2n})/(1-r^2)$ and the observed diagonal supplies $G_\Delta$. The implementation takes the second difference of the bracketed coefficients.

Suppose all run lengths are distinct, $2\max\ell_i<3\min\ell_i$, and all unordered sums of two distinct lengths differ. The constant term gives $L$. The smallest positive degree in $J$ gives the minimum length. Below twice that minimum, the only nonconstant terms are negative singleton counts. A decoder can check whether it actually recovered $L$ distinct lengths of total $2n$, then test the range and pair-sum conditions. Under those conditions, the coefficient at $\ell_i+\ell_j$ is one exactly when the two runs are neighbors. Singletons are too short, triples are too long, and another pair cannot have that sum. The resulting graph must be a cycle with its two odd vertices adjacent. Walking it from the marked edge gives the unique orbit. The decoder regenerates all signed interval counts to check the observation before returning. Other inputs fall through to the existing diagonal routes.

There are $O(L^2)$ pair sums and intervals, and their distinct pair-sum degrees already imply $\binom L2\le2n$. Including the input scan and output, the rule takes $O(n)$ arithmetic operations and $O(n)$ integer slots with $O(\log n)$-bit counts and indices. This comparison starts from a supplied diagonal. Full physical chart acquisition has separate costs.

Such families exist for arbitrarily large even $L$. For $0\le j<L$ take lengths $4(C+Kj+j^2)+b_j$, with $K=4L^2$, $C=4KL$ and exactly two flags $b_j=1$. Equality of two pair sums gives equality of the flag sums modulo four, then equality of $i+j$ and $i^2+j^2$ by division with remainder, fixing the unordered pair. The shift $C$ ensures the range condition. With the odd lengths at the marked edge, the $(L-2)!$ interior orderings give distinct complete profiles on $n=O(L^4)$ pairs. The algorithm uses one rule across all these orderings.

In the shorter greedy test construction, 32 runs gave **$30!$ distinct profiles at the same 87,666-pair circumference**. From the 175,331 signed diagonal entries of a shuffled ordering, the decoder recovered its orbit in **3,429,682** steps under a 7,013,280-step cap. The prior skew enumeration received the same diagonal and exhausted that cap. At four runs both methods completed. The larger tests use the independent forward crossing-count calculation on the hidden suffix. Two 24-site acquisitions additionally tested the general formal inverse on shuffled raw blocks, including transposed and inverted encoding, with independent model counts. [Run geometry and fast path](../experiments/cnf_cubic_pair_run_lengths.py) · [Benchmark driver](../experiments/measure_cnf_cubic_pair_runs.py)

## Searching for a third orbit

Use a fine suffix $w$ from a known collision and insert one separator between successive copies. For a coarse suffix $c_1,\ldots,c_{p-1}$ the result is $w\,c_1\,w\cdots c_{p-1}\,w$. Choosing a balanced palindromic coarse sign vector deliberately preserves extra diagonal ambiguity. In the cyclic encoding, the fine vector repeats with period $n$ and the coarse vector occupies the multiples of $n$. The fine vector is supported in Fourier space only at roots with $\omega^n=1$. At those roots the lifted coarse vector vanishes because its total mass is zero. Its reflection symmetry leaves the skew unchanged. Its convolution with the fine symmetric part vanishes, so flipping the coarse sign preserves the observed square. The two fine collision orbits and the independent coarse flip give at least four orbits in one diagonal.

The complete divisor-fold enumeration found **exactly four** diagonal orbits in each of 376 constructions from the 80 collision classes at 24 pairs and the 14 at 27. In every case the run inventory and calibrated traces separated all four, so every resulting complete profile has exactly one orbit. Nesting this construction three levels deep gave **16 distinct complete profiles on one diagonal** at 3,000 and 3,375 pairs for the selected seeds. Each level used the same separator rule and transfer width. [Single-level classifications](../experiments/results/cnf-cubic-pair-runs/interleavings.json) · [Nested classifications](../experiments/results/cnf-cubic-pair-runs/nested.json)

A second search changed all occurrences of selected run lengths together. It tested 8,454 distinct primitive seeds at 43 circumferences from 15 to 84, certifying every orbit in each seed's diagonal. Some complete collisions persisted at 24 pairs. The largest complete fiber encountered was two orbits. Candidate groups that agreed on the inventory and numeric probes were checked in exact homogeneous coefficients. The maximum over unrestricted primitive inputs of growing size remains open. [Deformation bounds and witnesses](../experiments/results/cnf-cubic-pair-runs/deformations.json) · [Search implementation](../experiments/measure_cnf_cubic_pair_interleavings.py)

The [transition-row census and five-copy inverse](cubic-pair-transition-rows.md) classify 1,460 whole primitive inventories and prove when one additional scalar distinguishes the two separators.

## Reproducing the measurements

Run these commands from the repository root with Python 3.

```sh
python3 -m experiments.measure_cnf_cubic_pair_runs /tmp/pair-runs.json
python3 -m experiments.measure_cnf_cubic_pair_interleavings /tmp/pair-interleavings.json
python3 -m experiments.measure_cnf_cubic_pair_interleavings --nested /tmp/pair-nested.json
python3 -m experiments.measure_cnf_cubic_pair_interleavings --deform /tmp/pair-deformations.json
```
