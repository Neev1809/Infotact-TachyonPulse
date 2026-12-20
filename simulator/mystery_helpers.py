import time


def collect_items():
    return list(read_entries())


def read_entries():
    return fetch_page(1)


def fetch_page(page):
    time.sleep(0.05)
    return [{"page": page, "count": 3}]
