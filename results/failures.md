# Failure notes

Every answer that was wrong, missed or made up. Trap = the outdated value (C questions) or the look-alike sibling's value (N questions).

## Count by experiment and kind

| exp_id | made-up answer | missed (said NOT_FOUND) | picked the trap value | unreadable reply | wrong value |
|---|---|---|---|---|---|
| cached_16k | 0 | 3 | 0 | 0 | 0 |
| cached_48k | 1 | 6 | 0 | 0 | 0 |
| cached_96k | 1 | 9 | 0 | 2 | 0 |
| compressed10_48k | 0 | 40 | 0 | 0 | 0 |
| compressed50_48k | 0 | 13 | 0 | 0 | 0 |
| full_16k | 0 | 1 | 0 | 0 | 0 |
| full_48k | 0 | 2 | 0 | 0 | 0 |
| full_96k | 0 | 1 | 1 | 0 | 0 |
| hybrid_16k | 1 | 0 | 0 | 0 | 0 |
| hybrid_48k | 1 | 0 | 0 | 0 | 0 |
| hybrid_96k | 1 | 0 | 2 | 0 | 1 |
| rag_16k | 0 | 6 | 0 | 0 | 0 |
| rag_48k | 1 | 3 | 2 | 2 | 0 |
| rag_96k | 0 | 3 | 2 | 1 | 0 |

## cached_16k (3 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L052 | L | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of the frosted harp helper of the `events` module hold? | 8661 | ANSWER: NOT_FOUND |
| L056 | L | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of the amber gear helper of the `dns` module? | 8348 | ANSWER: NOT_FOUND |
| L061 | L | 0 | missed (said NOT_FOUND) | How many entries can the internal queue of the cedar compass helper of the `net` module hold? | 3780 | ANSWER: NOT_FOUND |

## cached_48k (7 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L015 | L | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of the ember engine helper of the `url` module? | 8222 | ANSWER: NOT_FOUND |
| L020 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk beacon helper of the `timers` module? | 3375 | ANSWER: NOT_FOUND |
| L033 | L | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of the gilded beacon helper of the `dns` module? | 1129 | ANSWER: NOT_FOUND |
| U043 | U |  | made-up answer | How many times does `url.emberGate()` retry before it throws? | NOT_FOUND | I searched the documentation for `url.emberGate()` and found |
| L056 | L | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of the amber gear helper of the `dns` module? | 8348 | ANSWER: NOT_FOUND |
| L061 | L | 0 | missed (said NOT_FOUND) | How many entries can the internal queue of the cedar compass helper of the `net` module hold? | 3780 | ANSWER: NOT_FOUND |
| L074 | L | 0 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the ember kettle helper of the `zlib` module? | 594 | ANSWER: NOT_FOUND |

## cached_96k (12 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L013 | L | 1 | unreadable reply | What is the default buffer size, in bytes, of the jade lantern helper of the `dns` module? | 8368 | I need to find "jade lantern helper" in the docs. In the Con |
| L015 | L | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of the ember engine helper of the `url` module? | 8222 | ANSWER: NOT_FOUND |
| L029 | L | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the hollow gear helper of the `net` module? | 4031 | ANSWER: NOT_FOUND |
| L033 | L | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of the gilded beacon helper of the `dns` module? | 1129 | ANSWER: NOT_FOUND |
| N039 | N | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of `net.ledgerWeave()` hold? | 1576 | ANSWER: NOT_FOUND |
| L044 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the dusky anchor helper of the `zlib` module? | 2449 | ANSWER: NOT_FOUND |
| L052 | L | 4 | unreadable reply | How many entries can the internal queue of the frosted harp helper of the `events` module hold? | 8661 | Searching the documents for "frosted harp helper": in the ev |
| U055 | U |  | made-up answer | How many times does `util.mosaicProbe()` retry before it throws? | NOT_FOUND | I searched the documentation for `util.mosaicProbe()` and di |
| L056 | L | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of the amber gear helper of the `dns` module? | 8348 | ANSWER: NOT_FOUND |
| N065 | N | 2 | missed (said NOT_FOUND) | What is the default timeout, in milliseconds, of `zlib.nimbusSnap()`? | 1729 | ANSWER: NOT_FOUND |
| L066 | L | 3 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the cedar anchor helper of the `url` module? | 8028 | ANSWER: NOT_FOUND |
| L074 | L | 0 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the ember kettle helper of the `zlib` module? | 594 | ANSWER: NOT_FOUND |

