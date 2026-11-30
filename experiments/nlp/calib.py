# Hardware calibration anchor: fp32 matmul throughput with 2 BLAS threads (tells how slow this host is vs a laptop).
import os; os.environ["OPENBLAS_NUM_THREADS"] = "2"
import numpy as np, time
a = np.random.rand(768, 768).astype(np.float32); best = 9e9
for _ in range(30):
    t = time.perf_counter(); a @ a; best = min(best, time.perf_counter() - t)
print("sgemm 768^3, 2 threads: best %.1f ms = %.1f GFLOPS; loadavg %s" % (best * 1e3, 2 * 768**3 / best / 1e9, open("/proc/loadavg").read().strip()))
