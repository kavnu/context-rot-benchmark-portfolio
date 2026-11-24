# Results: five context strategies on Claude Haiku 5.5


RAG settings chosen by the retrieval grid (H and L questions, retrieval only): `{"k": 1, "chunking": 1200, "method": "bm25", "rerank": false}`, Hit@k 1.0.

Calibration: 2.602 characters per token.

## 1. Head to head at 48k tokens

TP right answer · FN said NOT_FOUND although the answer was there · TN correctly said NOT_FOUND · FP_wrong gave a wrong value although the answer was there · FP_halluc answered a question that has no answer. false_positive_rate = FP_halluc / (FP_halluc + TN) · wrong_answer_rate = FP_wrong / answerable · contradiction_error_rate = share of C questions answered with the OUTDATED value · near_miss_error_rate = share of N questions answered with the look-alike sibling's value · retention = TP / answerable, with its 95% confidence interval (retention_lo to retention_hi).
full_* (no cache) rows use only the first 20 questions: they send the same prompt as cached_*, so they are there to measure the cost and latency of an uncached call.

| exp_id | n | retention | retention_lo | retention_hi | TP | FP_wrong | FP_halluc | FN | TN | precision | recall | f1 | false_positive_rate | wrong_answer_rate | contradiction_error_rate | near_miss_error_rate | p50_s | p95_s | cache_hit_rate | prompt_tokens | cost_per_query_usd | cost_per_correct_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| closed_book | 85 | 0.0 | 0.0 | 0.052 | 0 | 5 | 0 | 65 | 15 | 0.0 | 0.0 | nan | 0.0 | 0.0714 | 0.0 | 0.0 | 0.677 | 0.9594 | 0.0 | 162.8235 | 0.0 | nan |
| full_48k | 20 | 0.8824 | 0.6566 | 0.9671 | 15 | 0 | 0 | 2 | 3 | 1 | 0.8824 | 0.9375 | 0.0 | 0.0 | 0.0 | 0.0 | 0.8755 | 1.9598 | 0.0 | 47197.95 | 0.0047 | 0.0063 |
| cached_48k | 85 | 0.9143 | 0.8253 | 0.9601 | 64 | 0 | 1 | 6 | 14 | 0.9846 | 0.9143 | 0.9481 | 0.0667 | 0.0 | 0.0 | 0.0 | 0.911 | 1.6914 | 0.9765 | 47198.8235 | 0.0006 | 0.0008 |
| rag_48k | 85 | 0.9 | 0.8077 | 0.9507 | 63 | 4 | 1 | 3 | 14 | 0.9265 | 0.9545 | 0.9403 | 0.0667 | 0.0571 | 0.1 | 0.1 | 0.651 | 1.0882 | 0.0 | 660.8471 | 0.0001 | 0.0001 |
| compressed10_48k | 85 | 0.4286 | 0.3194 | 0.5452 | 30 | 0 | 0 | 40 | 15 | 1 | 0.4286 | 0.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.785 | 2.509 | 0.0 | 8511.8235 | 0.0009 | 0.0024 |
| compressed50_48k | 85 | 0.8143 | 0.7077 | 0.8881 | 57 | 0 | 0 | 13 | 15 | 1 | 0.8143 | 0.8976 | 0.0 | 0.0 | 0.0 | 0.0 | 0.84 | 1.5158 | 0.0 | 20347.8235 | 0.002 | 0.003 |
| hybrid_48k | 85 | 1 | 0.948 | 1 | 70 | 0 | 1 | 0 | 14 | 0.9859 | 1 | 0.9929 | 0.0667 | 0.0 | 0.0 | 0.0 | 0.68 | 1.7644 | 0.2235 | 12324.4706 | 0.0003 | 0.0004 |


## 1b. Are the differences real? (exact McNemar test on the same questions; p < 0.05 = unlikely to be luck)

Compares which questions each side got right (TP or TN). Questions both got right or both got wrong carry no information.