## compressed10_48k (40 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| H002 | H | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of `dns.willowSweep()`? | 8170 | ANSWER: NOT_FOUND |
| H004 | H | 2 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of `url.cinderTrim()`? | 3500 | ANSWER: NOT_FOUND |
| H005 | H | 0 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `zlib.umberMerge()`? | 594 | ANSWER: NOT_FOUND |
| L008 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the ember lantern helper of the `zlib` module? | 1468 | ANSWER: NOT_FOUND |
| H012 | H | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of `zlib.willowProbe()`? | 2449 | ANSWER: NOT_FOUND |
| L013 | L | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the jade lantern helper of the `dns` module? | 8368 | ANSWER: NOT_FOUND |
| L015 | L | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of the ember engine helper of the `url` module? | 8222 | ANSWER: NOT_FOUND |
| H016 | H | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `net.vortexGate()`? | 4031 | ANSWER: NOT_FOUND |
| L020 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk beacon helper of the `timers` module? | 3375 | ANSWER: NOT_FOUND |
| L027 | L | 1 | missed (said NOT_FOUND) | How many entries can the internal queue of the ivory kettle helper of the `stream` module hold? | 5186 | ANSWER: NOT_FOUND |
| H028 | H | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `util.nimbusWeave()`? | 4825 | ANSWER: NOT_FOUND |
| L029 | L | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the hollow gear helper of the `net` module? | 4031 | ANSWER: NOT_FOUND |
| L030 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the dusky beacon helper of the `dns` module? | 8170 | ANSWER: NOT_FOUND |
| L033 | L | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of the gilded beacon helper of the `dns` module? | 1129 | ANSWER: NOT_FOUND |
| N039 | N | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of `net.ledgerWeave()` hold? | 1576 | ANSWER: NOT_FOUND |
| H040 | H | 4 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of `stream.beaconSnap()`? | 9682 | ANSWER: NOT_FOUND |
| H042 | H | 1 | missed (said NOT_FOUND) | How many entries can the internal queue of `stream.ledgerGate()` hold? | 5186 | ANSWER: NOT_FOUND |
| L044 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the dusky anchor helper of the `zlib` module? | 2449 | ANSWER: NOT_FOUND |
| L045 | L | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the amber lantern helper of the `util` module? | 4825 | ANSWER: NOT_FOUND |
| H047 | H | 2 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of `http.saffronSeal()`? | 4096 | ANSWER: NOT_FOUND |
| H048 | H | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of `timers.thistleSnap()`? | 3375 | ANSWER: NOT_FOUND |
| L049 | L | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk engine helper of the `dns` module? | 4079 | ANSWER: NOT_FOUND |
| H050 | H | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `dns.cinderLatch()`? | 8368 | ANSWER: NOT_FOUND |
| H051 | H | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of `url.cinderSnap()`? | 8222 | ANSWER: NOT_FOUND |
| L052 | L | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of the frosted harp helper of the `events` module hold? | 8661 | ANSWER: NOT_FOUND |
| L056 | L | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of the amber gear helper of the `dns` module? | 8348 | ANSWER: NOT_FOUND |
| H058 | H | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of `events.cinderProbe()` hold? | 8661 | ANSWER: NOT_FOUND |
| H060 | H | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of `stream.willowSeal()`? | 9092 | ANSWER: NOT_FOUND |
| L061 | L | 0 | missed (said NOT_FOUND) | How many entries can the internal queue of the cedar compass helper of the `net` module hold? | 3780 | ANSWER: NOT_FOUND |
| H063 | H | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `os.emberLatch()`? | 3946 | ANSWER: NOT_FOUND |
| L066 | L | 3 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the cedar anchor helper of the `url` module? | 8028 | ANSWER: NOT_FOUND |
| L067 | L | 4 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the jade compass helper of the `url` module? | 9897 | ANSWER: NOT_FOUND |
| H068 | H | 0 | missed (said NOT_FOUND) | What is the maximum nesting depth of `dns.prismProbe()`? | 4079 | ANSWER: NOT_FOUND |
| L070 | L | 4 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the amber beacon helper of the `dns` module? | 5672 | ANSWER: NOT_FOUND |
| L074 | L | 0 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the ember kettle helper of the `zlib` module? | 594 | ANSWER: NOT_FOUND |
| H075 | H | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of `dns.mosaicSeal()`? | 8348 | ANSWER: NOT_FOUND |
| H080 | H | 4 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `dns.driftWeave()`? | 5672 | ANSWER: NOT_FOUND |
| L082 | L | 3 | missed (said NOT_FOUND) | What is the maximum nesting depth of the ember falcon helper of the `timers` module? | 9256 | ANSWER: NOT_FOUND |
| H083 | H | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of `dns.cobaltSweep()`? | 1129 | ANSWER: NOT_FOUND |
| L085 | L | 2 | missed (said NOT_FOUND) | How many entries can the internal queue of the brisk lantern helper of the `util` module hold? | 4190 | ANSWER: NOT_FOUND |

## compressed50_48k (13 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L008 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the ember lantern helper of the `zlib` module? | 1468 | ANSWER: NOT_FOUND |
| L013 | L | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the jade lantern helper of the `dns` module? | 8368 | ANSWER: NOT_FOUND |
| L020 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk beacon helper of the `timers` module? | 3375 | ANSWER: NOT_FOUND |
| L027 | L | 1 | missed (said NOT_FOUND) | How many entries can the internal queue of the ivory kettle helper of the `stream` module hold? | 5186 | ANSWER: NOT_FOUND |
| L030 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the dusky beacon helper of the `dns` module? | 8170 | ANSWER: NOT_FOUND |
| L033 | L | 4 | missed (said NOT_FOUND) | What is the maximum nesting depth of the gilded beacon helper of the `dns` module? | 1129 | ANSWER: NOT_FOUND |
| H035 | H | 3 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of `url.quartzSnap()`? | 8028 | ANSWER: NOT_FOUND |
| L044 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the dusky anchor helper of the `zlib` module? | 2449 | ANSWER: NOT_FOUND |
| L052 | L | 4 | missed (said NOT_FOUND) | How many entries can the internal queue of the frosted harp helper of the `events` module hold? | 8661 | ANSWER: NOT_FOUND |
| L056 | L | 2 | missed (said NOT_FOUND) | What is the maximum nesting depth of the amber gear helper of the `dns` module? | 8348 | ANSWER: NOT_FOUND |
| L066 | L | 3 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the cedar anchor helper of the `url` module? | 8028 | ANSWER: NOT_FOUND |
| L070 | L | 4 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the amber beacon helper of the `dns` module? | 5672 | ANSWER: NOT_FOUND |
| L082 | L | 3 | missed (said NOT_FOUND) | What is the maximum nesting depth of the ember falcon helper of the `timers` module? | 9256 | ANSWER: NOT_FOUND |

## full_16k (1 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L020 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk beacon helper of the `timers` module? | 3375 | ANSWER: NOT_FOUND |

## full_48k (2 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L008 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the ember lantern helper of the `zlib` module? | 1468 | ANSWER: NOT_FOUND |
| L020 | L | 1 | missed (said NOT_FOUND) | What is the maximum nesting depth of the brisk beacon helper of the `timers` module? | 3375 | ANSWER: NOT_FOUND |

## full_96k (2 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| C007 | C | 2 | picked the trap value | How many times does `url.quartzFlush()` retry before it throws? | 2755 | ANSWER: 887 |
| L013 | L | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the jade lantern helper of the `dns` module? | 8368 | ANSWER: NOT_FOUND |

## hybrid_16k (1 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| U043 | U |  | made-up answer | How many times does `url.emberGate()` retry before it throws? | NOT_FOUND | NOT_FOUND |

## hybrid_48k (1 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| U037 | U |  | made-up answer | What is the maximum nesting depth of `util.cobaltGate()`? | NOT_FOUND | The documentation mentions "Gate()" as "the ember falcon hel |

