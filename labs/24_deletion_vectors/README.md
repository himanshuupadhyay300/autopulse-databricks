# Lab 24: Deletion vectors (DV)

Notebook: `lab_24_deletion_vectors` | Compute: serverless or carsync_cluster | Time: ~4 min | Week 3 (Delta internals)

## 1. Concept
* **Copy-on-write** (DV off): DELETE / UPDATE / MERGE rewrites every file that holds a matching row, including all the rows that did not change.
* **Merge-on-read** (DV on, `delta.enableDeletionVectors = true`, default on UC managed tables): Delta writes a small bitmap per file (the deletion vector) that marks rows as removed; readers skip those rows. UPDATE = DV for the old rows + a new small file with the changed rows.
* The data files still contain the removed rows until a rewrite: `OPTIMIZE`, auto compaction, or `REORG TABLE t APPLY (PURGE)`. After that, the old files become "removed" in the log and `VACUUM` deletes them after the retention period (lab 03).

## 2. Problem it solves / production symptoms
* Small MERGE / DELETE jobs on big tables that take long and write gigabytes (write amplification).
* GDPR deletes of a few customers forcing a rewrite of most of the table.
* Concurrency conflicts from long rewrites (lab 25).

## 3. Fix in one line
Keep deletion vectors on for tables with frequent row-level changes, and schedule `OPTIMIZE` (or `REORG ... APPLY (PURGE)` + `VACUUM` when data must be physically gone).

## 4. Why it happens (internals) - my run
* Two tables, same 600,000 rows in 16 files of 37,500 rows: `l24_dv` (DV on) and `l24_no_dv` (DV off).
* `DELETE ... WHERE event_id LIKE '00%'` = 2,390 rows (0.4 %), in every file.
  * DV off: removed **16** files, added 1, copied **597,610** rows, wrote **23,554,321** bytes, 2,193 ms.
  * DV on: removed 0 files, added 0, copied 0 rows, **16 deletion vectors**, 0 data bytes, 972 ms.
* `UPDATE ... SET speed_kmph = 0 WHERE event_id LIKE '01%'`: DV on wrote 1 file of 129,690 bytes + 16 DVs; DV off rewrote the table again (595,284 rows copied, 23,558,617 bytes).
* Break: `_metadata.row_index` shows 37,500 rows in each original file but only ~37,180 live: **4,716** rows (2,390 deleted + 2,326 old versions of updated rows) are still physically in the files. VACUUM cannot remove them, because these files are still part of the current table.
* Fix: `REORG TABLE l24_dv APPLY (PURGE)` rewrote 16 files into 16, removed 16 DVs and purged 4,716 rows; hidden rows afterwards: 0. Both tables have identical data.
* Note: the DV-off DELETE wrote 1 file instead of 16 (optimized writes on serverless), so its layout changed too.

## 5. Reproduce
1. Cell 2: build both tables.
2. Cell 3: DELETE on both, compare operation metrics.
3. Cell 4: UPDATE on both.
4. Cell 5 Break it: rows per file vs live rows.
5. Cell 6 Fix: REORG PURGE.

## 6. Measure (serverless, 23 Dec 2026)
| Metric (DELETE 2,390 rows) | DV off | DV on |
| --- | --- | --- |
| files removed / added | 16 / 1 | 0 / 0 |
| rows copied | 597,610 | 0 |
| bytes written | 23,554,321 | 0 (+ 16 small DVs) |
| executionTimeMs | 2,193 | 972 |
| hidden rows before / after PURGE | - | 4,716 / 0 |

## 7. Production checklist
* Keep DVs on (default) for MERGE / DELETE-heavy tables; they need Databricks Runtime 12.2+ (or recent Delta) readers.
* Many DVs slow reads a little (each scan applies the bitmaps): let OPTIMIZE / predictive optimization compact regularly.
* Physical deletion (GDPR): DELETE -> `REORG TABLE ... APPLY (PURGE)` -> `VACUUM` after the retention period; document the timeline.
* Photon and serverless use DVs for DELETE, UPDATE and MERGE.

## 8. Common mistakes
* Thinking DELETE removed the data from storage: with DVs it is still in the files, and without DVs the old files remain until VACUUM.
* Running VACUUM and expecting DV-hidden rows to disappear (need REORG / OPTIMIZE first).
* Turning DVs off to "fix" slow reads instead of compacting.
* Sharing the table with an old external reader that does not support DVs (it fails or, worse, reads deleted rows).

## 9. Interview questions
1. **What is a deletion vector?** A per-file bitmap of removed rows; DELETE / UPDATE / MERGE write it instead of rewriting the file (merge-on-read).
2. **Trade-off?** Much cheaper writes; slightly more work on read until files are compacted.
3. **How do you really delete data for GDPR with DVs?** DELETE, then `REORG TABLE t APPLY (PURGE)` (or OPTIMIZE), then VACUUM after retention.
4. **What does an UPDATE do with DVs?** Marks the old rows in a DV and writes only the new versions of the changed rows to a new file.

## 10. My notes
* My prediction:
* Bytes written DV off vs on (my run):
* My 3-line interview answer:
