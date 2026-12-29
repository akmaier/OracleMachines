# December 29, 2026 at 04:00 Berlin · Same supports, different substitution behavior

**First failed implication.** The [midnight argument](2026-12-29-midnight-review.md) needed as many distinct leaf tables as widths. [M29-02](2026-12-29-M29-02-packing.md) can pair a geometric layer with two copies of the next. That refutes the arithmetic step for three records. It leaves open whether some other construction survives *every* grouping.

**Result.** For any fixed finite leaf and fan-in caps, a finite label still fails even given the entire unsigned clause incidence structure and every joint count of signs of any fixed order. In contrast the exact sets of counts on uncombined originals have a short, exhaustive list. In particular one SAT original can have two models with different minimum counts at **every** cap pair. Sections 1–3 give the common argument, section 4 the mixed example and section 5 the substitution theorem. All examples have explicit models. No discovery or efficiency claim is involved.

## 1. Observation and claims

Use the [noon definitions](2026-12-28-noon-review.md) and [evening definitions](2026-12-28-evening-review.md). Fix integers $L\ge1,D\ge2$. A completed SAT record set adds the model units to the normalized original and merges duplicates. For an accepted addition-only RUP refutation over the original variables, use the normalized premises and derived records before the first empty proof line. Retain an empty premise. Preserve the marked original, roles and history separately.

Partition records into leaves of sizes 1 through $L$. A join has two through $D$ children. Each node exposes a subset of its support containing every variable shared with an exterior record. Strict visibility also requires each exposed parent variable to be visible in a child. A table returns conflict or the newly forced exposed literals under unit propagation on the underlying records for each partial assignment of the exposed variables. Identify tables up to one signed bijection. Let $b$ minimize, over trees and exposures, the largest number of distinct tables at any one arity. The empty model record set has the one empty table. Let $S(F)$ collect the $b$ values of **all** accepted completions of the given verdict. Model completions always have $b\le2$. Join fully exposed units first and then attach each remaining clause as a singleton. Only the fully forced and single-clause types occur at each positive arity.

For substitution identify just the named $x_1$ and keep private variables fresh. Allow complete regrouping after merging the records. The test contexts $U_q$ consist of the unit $x_1$ and $q$ private positive units. All conclusions hold for both exposure rules. The lower bounds allow local exposure. The upper constructions obey strict visibility.

## 2. Why packing cannot vacate an intermediate arity

Write $X_j=\{x_1,\ldots,x_j\}$, $X=X_n$, $t=x_n$, $r=\lceil\log_2 n\rceil$. Use $m\ge\max(L,3,2r)$, $n\ge3r+1$, $m+2<n$, $2^{m-1}\ge C=4Ln$. Completions have one unit on each of $X$ and $q<n$ isolated private unit variables. Apart from one possible negative core unit specified below, all units are positive. All nonunits contain positive $x_1$.

* At each width $m<j<n$ include exactly $C$ records. One is $E_j=(x_1\vee\neg x_2\vee\cdots\vee\neg x_j)$. The other $C-1$ have common support $S_j$ containing $x_1,t$, both positive. Choose distinct signs on the other positions, possible since $2^{j-2}\ge C$. Use the same choices throughout.
* At width $n$ take $B=8L^2n^2$ distinct records, including $A=E_n$. The others change negatives in $A$ to positives. The choices appear below.
* There are no other records. In particular there are no widths between 2 and $m$.

**Antichain of supports.** Reserve $x_1,t$, then $r-1$ markers $z_i$ and $r$ disjoint pairs, all distinct. For $j\le n-r$ include both reserved variables, all markers and one from each pair according to the $r$ bits of $j$. Complete to size $j$ from the $n-3r-1$ unused coordinates. The initial size is $2r+1$. For $j=n-i$, $1\le i<r$, omit just $z_i$ and $i-1$ coordinates from the pairs. Different low widths differ on a pair. A higher width in the last range omits a marker present at every smaller width. Hence no $S_j$ contains another. The chain clause $E_j$ omits $t$ and is distinct from the ordinary records.