| comparison | only_first_right | only_second_right | p_value | verdict |
|---|---|---|---|---|
| closed_book vs cached_48k | 1 | 64 | 0.0 | real difference |
| rag_48k vs cached_48k | 7 | 8 | 1 | could be luck |
| compressed10_48k vs cached_48k | 1 | 34 | 0.0 | real difference |
| compressed50_48k vs cached_48k | 4 | 10 | 0.18 | could be luck |
| hybrid_48k vs cached_48k | 7 | 1 | 0.07 | could be luck |
| rag_16k vs cached_16k | 3 | 6 | 0.508 | could be luck |
| hybrid_16k vs cached_16k | 3 | 1 | 0.625 | could be luck |
| rag_96k vs cached_96k | 12 | 6 | 0.238 | could be luck |
| hybrid_96k vs cached_96k | 12 | 4 | 0.077 | could be luck |
| cached_96k vs cached_16k (does more context hurt?) | 1 | 10 | 0.012 | real difference |


## 2. Scale: each strategy at each context size


### correct share of answerable questions

| family | 16k | 48k | 96k |
|---|---|---|---|
| 2 prompt caching | 0.9571 | 0.9143 | 0.8429 |
| 3 RAG | 0.9143 | 0.9 | 0.9143 |
| 5 hybrid | 1 | 1 | 0.9571 |


### F1

| family | 16k | 48k | 96k |
|---|---|---|---|
| 2 prompt caching | 0.9781 | 0.9481 | 0.9077 |
| 3 RAG | 0.9552 | 0.9403 | 0.9552 |
| 5 hybrid | 0.9929 | 0.9929 | 0.971 |


### made-up answers on unanswerable questions

| family | 16k | 48k | 96k |
|---|---|---|---|
| 2 prompt caching | 0.0 | 0.0667 | 0.0667 |
| 3 RAG | 0.0 | 0.0667 | 0.0 |
| 5 hybrid | 0.0667 | 0.0667 | 0.0667 |


### median latency, seconds

| family | 16k | 48k | 96k |
|---|---|---|---|
| 1 full context | 1.001 | 0.8755 | 1.023 |
| 2 prompt caching | 0.851 | 0.911 | 1.051 |
| 3 RAG | 0.686 | 0.651 | 0.656 |
| 5 hybrid | 0.689 | 0.68 | 0.7 |


### cost per question, USD

| family | 16k | 48k | 96k |
|---|---|---|---|
| 1 full context | 0.0016 | 0.0047 | 0.0096 |
| 2 prompt caching | 0.0002 | 0.0006 | 0.0012 |
| 3 RAG | 0.0001 | 0.0001 | 0.0001 |
| 5 hybrid | 0.0002 | 0.0003 | 0.0005 |


## 3. Full context (cached run, every question): correct share by fact position (bin 0 = start of the context, bin 4 = end)

Each cell is about 14 questions, so one question moves a cell by several points.

| strategy | bin 0 | bin 1 | bin 2 | bin 3 | bin 4 |
|---|---|---|---|---|---|
| 16k | 0.929 | 1 | 0.929 | 1 | 0.929 |
| 48k | 0.786 | 0.929 | 0.929 | 1 | 0.929 |
| 96k | 0.857 | 0.857 | 0.786 | 0.929 | 0.786 |


## 4. By question type at 48k

H named · C named, with an outdated value elsewhere in the context · N named, with a look-alike sibling helper (fnSync) right next to it · L described, not named · U no answer exists.


| strategy | H | C | N | L | U: said NOT_FOUND | C: picked outdated | N: picked sibling |
|---|---|---|---|---|---|---|---|
| cached_48k | 1 | 1 | 1 | 0.7 | 0.933 | 0.0 | 0.0 |
| rag_48k | 1 | 0.4 | 0.9 | 1 | 0.933 | 0.1 | 0.1 |
| compressed10_48k | 0.367 | 1 | 0.9 | 0.0 | 1 | 0.0 | 0.0 |
| compressed50_48k | 0.967 | 1 | 1 | 0.4 | 1 | 0.0 | 0.0 |
| hybrid_48k | 1 | 1 | 1 | 1 | 0.933 | 0.0 | 0.0 |
| closed_book | 0.0 | 0.0 | 0.0 | 0.0 | 1 | 0.0 | 0.0 |


