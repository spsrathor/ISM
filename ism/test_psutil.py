import psutil
import time

start = time.time()
try:
    conns = psutil.net_connections(kind='inet')
    print(f"Count: {len(conns)}")
except Exception as e:
    print(f"Error: {e}")
end = time.time()
print(f"Time taken: {end - start:.4f} seconds")