**Occupancy lemma.** Assume one table per arity. Call a leaf clean if it has no unit and none of the intermediate $E_j$. For each intermediate width at least one ordinary record is in a clean leaf. At most $(L-1)(n+q+n-1-m)<C-1$ ordinary records can share leaves with the exceptions. Every clean leaf exposes its entire support because its units are outside.

First, there is a leaf of full records alone. Otherwise $B\le(L-1)((n-1-m)C+n+q)$, contrary to its choice. This separate inequality is essential. A single clean leaf containing a full record could still contain a shorter one.

For a fully exposed clean leaf the shortest width is one plus the least number of assigned positions giving a conflict or a new force. Below this size nothing can start. At this size falsify all but one literal of a shortest clause. This quantity is invariant under signed renaming. Descend from arity $n$ through $m+1$. If an ordinary width-$j$ record in a clean leaf shares it with any different width, their union has arity strictly above $j$ by incomparability or the presence of a full record. At that higher arity the established table has shortest width equal to the arity, a contradiction. Thus every arity $j$ in this interval carries a table of records of width $j$ on one support. It forces nothing on empty input and conflicts on between one and $L$ total inputs. Each distinct record excludes exactly one point.

## 3. A common lower bound and the end of the upper construction

Use the following $q+1$ intervals
$$a_1=m+1,\qquad h_i=D(a_i-1),\qquad a_{i+1}=h_i+q+2.$$
Assume $h_{q+1}\le n/2$. Weight nodes by their number $w$ of core unit records. Follow a child of greatest weight. The last node of weight at least $a_i$ on this path is internal since $L\le m$. All its children have smaller weight than $a_i$, so $a_i\le w\le h_i$. Write $W$ for its set of core unit variables.

At this node on empty input only units and possibly $x_1$ can be forced. Indeed, $x_1,t$ have positive units when present. An ordinary intermediate record is satisfied or has at least these two positions open. A chain clause can only force $x_1$ since $x_1$ never becomes false. A full record has at least $n-w\ge2$ open positions until $x_1$ is forced, after which all nonunits are satisfied. This argument also applies with the negative unit of section 4.

If some full record is outside, every member of $W$ is visible. If all full records are inside, the $n-w$ other core units are outside, so $X\setminus W$ is visible. Either way arity is at least $m+1$.

* **Arity at most $n$.** The occupancy lemma forbids exposing any unit in this node. All full records must therefore be inside and the exposed set is exactly $X\setminus W$. If $x_1$ is hidden, its positive unit satisfies all nonunits, giving zero conflicts. If visible, it suffices to exhibit **more than $L$** distinct total exposed assignments extending the hidden unit values that falsify full records. Each gives a conflict. Sections 4 and 5 supply the assignments.
* **Arity above $n$.** At most $n-w$ visible variables can be unforced, so the number forced on empty input lies between $w+1$ and $w+q+1$. The intervals of possible counts for the selected nodes are disjoint by the recurrence. Equal arities would therefore require different tables. There are only $q$ arities above $n$ and $q+1$ selected nodes.

With the indicated conflicts this contradicts $b=1$ for every grouping.

**Common end of a one-table construction.** In both upper examples all units are positive. Suppose a node exposes all of $X$ and one remaining private variable, holds all units on the suffix $H=X\setminus X_e$ and the private units, and contains $A$, its other full variants and all ordinary intermediate records. All records apart from $A$ and the units are satisfied by suffix units. Add $E_j$ for $e<j<n$ singly at the unchanged interface. Every such clause and $A$ reduce to $E_e$ under those units. An input contradicting a unit conflicts and otherwise the residual clause is the same on every partial input. These joins preserve the table.

