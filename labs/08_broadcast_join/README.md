# Lab 08: Broadcast join

Notebook: `lab_08_broadcast_join` | Compute: **carsync_cluster** (classic) | Time: ~8 min | Week 2

## 1. Concept
* **Sort-merge join (SMJ)**: shuffle both sides by the join key, sort, merge. Works for any size; costs two shuffles.
* **Broadcast hash join (BHJ)**: the driver collects the small side, sends a copy to every executor, each task joins its piece of the big side locally. No shuffle of the big side.
* Spark picks BHJ automatically when the small side's estimated size is below `spark.sql.autoBroadcastJoinThreshold` (default 10 MB); AQE can also switch SMJ -> BHJ at runtime using real sizes.

## 2. Problem it solves / production symptoms
* A fact-to-dimension join shows two big `Exchange` nodes and a `SortMergeJoin` in the plan although the dimension is small.
* Typical causes: missing table statistics, a filter or aggregation that makes the estimate unknown, threshold set to -1 by someone, or the small side is just over 10 MB.

## 3. Fix in one line
`fact.join(F.broadcast(dim), "vin")` (SQL `/*+ BROADCAST(dim) */`), or raise the threshold to e.g. `50m` for dimensions up to a few hundred MB; keep AQE on.

## 4. Why it happens (internals)
* Plan with broadcast disabled (my run): `SortMergeJoin`, **3 Exchange** nodes (telematics side, vehicles side, groupBy).
* Plan with the hint: `BroadcastExchange` of vehicles + `BroadcastHashJoin`, **2 Exchange** nodes (broadcast + groupBy); telematics is never shuffled.
* Size on disk: vehicles 0.24 MB, telematics 22.89 MB. In memory data is larger than on disk (decompressed), and the driver must hold the whole broadcast table.
* Hard limits: broadcast table > 8 GB fails; in practice keep it under ~1 GB, and remember driver memory.
* Full outer joins cannot be broadcast; for a left join only the right side can be broadcast.

## 5. Reproduce
1. Cell 2: sizes; the default plan already uses BHJ (vehicles is far below 10 MB).
2. Cell 3: AQE off + threshold -1 -> SMJ.
3. Cell 4: `F.broadcast(veh)` -> BHJ, same answer.
4. Cell 5 Break it: broadcast the 600k-row side instead.

## 6. Measure (my run, carsync_cluster single node)
| Experiment | Before | After |
| --- | --- | --- |
| SMJ vs BHJ (AQE off) | 1.44 s / 1.96 s, 3 Exchange | 1.31 s / 0.99 s, 2 Exchange |
| Broadcast big side vs small side | 3.20 s / 3.00 s | 1.30 s / 1.57 s |

(two runs; timings on a small single-node cluster vary by +/-0.5 s, the plan shapes do not)

The SMJ vs BHJ gap is small on one node with 24 MB (the shuffle stays on local disk). On a multi-node cluster with a 500 GB fact table the shuffle of the fact side is the dominant cost and BHJ often cuts minutes.

## 7. Production checklist
* Plan / Query Profile of every fact-dimension join: expect `BroadcastHashJoin` when the dimension is small.
* Keep statistics fresh (`ANALYZE TABLE ... COMPUTE STATISTICS`, predictive optimization) so the size estimate is right.
* Use hints for known-small dimensions in critical jobs; do not set the threshold globally above what the driver can hold.
* Watch for `BroadcastExchange` timeouts (`spark.sql.broadcastTimeout`, default 300 s) on slow dimension queries.

## 8. Common mistakes
* Broadcasting the big side (cell 5) or a dimension that grows over time without a size check.
* Setting `autoBroadcastJoinThreshold = -1` to "fix" an error and forgetting it.
* Expecting a broadcast for a full outer join.

## 9. Interview questions
1. **When does Spark use a broadcast join?** When one side's estimated size is under `autoBroadcastJoinThreshold` (10 MB default), when hinted, or when AQE sees at runtime that a shuffled side is small; join type must allow it.
2. **Broadcast vs sort-merge join trade-offs?** BHJ avoids shuffling the big side but the small side must fit in driver and executor memory; SMJ scales to any size but shuffles and sorts both sides.
3. **A join is slow and you see SortMergeJoin with a 5 MB dimension. Why and what do you do?** Statistics missing or the estimate is inflated by a subquery; add a broadcast hint, compute statistics, keep AQE on.

## 10. My notes
* My prediction:
* Join types and Exchange counts (my run):
* BroadcastExchange data size in the Spark UI:
* My 3-line interview answer:
