# System Design Roadmap

*Read a lesson, then practice it on a design from the ladder.*

[🗺 DSA Roadmap](../../roadmap.md) · [Design worksheet](../appendix/templates/system-design/template.md) · [How to use it](../appendix/templates/system-design/README.md) · [🗺 Cloud](../cloud/roadmap.md)

---

<details>
<summary><b>00 · Foundations</b> — how the pieces of the internet fit together</summary>

No DSA needed. Start here.

- [ ] [How the Internet Works](00a-internet.md) — DNS → TCP → TLS → response, and the latency numbers that constrain every design.
- [ ] [HTTP & APIs](00b-http-apis.md) — Request anatomy, REST, pagination; websockets vs polling vs SSE.
- [ ] [Servers, Statelessness & Scaling](00c-servers-scaling.md) — Why stateless services scale horizontally and state is the enemy.
- [ ] [Databases from First Principles](00d-databases-101.md) — Tables vs documents vs key-value; ACID; what an index actually is.
- [ ] [Back-of-Envelope Estimation](00e-estimation.md) — QPS, storage, bandwidth: the Big-O of system design.
- [ ] [Foundations Drills](00f-foundations-drills.md) — Trace-a-request, estimation, and pick-a-database drills.

</details>

<details>
<summary><b>01 · Core</b> — the components every design uses</summary>

Finish these, then the Entry and Mid designs.

- [ ] [The Design Interview Framework](01-design-framework.md) — Requirements → estimates → high-level → deep dives, in 45 minutes.
- [ ] [Caching](02-caching.md) — Cache-aside, eviction, TTLs, and how caches fail.
- [ ] [Load Balancing & Horizontal Scaling](03-load-balancing.md) — Many copies of your server, one front door; L4/L7, health checks.
- [ ] [SQL vs NoSQL & Indexing](04-databases-at-scale.md) — Choosing an engine; B-tree vs LSM; why indexes tax writes.
- [ ] [Queues, Streams & Async Work](05-queues-streams.md) — Decouple, absorb spikes, retry safely; queue vs pub/sub; DLQs.
- [ ] [Putting It Together](06-first-designs.md) — One fully worked design, then how to climb the ladder solo.

</details>

<details>
<summary><b>02 · Mastery</b> — distributed systems proper</summary>

Senior-level material. Safe to skip for junior roles.

- [ ] [Replication & Failover](07-replication.md) — Leader–follower, replication lag, split-brain.
- [ ] [Partitioning & Consistent Hashing](08-partitioning.md) — Sharding, hot keys, the ring.
- [ ] [Consistency Models & Consensus](09-consistency-consensus.md) — Linearizable → eventual; quorums; Raft at whiteboard depth.
- [ ] [Delivery Semantics & Idempotency](10-delivery-semantics.md) — Idempotency keys, outbox, sagas.
- [ ] [Specialized Infrastructure](11-specialized-infra.md) — Blob storage, CDNs, search, geospatial, bloom filters.

</details>

<details>
<summary><b>03 · The Design Ladder</b> — 0/13 ░░░░░░░░</summary>

Work each one on paper for 45 minutes against the [worksheet](../appendix/templates/system-design/template.md), then open the steps.

$\color{#2da44e}{\textbf{Entry}}$

- [ ] [**01** URL Shortener](../sd-practice/01-url-shortener.md) — ID generation, database choice, caching with numbers.
- [ ] [**02** Rate Limiter](../sd-practice/02-rate-limiter.md) — Token bucket vs sliding window, distributed state.

$\color{#e67e22}{\textbf{Mid}}$

- [ ] [**03** Typeahead](../sd-practice/03-typeahead.md) — Tries vs precomputed top-k, aggressive caching.
- [ ] [**04** Top-K Leaderboard](../sd-practice/04-top-k-leaderboard.md) — Heaps at scale, sorted sets, approximation.
- [ ] [**05** Notification System](../sd-practice/05-notification-system.md) — Queue fan-out, retries, idempotent delivery.
- [ ] [**06** News Feed](../sd-practice/06-news-feed.md) — Fan-out on write vs read.
- [ ] [**07** Chat System](../sd-practice/07-chat-system.md) — Websockets, ordering, presence, offline delivery.
- [ ] [**08** Web Crawler](../sd-practice/08-web-crawler.md) — BFS at scale: frontier, politeness, dedup.

$\color{#cf222e}{\textbf{Senior}}$

- [ ] [**09** Distributed Cache](../sd-practice/09-distributed-cache.md) — Consistent hashing, LRU per node, hot keys.
- [ ] [**10** Video Platform](../sd-practice/10-video-platform.md) — Blob storage, transcoding pipelines, CDN.
- [ ] [**11** Ride Sharing](../sd-practice/11-ride-sharing.md) — Geospatial indexes, matching, location streams.
- [ ] [**12** Payment System](../sd-practice/12-payment-system.md) — Idempotency, ledgers, reconciliation.
- [ ] [**13** Distributed Message Queue](../sd-practice/13-distributed-queue.md) — The capstone: lessons 05 and 07–10 in one design.

</details>