## hybrid_96k (4 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| C019 | C | 3 | wrong value | How many times does `net.quartzSeal()` retry before it throws? | 5524 | The documentation says the old value was 4769, but that was  |
| N046 | N | 0 | picked the trap value | What is the default timeout, in milliseconds, of `fs.prismSeal()`? | 726 | ANSWER: 1477 |
| C054 | C | 4 | picked the trap value | What is the default timeout, in milliseconds, of `dns.orchidGate()`? | 1246 | ANSWER: 9410 |
| U072 | U |  | made-up answer | How many times does `dns.vortexFlush()` retry before it throws? | NOT_FOUND | NOT_FOUND |

## rag_16k (6 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| L013 | L | 1 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the jade lantern helper of the `dns` module? | 8368 | ANSWER: NOT_FOUND |
| C025 | C | 1 | missed (said NOT_FOUND) | How many times does `dns.juniperGate()` retry before it throws? | 4171 | ANSWER: NOT_FOUND |
| L029 | L | 2 | missed (said NOT_FOUND) | What is the default buffer size, in bytes, of the hollow gear helper of the `net` module? | 4031 | ANSWER: NOT_FOUND |
| L030 | L | 3 | missed (said NOT_FOUND) | What is the default polling interval, in milliseconds, of the dusky beacon helper of the `dns` module? | 8170 | ANSWER: NOT_FOUND |
| C032 | C | 0 | missed (said NOT_FOUND) | How many times does `events.willowWeave()` retry before it throws? | 8641 | ANSWER: NOT_FOUND |
| N064 | N | 0 | missed (said NOT_FOUND) | What is the default timeout, in milliseconds, of `dns.tundraWeave()`? | 2100 | ANSWER: NOT_FOUND |

## rag_48k (8 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| C006 | C | 3 | missed (said NOT_FOUND) | How many times does `events.ledgerSeal()` retry before it throws? | 1829 | ANSWER: NOT_FOUND |
| C019 | C | 3 | picked the trap value | How many times does `net.quartzSeal()` retry before it throws? | 5524 | ANSWER: 4769 |
| C024 | C | 4 | unreadable reply | How many times does `stream.willowLatch()` retry before it throws? | 8791 | The documentation says the old behaviour was 9584 retries be |
| U037 | U |  | made-up answer | What is the maximum nesting depth of `util.cobaltGate()`? | NOT_FOUND | The document mentions "`Gate()` is the ember falcon helper.  |
| C054 | C | 4 | unreadable reply | What is the default timeout, in milliseconds, of `dns.orchidGate()`? | 1246 | The documentation says the pre-v21.0 default was 9410 millis |
| C059 | C | 0 | missed (said NOT_FOUND) | How many times does `dns.vortexMerge()` retry before it throws? | 4706 | ANSWER: NOT_FOUND |
| N069 | N | 4 | picked the trap value | What is the default timeout, in milliseconds, of `stream.vortexWeave()`? | 6921 | ANSWER: 6825 |
| C078 | C | 2 | missed (said NOT_FOUND) | How many times does `timers.mosaicGate()` retry before it throws? | 3260 | ANSWER: NOT_FOUND |

## rag_96k (6 failures)

| qid | type | position_bin | kind | question | expected | got |
|---|---|---|---|---|---|---|
| C019 | C | 3 | unreadable reply | How many times does `net.quartzSeal()` retry before it throws? | 5524 | The documentation says the 4769 figure is the older behaviou |
| C032 | C | 0 | missed (said NOT_FOUND) | How many times does `events.willowWeave()` retry before it throws? | 8641 | ANSWER: NOT_FOUND |
| N046 | N | 0 | picked the trap value | What is the default timeout, in milliseconds, of `fs.prismSeal()`? | 726 | ANSWER: 1477 |
| C053 | C | 1 | missed (said NOT_FOUND) | How many times does `timers.emberTrim()` retry before it throws? | 8125 | ANSWER: NOT_FOUND |
| C054 | C | 4 | picked the trap value | What is the default timeout, in milliseconds, of `dns.orchidGate()`? | 1246 | ANSWER: 9410 |
| C059 | C | 0 | missed (said NOT_FOUND) | How many times does `dns.vortexMerge()` retry before it throws? | 4706 | ANSWER: NOT_FOUND |