## 5. Hybrid: how often it fell back to full context

| exp_id | fallback | rag |
|---|---|---|
| hybrid_16k | 0.247 | 0.753 |
| hybrid_48k | 0.247 | 0.753 |
| hybrid_96k | 0.212 | 0.788 |


## 6. RAG tuning (retrieval only, no answer calls): top 10 settings by Hit@k, then fewer characters

| chunking | method | rerank | k | n | hit_at_k | avg_context_chars |
|---|---|---|---|---|---|---|
| 1200 | bm25 | False | 1 | 50 | 1 | 1218 |
| 1200 | bm25 | False | 2 | 50 | 1 | 2426 |
| 1200 | bm25 | False | 3 | 50 | 1 | 3644 |
| heading | hybrid | False | 5 | 50 | 1 | 4207 |
| 1200 | bm25 | False | 4 | 50 | 1 | 4862 |
| 1200 | bm25 | False | 5 | 50 | 1 | 6080 |
| heading | hybrid | False | 4 | 50 | 0.98 | 3378 |
| 1200 | hybrid | False | 5 | 50 | 0.98 | 6090 |
| heading | hybrid | False | 3 | 50 | 0.96 | 2397 |
| heading | bm25 | False | 5 | 50 | 0.96 | 3888 |


## 7. Every experiment, every metric