Attach $E_e$ and expose just $X_e$. The table is exactly that of its singleton leaf. For $j=e,\ldots,m+2$, attach the unit on $x_j$ and drop that variable, obtaining $E_{j-1}$ on $X_{j-1}$. Attach the actual $E_{j-1}$ at that same interface. Its duplicate residual changes nothing. At $m+1$ join the fully exposed block of $m$ units on $x_2,\ldots,x_{m+1}$ and expose just $x_1$, now forced. Join its unit at the empty root. Build every unit block by fully exposed binary chains. Thus arities 1 through $m$ use only fully forced tables and $m+1$ through $n$ only single-clause tables. A dropped variable never returns and no exterior occurrence has been hidden.

## 4. A mixed spectrum at every cap pair

Take $q=1$, $c=x_{n-1}$, $H=\{c,t\}$, $e=n-2$. Omit only the unit of $c$ from the original. Every full variant other than $A$ changes $c$ to positive. Include the change of $c$ alone and the changes of $c$ with each single $z\in X\setminus\{x_1,c\}$. Fill the remaining slots with distinct changes including $c$. Require
$$n\le B\le 1+2^{n-2},\qquad n/2\ge D^2m+2D,\qquad n/2-1>L.$$
For fixed caps these and section 2 hold for sufficiently large $m$ with $n=2(D^2m+2D)$. The positive $x_1$ satisfies all nonunits. Exactly the two values of $c$ give models.

**False $c$.** The second upper endpoint is $D^2m+2D$. When $x_1$ is visible in the lower argument, set $x_1=c=0$ and all other core variables true, optionally changing one visible $z\ne x_1,c$ to false. These assignments respect $W$ even if $c$ is hidden. At least $n-w-1>L$ distinct exposed inputs falsify the specified variants. Hence $b=2$.

**True $c$.** Join $A$ with a fully exposed block of the three units on $c,t$ and the private variable. Keep arity $n+1$ while attaching every other full clause and ordinary intermediate clause singly. Each is satisfied by $c$ or $t$. Contradictions to units conflict and otherwise these additions have no effect on the table. Use section 3 to finish. Thus $b=1$ even with binary joins and singleton leaves.

This proves $S=\{1,2\}$. For $L=D=3$ take $m=18,n=336$, plus the private variable. The two weight intervals are $[19,54]$ and $[57,168]$. There are 317 incomparable supports and 9,406,656 nonunit records. This is a counting construction, with no minimality claim.

## 5. Infinite index with incidence and bounded sign statistics supplied

**Theorem.** Fix any positive integer $s$ as well as $L,D$. For every $k$ there are $k$ fragments with a single named interface coordinate, the same unique all-true model, projection $x_1=1$, spectrum $\{2\}$, identical unsigned supports with multiplicities and identical counts of every sign pattern on up to $s$ named coordinates, even counted separately by support and total number of positive literals. Yet for each pair a context $U_q$ distinguishes the glued spectra. No finite extra label together with these data can determine the observation for all contexts.

Here the counts are histograms over clauses, without a common clause identifier linking different sign queries. Providing the sign of each occurrence by clause identifier would give the entire signed object.

**Parameters.** Put $d=s+1$, $R_1=dD$ and $R_{i+1}=2dD^{2R_i+1}$ up to $R_k$. Take $n=(R_k+2)m$ for a common sufficiently large multiple $m$ of $d$. Let $H_i$ be the final $u_i=R_i m$ core variables. Set $e_i=n-u_i$. Every fragment has all positive units and exactly the same intermediate clauses of section 2. They differ only in which negatives change sign in the variants of $A$.

**Changing signs without changing the counts.** Every fragment includes the unchanged $A$ and all singleton changes from $H_1$. Partition $H_k\setminus H_1$ into $g=(u_k-u_1)/d$ consecutive blocks of $d$ positions respecting every suffix boundary. Pair the positions in each block with the positions of a distinct $d$-subset of $H_1$. Different blocks may reuse individual low positions. Choose $m$ large enough that
$$
{u_1\choose d}\ge g,\qquad
0\le B-1-u_1-g2^{d-1}\le 2^{u_1}-\sum_{j=0}^d {u_1\choose j}.
$$
This is possible since $g$ grows linearly in $m$, $d\ge2$ is fixed, $B$ is quadratic and the supply on the right is exponential.

