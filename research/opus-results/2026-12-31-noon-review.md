# December 31, 2026 · Noon review · A collective transfer between complete model families

**First implication, refuted.** On a fixed signed structure with a named boundary, identical sets of minimum scores under every attachment do **not** force equal minimal single types, even for the exact [layout order](2026-12-31-morning-review.md#1-exact-criterion-for-preserving-every-layout). The two original CNFs below have 130 and 134 completed types per sign. The sets of minimal types have sizes 28 and 30. Each extra type can be replaced using two choices together, while neither choice works alone. The extra types are genuine members of a complete family specified by ordinary unit pins.

## 1. What the matching criterion determines

Fix the nonunits, private support, boundary $x$ and its sign. Complete each supplied model by adding its units and merging duplicates. A type is a completed record set up to signed private renaming fixing $x$. Preserve original pins, roles and history separately. A layout fixes grouping, record slots and exposures. At every node compare propagation tables under a single signed interface bijection on all partial inputs. Different nodes may use different bijections.

Write $t\to S$ when **every** layout of $t$ under every compatible pinned attachment can be preserved by some placement of some member of $S$. The target type and placement may depend on the layout. Use any fixed leaf cap $L\ge1$, join cap $D\ge2$ and either visibility rule. Attachments share only $x$. By the matching theorem, mark as eligible the private positions true at every occurrence. For every matching from clauses to eligible positions, there must exist a target placement changing only eligible units and avoiding the matched positions.

For a family $S$ in the fixed universe define
$$
 C(S)=\{t:t\to S\},\qquad D(S)=\{t:\exists s\in S,\ s\to\{t\}\}.
$$
Here $D(S)$ denotes a downward closure, distinct from the numerical join cap. $C$ records which layouts the union covers. $D$ records what some single member can cover on its own. Both operations are extensive, monotone and idempotent. For $C$, compose layout replacements, including the private alignment and the node maps. All unions here are over layouts on the fixed structure up to the allowed alignments. For $D$, compose single transfers.

**Lemma.** For any binary score $f$ on the types satisfying
$$
          t\to S\quad\Longrightarrow\quad f(t)\ge\min_{s\in S}f(s)
$$
for nonempty $S$, the set of attained scores on $S$ is determined by $(C(S),D(S))$. Conversely, if two families agree for **every** such abstract score with values in $\{1,2\}$, their two closures are equal.

**Proof.** Adding a member of $C(S)$ cannot lower the least score. Adding a member of $D(S)$ cannot raise the greatest. Each nonempty binary image is determined by these two extremes. For the converse, value 2 can be assigned on a set $E$ and 1 elsewhere exactly when $C(E)=E$. Indeed the only forbidden comparison has a score-one source transferring into entirely score-two targets. Use $C(\varnothing)=\varnothing$. If $t\in C(A)\setminus C(B)$, value 2 on $C(B)$ gives only twos on nonempty $B$, and at least one member of $A$ must score 1 by monotonicity and idempotence. If $t\in D(A)\setminus D(B)$, value 2 on $C(\{t\})$ gives some two on $A$ and none on $B$. Interchange $A,B$ as needed. Empty families are distinguished directly. $\square$

Equivalently, $C(S)\cap D(S)$ is the largest family with the same abstract responses. It contains $S$ and has both the same closures by monotonicity and idempotence. Any equivalent family lies inside it. In particular the maxima in the single-type order remain necessary for this abstract language, since a finite downward closure determines them. The minima need not be necessary.

For a compatible pinned completion $K$, the actual minimum $b_t(K)$ obeys the implication. Transport an optimal source tree and then allow the target to reoptimize. For completed models the range is $\{1,2\}$ by the unit-first construction. Thus equality of closures suffices for **all** real model contexts. Realizing the abstract separating tests, or finding another real test separating the same families, is an additional obligation.

## 2. Two originals on 25 positions

Use four interchangeable arms $i=1,\ldots,4$. Give each two private pairs $Q_i,R_i$ and two private markers $u_i,v_i$. In addition to $x$ this is 24 positions. Write $\bigvee Q_i$ for the disjunction of its two positive literals. Use these 23 nonunits in both originals.

* One global clause $x\vee\bigvee_i\bigvee Q_i$.
* Four arm clauses $\bigvee Q_i\vee\bigvee R_i\vee u_i\vee\neg v_i$.
* Exactly one $u_i$ and exactly one $v_i$ are true. For each column take one positive clause and all six pairwise negative binary clauses.
* Add $\neg u_i\vee\neg v_i$ for every $i$.

Thus one arm has role $U$, one has role $V$ and two are unmarked. Pin the first position of every pair positive. In both originals also pin the second position of $Q_1$ negative and the second position of $R_2$ positive. Leave $x$ free. Call this original $G$. In $F$ additionally pin $u_3,v_3$ negative, so physical arm 3 is unmarked.

All global and arm clauses already have a true private literal. At each sign of $x$ there are six free pair bits, and either 12 or 6 ordered placements of the two markers. This gives 768 assignments for $G$ and 384 for $F$.

**Types.** Let $q_i,r_i$ count true positions in the two pairs. Both counts lie in $\{1,2\}$. Record the two counts on $U$, on $V$ and on each unmarked arm, sorting the last two arms. This key is exact. The unique width-nine clause locates all $Q$ positions other than the fixed hub. The four width-six clauses give the arms. The positions of one occurrence there are the $R$ positions. The markers belong to the positive width-four clauses, so their orientations are fixed, and their signs in the width-six clauses distinguish $u$ from $v$. All permutations of arms and exchanges within each pair are available before marking. Conversely these realize all identifications described by the key. After completion the origin of a unit is outside the observation.

Let $S$ consist of roles with $q=1$ and $H$ of roles with $r=2$, using temporary distinct names for the unmarked arms. A key belongs to $G$ exactly when some **distinct** $i\in S,j\in H$ can be chosen. These go to physical arms 1 and 2. In $F$ at least one chosen arm must also be marked, leaving a blank for physical arm 3. The other positions can be assigned freely. This gives the entire fibres, with $F\subset G$ at the type level. In $G\setminus F$ both marked arms are $(2,1)$. The unordered unmarked pairs of states are
$$
 (11,12),\quad (11,22),\quad (12,12),\quad (12,22)
$$
where $qr$ abbreviates $(q,r)$. There are $4^2\binom{5}{2}=160$ keys before the two physical arm requirements. Of these 134 meet the distinct-choice condition and 130 meet both requirements.

## 3. Why each extra type disappears

Fix any one of the four extra types $t$ and any pinned context.

**Lower comparison.** Either reduce $q_U$ from 2 to 1 or reduce $q_V$ from 2 to 1. Each result belongs to $F$, since the marked arm can now serve as physical arm 1 and a blank with $r=2$ can serve as arm 2. The four possible true units on $Q_U,Q_V$ meet only three clauses, the two arm clauses and the global clause. Every matching leaves one of the four available. Therefore $t\to F$ via these two alternatives and $b_t\ge\min b_F$.

**No single target.** Marker positions have both signs, hence are ineligible. A permitted reversal can only decrease $q,r$. To reach $F$ the change must make one of the marked arms have $q=1$, since neither can increase to $r=2$. In any fixed target type the identity of at least one such marked arm is prescribed. Match both its $Q$ positions to its own clause and the global clause. This blocks every placement of that target. Consequently $t$ reaches **no** member of $F$ singly.

**Upper comparison.** Keep all $q$ and set every $r$ to 2. That type belongs to $F$, using a blank with $q=1$ for arm 1 and a marked arm for arm 2. It reaches $t$ singly. Each $R$ pair occurs in only one clause, so one of its two positions is always available when a reduction to 1 is needed. Thus $b_t\le\max b_F$. Both closures agree by Section 1. Taking unions over compatible completions proves equality under every original model attachment, including boundary flips and incompatible signs.

**Different minimal types.** Take $(11,22)$ on the blanks. There is only one blank with $r=2$. No eligible move can remove it while leaving a member of $G$. Neither marked $q$ can drop in a single-type transfer by the two-edge obstruction above. Of the blanks only the one with $r=2$ could drop $q$ and stay in the positive range, and it too can be protected by two matches. Thus this type is minimal in $G$ and absent in $F$. The same argument for $(11,12)$ is immediate since both blank $q$ counts are already one. The other two extra types can drop one blank $r$ to 1 while retaining distinct witnesses for the arm requirements.

With both marked $q=2$, the source needs a blank with $q=1$ and a marked $r=2$. If it can reach an extra target it also has a blank with $r=2$. Drop that blank $r$ instead. This is a single transfer still inside $F$, so the source was not minimal. Thus precisely two minimal types are added. The [finite check](../../experiments/results/cnf-opus-dec31-noon-review/arms.py) finds 28 versus 30 minimal types, eight common maximal types and 148 members in each of the two closures in the 160-key domain.

## 4. Every size, proof coverage and original coverage

For $n\ge25$ put $k=\lfloor n/25\rfloor$ copies on distinct hubs starting at $x$. Connect consecutive hubs by positive binary clauses and continue the path with $n-25k$ fresh positions. Pin the other hubs and tail true. The named end fixes the path, which is the binary component of $x$ when nonempty. Each hub belongs to its own width-nine clause. All marker binaries lie in separate binary components. The product key is therefore exact. An alignment cannot exchange copies.

At each boundary sign the $2^k$ choices of original have distinct sets of minimal types and one response class. The matching argument works in either direction one copy at a time, keeping the other records fixed. A single transfer between product types exists exactly when each coordinate transfers singly. To see necessity, restrict a matching to any one component and leave the others empty. No path unit can change between the specified types. For sufficiency combine the avoiding choices independently. Thus the minimal sets are Cartesian products too.

| Quantity per sign | Value |
|---|---:|
| Assignments on an original containing $j$ copies of $G$ | $384^{k-j}768^j$ |
| Completed types on it | $130^{k-j}134^j$ |
| Minimal types on it | $28^{k-j}30^j$ |
| Union and common intersection of all type families | $134^k$ and $130^k$ |
| Sum of original/type incidences | $264^k$ |
| Intersection for two choices with $h$ common $G$ positions | $130^{k-h}134^h$ |

The minimal-set union and intersection replace 134 and 130 by 30 and 28. Distinct signs are disjoint at the marked level. Fixing $j$ still gives $\binom{k}{j}$ distinct descriptions at equal assignment counts.

For every finite size, including smaller sizes, [the general count theorem](2026-12-29-dawn-review.md#6-which-partitions-are-complete) tags each accepted proof by verdict and unique minimum. The model range is 1–2 and the addition-only RUP range is 1–3 for binary joins or 1–2 at higher join caps. The tags partition proofs. Existence of a model or a completed refutation covers all original CNFs. Different verdicts never overlap. Projected count classes with the same verdict overlap precisely on originals attaining both counts. Recording the whole nonempty spectrum with the verdict gives a disjoint exhaustive partition. Choosing one proof may discard other counts.

The new theorem concerns model attachments. Addition-only RUP validity under outside premise extension and [retained-unit transfer](2026-12-31-morning-review.md#4-a-refutation-can-mention-the-changed-positions) remain separate. The terminal empty proof line and an empty premise have different roles. Neither the binary endpoint argument nor the model family description establishes preservation of all refutation spectra. Signed structure, actual marks, alignments, wiring, layout choices and the two closures remain variable data. No impossibility for arbitrary parameterized schemes follows.

## 5. Checks and review decisions

Run the following from the root and compare stdout to the [saved outputs](../../experiments/results/cnf-opus-dec31-noon-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-noon-review.arms
python3 -B -m experiments.results.cnf-opus-dec31-noon-review.closure
python3 -B -m experiments.results.cnf-opus-dec31-noon-review.audit
~~~

* The arm check constructs both original CNFs and enumerates all supplied marks at both signs. It checks all 160 keys by two methods. For each matching keep the numbers of protected true units in the eight pairs. The 38,880 resulting matching images summed over source keys agree with the simpler observation that every $R$ can drop to 1 and at most one $Q$ can be protected at 2. Each designated such $Q$ can be protected. Both alignments of the blanks are permitted. The abstract check tests all 64 families on the six-type example at each sign against the 56 binary tests compatible with collective transfer.
* [T31-03](2026-12-31-T31-03-collective.md) and [T31-04](2026-12-31-T31-04-unions.md) reproduced twice. Their finite negative searches concern four private positions. The new markers let the same underlying type use different physical arms for different pin choices. This is how Section 2 avoids the earlier pin obstruction. T31-04 correctly separates equality of layout unions from equality of score sets.
* [T31-01](2026-12-31-T31-01-matching.md) was checked by independently enumerating possible first-meeting images and comparing the aggregated predictions for all 434,848 comparisons. The earlier exact layout and table checks reproduced twice. [T31-02](2026-12-31-T31-02-triangles.md) correctly counts 12 placements on the second triangle step. Only four avoid reversing the old negative unit. The other eight are ineligible. We checked all six directions between the three levels. These independent checks replace the full companion runs for T31-01 and T31-02.
* [S31-03](2026-12-31-S31-03-three.md) and the score example in T31-04 were checked with 127 explicit trees, 231,157 partial inputs and 40 all-grouping exclusions across 17,112 subsets. The 13 local tests at each sign separate every interval for one width-four clause with optional pins, giving 25 nonempty pairs of sign fibres, seven signed types in the union and 173 overlaps among 300 unordered pairs of distinct families. The ten strict tests per sign leave 18 and four interval pairs unresolved respectively. This is a finite test limitation.

**First remaining implication.** For a fixed signed structure, fixed caps and fixed visibility, must equality under all actual pinned attachments imply equality of both closures? Separate loss of the lower observation $C$ from loss of the upper observation $D$. An abstract separating score establishes neither realization by a context nor failure of every alternative context.
