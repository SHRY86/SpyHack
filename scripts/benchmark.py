from time import perf_counter
from statistics import median
from app.demo import generate
from app.media import analyse
from app.live import Monitor

audio = generate()


def measure(run, n):
    run()
    times = []
    for _ in range(n):
        start = perf_counter()
        run()
        times.append((perf_counter() - start) * 1000)
    return round(median(times), 2)


if __name__ == "__main__":
    print("demo ms", measure(lambda: analyse(audio), 5))
    live = Monitor()
    print("rolling update ms", measure(lambda: live.process(audio[44:32044]), 20))
