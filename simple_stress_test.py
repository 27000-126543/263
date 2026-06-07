"""
Simple stress test script (no external dependencies except requests)
Usage: python simple_stress_test.py [concurrency] [total_requests]
Example: python simple_stress_test.py 20 200
"""
import requests
import threading
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed


BASE_URL = "http://localhost:8000"
USERNAME = "admin"
PASSWORD = "admin123"


def get_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", 
                     data={"username": USERNAME, "password": PASSWORD})
    return r.json()["access_token"]


def test_endpoint(url, headers, name):
    start = time.time()
    try:
        r = requests.get(url, headers=headers, timeout=10)
        elapsed = time.time() - start
        return {"name": name, "status": r.status_code, "time": elapsed, "success": r.status_code == 200}
    except Exception as e:
        elapsed = time.time() - start
        return {"name": name, "status": 0, "time": elapsed, "success": False, "error": str(e)}


def run_stress_test(concurrency=10, total_requests=100):
    print("=" * 70)
    print("  Employee Mental Health System - Simple Stress Test")
    print("=" * 70)
    print(f"  Target: {BASE_URL}")
    print(f"  Concurrency: {concurrency}")
    print(f"  Total requests: {total_requests}")
    print("=" * 70)
    print()
    
    print("Authenticating...")
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}
    print("Authentication success!")
    print()
    
    endpoints = [
        (f"{BASE_URL}/api/dashboard/stats", "Dashboard Stats"),
        (f"{BASE_URL}/api/employees?page=1&page_size=20", "Employee List"),
        (f"{BASE_URL}/api/stress/ranking?page=1&page_size=20", "Stress Ranking"),
        (f"{BASE_URL}/api/care-tasks?page=1&page_size=20", "Care Tasks"),
        (f"{BASE_URL}/api/reports/weekly", "Weekly Reports"),
        (f"{BASE_URL}/api/counseling/counselors", "Counselors"),
    ]
    
    results = []
    start_time = time.time()
    
    print(f"Starting stress test with {concurrency} concurrent users...")
    print()
    
    def worker(req_id):
        url, name = endpoints[req_id % len(endpoints)]
        return test_endpoint(url, headers, name)
    
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(worker, i) for i in range(total_requests)]
        for i, future in enumerate(as_completed(futures)):
            result = future.result()
            results.append(result)
            if (i + 1) % 20 == 0:
                print(f"  Progress: {i+1}/{total_requests} requests completed")
    
    total_time = time.time() - start_time
    
    # Calculate statistics
    success_count = sum(1 for r in results if r["success"])
    failed_count = total_requests - success_count
    times = [r["time"] for r in results]
    
    print()
    print("=" * 70)
    print("  STRESS TEST RESULTS")
    print("=" * 70)
    print(f"  Total time:       {total_time:.2f}s")
    print(f"  Total requests:   {total_requests}")
    print(f"  Successful:       {success_count} ({success_count/total_requests*100:.1f}%)")
    print(f"  Failed:           {failed_count} ({failed_count/total_requests*100:.1f}%)")
    print(f"  Requests/sec:     {total_requests/total_time:.2f}")
    print(f"  Avg response:     {sum(times)/len(times)*1000:.2f}ms")
    print(f"  Min response:     {min(times)*1000:.2f}ms")
    print(f"  Max response:     {max(times)*1000:.2f}ms")
    print("=" * 70)
    
    # Per-endpoint stats
    print()
    print("  Per-endpoint results:")
    print("-" * 70)
    ep_stats = {}
    for r in results:
        name = r["name"]
        if name not in ep_stats:
            ep_stats[name] = {"count": 0, "success": 0, "times": []}
        ep_stats[name]["count"] += 1
        if r["success"]:
            ep_stats[name]["success"] += 1
        ep_stats[name]["times"].append(r["time"])
    
    for name, stats in ep_stats.items():
        avg_t = sum(stats["times"]) / len(stats["times"]) * 1000
        print(f"  {name:<25} {stats['count']:>4} req  "
              f"{stats['success']/stats['count']*100:>5.1f}%  "
              f"avg {avg_t:.0f}ms")
    print("=" * 70)


if __name__ == "__main__":
    concurrency = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    total = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    run_stress_test(concurrency, total)
