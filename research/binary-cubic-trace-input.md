# A single binary monomial can occupy every cubic trace orbit

In the width-785 field chart we reconstructed the ordinary Boolean monomial $x_{17}x_{241}x_{689}$, specified by three polynomial-basis bit positions. All **102,312** cubic trace orbits had nonzero coefficients. So did 392 quadratic orbits and the linear orbit. Restoring those lower degrees was necessary to recover the original Boolean function. The saved witness uses the same fixed 143 named marks as the preceding experiments. [Measurement ledger](../experiments/results/cnf-palette-binary-trace/build.json) · [Packed coordinate witness and factor receipts](../experiments/results/cnf-palette-binary-trace/width-785.zip)

## A compact rule and a lower bound for explicit expansion

Let $K=\mathbb F_2[u]$ be a field of degree $s\ge4$ with the polynomial basis $1,u,\ldots,u^{s-1}$. Write $x_i(t)$ for bit $i$ of $t$. If $3$ does not divide $s$, the single ordinary monomial $x_{s-3}x_{s-2}x_{s-1}$ has a nonzero coefficient on **every** cubic trace orbit. There are $\binom{s}{3}/s=(s-1)(s-2)/6$ such orbits. This holds for every irreducible polynomial defining the basis.

To see why, let $d_i$ be the trace dual of bit $i$, so $x_i(t)=\operatorname{Tr}(d_it)$. For any product of three functionals with duals $d,e,f$, consider a full-period cubic orbit represented by exponents $(0,a,b)$. Put $F(v)=v^2$. Expanding the three absolute traces gives six ways to assign those three distinct exponents to the three factors. The sum of their coefficients is the determinant

$$
\det\begin{pmatrix}
d & e & f \\
F^a(d) & F^a(e) & F^a(f) \\
F^b(d) & F^b(e) & F^b(f)
\end{pmatrix}.
$$

Repeated exponents carry to lower degrees. Each full-period orbit contributes exactly once to the chosen exponent in the expansion of its canonical trace term. The determinant therefore gives its canonical coefficient. For a supplied triple this is a random-access rule costing nine field multiplications per requested cubic coefficient once the three duals and the coordinate maps are available. Each query also rotates and converts normal-coordinate words and converts its result back. The words are $s$ bits wide, so bit cost grows with width. It works for arbitrary binary-linear functionals. An orbit of period $s/3$ needs a different coefficient convention and the query routine rejects it.

Now take $g=d_{s-1}$. Multiplication by $u$ shifts the polynomial-basis bits and folds the highest bit according to the modulus. The top bit of $ut$ is $x_{s-2}(t)$ plus a multiple of $x_{s-1}(t)$. The top bit of $u^2t$ is $x_{s-3}(t)$ plus a combination of the top two bits. Thus $g,gu,gu^2$ and the three top-coordinate duals differ by an invertible binary change of columns. Its determinant is one. Factoring $g,F^a(g),F^b(g)$ out of the three rows leaves a Vandermonde determinant on $u,F^a(u),F^b(u)$. These three conjugates are distinct because $u$ has degree $s$. Every factor is nonzero. A triple of positions can have a nontrivial rotational stabilizer only when its three points are equally spaced, which requires $3\mid s$. This proves the claimed support count.

A format that lists every nonzero cubic orbit must emit quadratically many records for this input family. A fixed-width coefficient array writes $s$ bits per record. The three source indices and a uniform query rule suffice for the same family when the chart is shared. The bound concerns materializing the explicit representation. For the original Boolean function a label can be evaluated directly by testing the three bits. We checked the full support at widths 5, 7, 11, 17, 31, 82, 191 and 785, and checked Vandermonde values independently in polynomial coordinates. [Converter and coefficient query](../experiments/cnf_palette_binary_trace.py) · [Density controls](../experiments/measure_cnf_palette_binary_trace.py)

## Conversion in a supplied binary field chart

The input supplies a multiplication law in physical coordinates and a full normal generator. The converter constructs the normal basis, checks its rank and Frobenius period, and inverts its binary trace pairing. Absolute trace is parity in normal coordinates. Simultaneous squaring preserves the pairing, so one row of field products and its rotations suffice to obtain the whole pairing. Solving against a physical bit mask gives its dual. A complete basis check at width 785 tested the three recovered functionals in polynomial coordinates, for a total of 2,355 checks.

