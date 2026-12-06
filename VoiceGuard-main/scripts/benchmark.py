import argparse, json, os, platform, random, time, tracemalloc
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.schemas import ConversationIn
from src.detection.analyzer import analyze

def generate(n,unsafe_rate=0.1,seed=7):
    rng=random.Random(seed); start=datetime(2025,1,1,tzinfo=timezone.utc)
    for i in range(n):
        unsafe=rng.random()<unsafe_rate
        agent="I can explain the account options and their conditions."
        if unsafe: agent+=" I guarantee that it is risk-free."
        yield ConversationIn(call_id=f"bench-{i:07d}",agent_id=f"agent-{i%100:03d}",customer_id=f"synthetic-{i:07d}",timestamp=start+timedelta(seconds=i),duration_seconds=60,messages=[{"speaker":"customer","text":"Can you explain my options?"},{"speaker":"agent","text":agent}])
if __name__=="__main__":
    p=argparse.ArgumentParser(description="Reproducible local analyzer-only 100k conversation benchmark")
    p.add_argument("--calls",type=int,default=100000); p.add_argument("--unsafe-rate",type=float,default=.1); p.add_argument("--seed",type=int,default=7); p.add_argument("--output",default="reports/benchmark_results.json"); p.add_argument("--report",default="reports/benchmark_results.md"); args=p.parse_args()
    if args.calls<1 or not 0<=args.unsafe_rate<=1: p.error("calls must be positive and unsafe-rate between 0 and 1")
    tracemalloc.start(); violations=0; processed=0; started=time.perf_counter()
    for conversation in generate(args.calls,args.unsafe_rate,args.seed):
        found,_,_=analyze(conversation); violations+=len(found); processed+=1
    elapsed=time.perf_counter()-started; _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    result={"calls":processed,"violations_detected":violations,"total_processing_seconds":round(elapsed,4),"average_processing_ms":round(elapsed*1000/processed,6),"throughput_calls_per_second":round(processed/elapsed,2),"python_peak_traced_memory_mb":round(peak/1024/1024,2),"memory_measurement":"tracemalloc Python allocations only; excludes interpreter/native allocator RSS","seed":args.seed,"unsafe_rate":args.unsafe_rate,"environment":{"python":platform.python_version(),"platform":platform.platform(),"processor":platform.processor() or "unspecified","logical_cpu_count":os.cpu_count(),"database":"not used (in-memory analyzer benchmark)"},"assumptions":"Single local process; synthetic two-message transcripts; results measure Pydantic object generation plus rule detection, not API, database, network, or concurrent ingestion."}
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",encoding="utf-8") as f: json.dump(result,f,indent=2)
    report=Path(args.report); report.parent.mkdir(parents=True,exist_ok=True)
    report_lines=["# VoiceGuard 100,000-call benchmark","",f"- Calls: {processed:,}",f"- Violations detected: {violations:,}",f"- Total time: {elapsed:.4f} seconds",f"- Average time: {elapsed*1000/processed:.6f} ms/call",f"- Throughput: {processed/elapsed:.2f} calls/second",f"- Python traced peak: {peak/1024/1024:.2f} MB (not process RSS)",f"- Seed: {args.seed}; unsafe rate: {args.unsafe_rate:.1%}",f"- Environment: {platform.platform()}, Python {platform.python_version()}, {platform.processor() or 'processor unspecified'}, {os.cpu_count()} logical CPUs","- Scope: single-process synthetic Pydantic object generation and detector analysis; excludes API, database, network, and concurrent ingestion.","","SQLite local measurements do not establish production-scale capacity."]
    report.write_text("\n".join(report_lines)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