From each block include one change set per choice of one endpoint of every pair with the following parity. If the block lies inside $H_i$, use the parity of the choice of *all block endpoints*, counting selected block endpoints. Otherwise use the opposite parity. Thus there are $2^{d-1}$ clauses per block. No change set repeats. A choice using a block endpoint identifies its block, and all-low choices use distinct subsets. Fill the remaining slots identically with distinct subsets of $H_1$ of size greater than $d$.

* On any $s$ positions at least one pair in a block is untouched. Switching that choice matches the two parity classes and preserves all inspected signs. Each change set of the block has size $d$. Thus the stated counts agree, including counts conditioned on the number of positive literals.
* Every nonempty change touches $H_i$. Outside that suffix the all-block choice is absent. Inside it, every block itself occurs as a change set. Together with the singletons in $H_1$ this gives $u_1+(u_i-u_1)/d$ pairwise disjoint nonempty changes.

**Lower response.** Whenever $h_{q+1}\le u_i/d$, apply section 3. If $x_1$ is visible, the anchor excludes the assignment with just $x_1$ false. Each disjoint change avoiding $W$ excludes a different input, obtained by setting those additional variables false. The count is at least
$$
1+u_1+(u_i-u_1)/d-w\ \ge\ 1+u_1(1-1/d)>L.
$$
This proves $b=2$. In particular $q=0$ suffices for every unglued fragment since $h_1=Dm$.

**Upper response.** For fragment $i$ attach $q=2R_i$ private units via $U_q$. Start with $A$ and successively join $R_i$ fully exposed pairs of private units. The arities above $n$ are $n+2,n+4,\ldots,n+2R_i$. Divide $H_i$ into $R_i$ blocks of $m$ units with $t$ in the first. Attach the first and hide one private variable. Attach the rest one block at a time and hide two more private variables each time. Retain all of $X$. This uses the disjoint arities $n+2R_i-1,n+2R_i-3,\ldots,n+1$.

After the first block attach all ordinary intermediate clauses singly. After each block attach singly all still unused full variants having a changed positive literal in the block. Each of these additions is satisfied by a retained unit, so the table at that arity stays constant for all partial inputs. Every variant is included by the last block. Finish as in section 3 with $e=e_i$. This gives $b=1$.

**Simultaneous separation.** For $i<j$, the same $q=2R_i$ gives
$$
h_{q+1}\le D^{q+1}\left(m+\frac{q+1}{D-1}\right)
\le 2D^{q+1}m\le u_j/d
$$
by taking $m\ge 2R_i+1$ for each $i<k$. The first inequality sums the recurrence. All glued models are unique. Hence the smaller index gives $\{1\}$, the larger $\{2\}$. An arbitrary label alphabet of size less than $k$ collides within the common data and must give a wrong answer to this shared context. This argument allows the assignment of labels to depend on the common size and permits all regroupings.

For example, $L=3,D=2,s=1,m=256$, $R_1=4,R_2=2048$ give $n=524800$. Eight private units separate the pair. The sign switch then replaces two crossed pairs by two parallel pairs. Individual signed degrees agree. The large counts are checked symbolically.

## 6. Which partitions are complete?

Tag every class by verdict. The lists below are exact over all finite originals for **each** fixed pair of caps, under either visibility rule. They cover every size. Individual sizes can realize fewer classes.

| Verdict and joins | Possible individual minima | Exact spectra attained across originals |
|---|---|---|
| SAT, any | 1, 2 | {1}, {2}, {1,2} |
| UNSAT, binary | 1, 2, 3 | {1}, {2}, {1,2}, {2,3}, {1,2,3} |
| UNSAT, ternary or larger allowed | 1, 2 | {1}, {2}, {1,2} |