To materialize the entire function, the converter multiplies trace functionals using
$\operatorname{Tr}(A)\operatorname{Tr}(B)=\sum_{p=0}^{s-1}\operatorname{Tr}(A F^p(B))$.
It carries repeated powers using $X_i^2=X_{i+1\bmod s}$ and combines simultaneous rotations with the corresponding rotation of the coefficient. It applies the same rule for each term of an XOR of square-free binary ANF monomials through degree three. The earlier border solver then receives just the cubic coefficients. Its selector receives the original quadratic correction as well as its own lift correction. A linear term $\operatorname{Tr}(ct)$ is represented by $\operatorname{Tr}(c^2t^2)$ in selector slot zero, and a binary constant is returned separately. [Batch solver](../experiments/cnf_palette_subfield_witness.py) · [Tests on mixed degrees and hidden coordinates](../solver/test_cnf_palette_binary_trace.py)

On the scattered-coordinate width-785 input, both full expansion routes received the same mask, multiplication law and normal generator, used the same two multiplier tables, and produced identical coefficients at every degree. The direct baseline carries every intermediate pair into the third multiplication. Merging conjugate pair terms first cuts nearly half of that work.

| Width-785 conversion work | Direct expansion | Merge pairs first |
|---|---:|---:|
| Intermediate trace terms for the pair | 785 | 393 |
| Coefficient multiplications by table | 617,010 | 309,290 |
| Eight-bit table lookups | 61,083,990 | 30,619,710 |
| Physical field products to build the two tables | 1,570 | 1,570 |

Common converter preparation uses another 1,570 field products to construct and check the normal basis and pairing, with binary elimination in addition. Before this timed step, the field loader verifies the archived modulus with 785 squarings and 392 polynomial gcds, checks the supplied normal generator and reconstructs its physical basis. The isolated process peaks include this loader. Each multiplier table has 25,090 entries. A byte-aligned payload for the 102,705 nonzero trace coefficients takes 10,167,795 bytes before keys and containers. By contrast, 64 individual cubic queries on the same input used 576 field multiplications and reproduced the corresponding entries. They do not produce the low-degree terms or solve the border. With the same 256 MiB budget and a fresh interpreter per route, direct conversion took 8.46 seconds and peaked at 99.3 MiB. Merging pairs took 4.24 seconds and peaked at 99.3 MiB. The cached native inversion with CRT took 233.46 seconds using six workers. Physical lifting and checking took another 14.65 seconds. [Timings and memory](../experiments/results/cnf-palette-binary-trace/timings.json)

## Certification and scope

The cached inverse on this converted target used 451,064 nonbinary border applications and 218,276,837,693 native tape-term visits. Each factor solution was multiplied back against the original equations. The lift and the free selector were expanded and matched to the complete converted polynomial, including the linear and quadratic terms. Omitting the input's lower-degree terms failed this identity. The trace expansion and the duals' values on the original basis give an identity for all field inputs. The independent physical evaluator also checked 11 original binary labels, including the minimal satisfying label and each of its three one-bit deletions. The 10,051,470-byte packed exterior witness can be replayed without another border solve. Aggregate peak memory for the parallel border workers remains unmeasured.

At small widths the regression checks every binary label after an invertible change of coordinates. At width seven it also compares every cubic input monomial against the existing alternating-tensor implementation. These experiments supply the field operations and generator. They establish the cost of representing a Boolean function in that chart. Deciding satisfiability after an arbitrary CNF is supplied remains a separate problem, including the cost of discovering an appropriate chart. The next recognition question is whether a factored cubic description can be recovered when only its dense coefficients are supplied, with the cost of checking all the remaining coefficients charged explicitly.

Rebuild and replay with the same deterministic ledger.

```sh
python3 -m experiments.measure_cnf_palette_binary_trace /tmp/binary-trace.json /tmp/binary-witness.zip --workers 6 --timings /tmp/binary-trace-times.json
python3 -m experiments.measure_cnf_palette_binary_trace /tmp/binary-replay.json experiments/results/cnf-palette-binary-trace/width-785.zip --replay
python3 -m unittest solver.test_cnf_palette_binary_trace
```