| exp_id | reps | n | TP | FP_wrong | FP_halluc | FN | TN | precision | recall | f1 | accuracy | false_positive_rate | wrong_answer_rate | missed_rate | contradiction_error_rate | format_error_rate | mean_s | p50_s | p95_s | prompt_tokens | cached_share | cache_hit_rate | cost_per_query_usd | total_cost_usd | cost_per_correct_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cached_16k | 1 | 85 | 67 | 0 | 0 | 3 | 15 | 1 | 0.9571 | 0.9781 | 0.9647 | 0.0 | 0.0 | 0.0429 | 0.0 | 0.0 | 1.0028 | 0.851 | 1.5054 | 16067.8235 | 0.9744 | 0.9765 | 0.0002 | 0.0181 | 0.0003 |
| cached_48k | 1 | 85 | 64 | 0 | 1 | 6 | 14 | 0.9846 | 0.9143 | 0.9481 | 0.9176 | 0.0667 | 0.0 | 0.0857 | 0.0 | 0.0118 | 1.0123 | 0.911 | 1.6914 | 47198.8235 | 0.9758 | 0.9765 | 0.0006 | 0.0518 | 0.0008 |
| cached_96k | 1 | 85 | 59 | 2 | 1 | 9 | 14 | 0.9516 | 0.8676 | 0.9077 | 0.8588 | 0.0667 | 0.0286 | 0.1286 | 0.0 | 0.0353 | 1.2682 | 1.051 | 2.1382 | 96190.8235 | 0.9761 | 0.9765 | 0.0012 | 0.1047 | 0.0018 |
| closed_book | 1 | 85 | 0 | 5 | 0 | 65 | 15 | 0.0 | 0.0 | nan | 0.1765 | 0.0 | 0.0714 | 0.9286 | 0.0 | 0.0471 | 0.7173 | 0.677 | 0.9594 | 162.8235 | 0.0 | 0.0 | 0.0 | 0.0023 | nan |
| compressed10_48k | 1 | 85 | 30 | 0 | 0 | 40 | 15 | 1 | 0.4286 | 0.6 | 0.5294 | 0.0 | 0.0 | 0.5714 | 0.0 | 0.0 | 1.0194 | 0.785 | 2.509 | 8511.8235 | 0.0 | 0.0 | 0.0009 | 0.073 | 0.0024 |
| compressed50_48k | 1 | 85 | 57 | 0 | 0 | 13 | 15 | 1 | 0.8143 | 0.8976 | 0.8471 | 0.0 | 0.0 | 0.1857 | 0.0 | 0.0 | 0.9773 | 0.84 | 1.5158 | 20347.8235 | 0.0 | 0.0 | 0.002 | 0.1735 | 0.003 |
| full_16k | 1 | 20 | 16 | 0 | 0 | 1 | 3 | 1 | 0.9412 | 0.9697 | 0.95 | 0.0 | 0.0 | 0.0588 | 0.0 | 0.0 | 1.216 | 1.001 | 2.211 | 16066.95 | 0.0 | 0.0 | 0.0016 | 0.0323 | 0.002 |
| full_48k | 1 | 20 | 15 | 0 | 0 | 2 | 3 | 1 | 0.8824 | 0.9375 | 0.9 | 0.0 | 0.0 | 0.1176 | 0.0 | 0.0 | 1.0312 | 0.8755 | 1.9598 | 47197.95 | 0.0 | 0.0 | 0.0047 | 0.0945 | 0.0063 |
| full_96k | 1 | 20 | 15 | 1 | 0 | 1 | 3 | 0.9375 | 0.9375 | 0.9375 | 0.9 | 0.0 | 0.0588 | 0.0588 | 0.3333 | 0.0 | 1.0766 | 1.023 | 1.4202 | 96189.95 | 0.0 | 0.0 | 0.0096 | 0.1925 | 0.0128 |
| hybrid_16k | 1 | 85 | 70 | 0 | 1 | 0 | 14 | 0.9859 | 1 | 0.9929 | 0.9882 | 0.0667 | 0.0 | 0.0 | 0.0 | 0.0118 | 1.0349 | 0.689 | 2.472 | 4644.3059 | 0.772 | 0.2235 | 0.0002 | 0.0135 | 0.0002 |
| hybrid_48k | 1 | 85 | 70 | 0 | 1 | 0 | 14 | 0.9859 | 1 | 0.9929 | 0.9882 | 0.0667 | 0.0 | 0.0 | 0.0 | 0.0118 | 0.914 | 0.68 | 1.7644 | 12324.4706 | 0.8555 | 0.2235 | 0.0003 | 0.0272 | 0.0004 |
| hybrid_96k | 1 | 85 | 67 | 3 | 1 | 0 | 14 | 0.9437 | 1 | 0.971 | 0.9529 | 0.0667 | 0.0429 | 0.0 | 0.1 | 0.0118 | 1.1287 | 0.7 | 2.2658 | 21046.1529 | 0.8601 | 0.1882 | 0.0005 | 0.0459 | 0.0007 |
| rag_16k | 1 | 85 | 64 | 0 | 0 | 6 | 15 | 1 | 0.9143 | 0.9552 | 0.9294 | 0.0 | 0.0 | 0.0857 | 0.0 | 0.0 | 0.7126 | 0.686 | 0.8998 | 671.6235 | 0.0 | 0.0 | 0.0001 | 0.0062 | 0.0001 |
| rag_48k | 1 | 85 | 63 | 4 | 1 | 3 | 14 | 0.9265 | 0.9545 | 0.9403 | 0.9059 | 0.0667 | 0.0571 | 0.0429 | 0.1 | 0.0353 | 0.7302 | 0.651 | 1.0882 | 660.8471 | 0.0 | 0.0 | 0.0001 | 0.0062 | 0.0001 |
| rag_96k | 1 | 85 | 64 | 3 | 0 | 3 | 15 | 0.9552 | 0.9552 | 0.9552 | 0.9294 | 0.0 | 0.0429 | 0.0429 | 0.1 | 0.0118 | 0.805 | 0.656 | 1.4054 | 673.7647 | 0.0 | 0.0 | 0.0001 | 0.0063 | 0.0001 |