For SAT use a single unit, section 5 unglued and section 4. For binary UNSAT use [the five-spectrum proof](2026-12-28-evening-review.md). For $D\ge3$ use the [per-prefix two-table proof](2026-12-28-noon-review.md). Here are all three attainments in this last case.

1. Opposite units on one variable have no other normalized nonempty record available. Fully exposed leaves and the empty conflicting root give one.
2. Take all full clauses on $n$ variables and both signs of every unit as premises. For sufficiently large $n$, no grouping can give one, even with arbitrary additional records. At the lowest common ancestor of leaves holding full records, some child holds at least $2^n/D$ full records with another full record outside. Its arity is $n$, and it conflicts on at least fraction $1/D$ of total inputs. Each leaf holding a full record also exposes all $n$ variables. If one table suffices, each such leaf must contain a record of width at most $\lfloor\log_2(DL)\rfloor$, by the union bound on the excluded fractions $2^{-j}$. There are only polynomially many distinct short records for fixed caps, against at least $2^n/L$ such leaves. Hence the spectrum is $\{2\}$.
3. Start with opposite units on $x_1$ and one positive unit per remaining variable. Join the opposite pair first at empty exposure and then the other unit leaves with empty joins. This gives one. All full clauses can also be added after conflict and before the empty line. The same counting argument forces two for that prefix.

Every accepted completion has exactly one minimum, so the corresponding classes are disjoint and exhaustive. Existence of a completion covers originals by model existence and refutation completeness. Their projected classes overlap exactly as the spectra indicate. The verdict and full spectrum partition originals disjointly. This partitions by an observable and discards order, history and other proof information. A common dictionary across witnesses has different quantifiers.

**Remaining gap.** Which private data suffice for substitution without retaining the whole signed object? The theorem excludes every fixed order of the specified counts plus any finite label. It cannot exclude arbitrary variable data. Keeping the signed marked object suffices. For the SAT spectrum one may also keep, per boundary assignment, the set of completed record sets modulo private signed renaming fixing the boundary. Compatible completions glue and every glued completion restricts to compatible ones. Renamings transport the entire tree and every exposure. Multiplicities are irrelevant for this set observation. This upper description can grow without bound. Whether it is necessary up to further identifications is open. None of the counts asserts an efficiency bound.

## 7. Review and reproducibility

Reviewed the eight M29 submissions through `35aa07951`. Replayed M29-01–05, 07 and 08 to byte-identical JSON. For 06 replayed the full 68 by 68 core and 12 of the 708 extra contexts (every 59th starting at index zero). The core gives 16 behaviors and 26 completion families. The six classes containing several families stayed unsplit on the sample. This leaves their all-context status open.

* 01–03 distinguish three-record leaf identification from the failed arithmetic packing implication. The midnight argument for one and two records stands.
* 04 gives a genuine pair. Its singleton leaf claim must allow isolated units a choice of exposure. Section 5 settles its unbounded question.
* 05 supports the earlier full-cube result. The counting argument in section 6 only needs a sufficiently large cube at fixed caps.
* 07 proves the private-variable sufficient condition. Retain its hypothesis on **both** variables of every binary clause. Section 4 goes beyond that subclass.
* 08 verifies separate losses on proofs and originals. Padding consists of **nonempty** records before the first empty proof line. Allowing that line inside a padding set would change the prefix convention.

Run `python3 -B -m experiments.results.cnf-opus-dec29-dawn-review.antichain` from the repository root. [Independent checks](../../experiments/results/cnf-opus-dec29-dawn-review/antichain.py) and [output](../../experiments/results/cnf-opus-dec29-dawn-review/counts.json) cover 30 cap pairs, the concrete mixed supports, capacity and arity calculations, parity switches of orders 1 through 6, a three-family projection check, and small exact tables including all 6,561 partial inputs at the repeated high interface. Two runs agreed byte for byte. The examples with large multiplicities use integer counts. The universal claims rely on the proofs above.
