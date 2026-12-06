# VoiceGuard 100,000-call benchmark

- Calls: 100,000
- Violations detected: 9,963
- Total time: 189.1299 seconds
- Average time: 1.891299 ms/call
- Throughput: 528.74 calls/second
- Python traced peak: 0.16 MB (not process RSS)
- Seed: 7; unsafe rate: 10.0%
- Environment: Windows-11-10.0.26200-SP0, Python 3.12.10, Intel64 Family 6 Model 154 Stepping 4, GenuineIntel, 12 logical CPUs
- Scope: single-process synthetic Pydantic object generation and detector analysis; excludes API, database, network, and concurrent ingestion.

SQLite local measurements do not establish production-scale capacity.
