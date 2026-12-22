"""
MiniDB dataset generator: professional network (users + connections).

Produces two CSV files:
  dataset.csv : 1,000,000 users, 7 attributes
  edges.csv   : ~4,000,000 undirected connections (user_id < connected_id)

Tools: Faker (name/job/company/city pools), numpy (all random draws), pandas (tables).
Everything is seeded, so every run produces identical files.

Usage:
  Local:  python generator.py            (writes next to this script)
  Colab:  upload the file, then  !pip install faker  and  %run generator.py
          (Google Drive is mounted automatically, output goes to
           MyDrive/MiniDB/data). Override with the MINIDB_DATA_DIR env variable.
"""

import os
import random

import numpy as np
import pandas as pd
from faker import Faker

# ---------------------------------------------------------------- settings
SEED = 42
N_USERS = 1_000_000
N_EDGES_RANDOM = 2_800_000      # anyone-to-anyone connections
N_EDGES_SAME_CITY = 1_200_000   # connections within the same city

N_JOB_TITLES = 600
N_COMPANIES = 5_000
N_CITIES = 100
N_FIRST_NAMES = 1_000
N_LAST_NAMES = 1_000


# ---------------------------------------------------------------- helpers
def get_data_dir():
    """Decide where to write the CSV files."""
    env = os.environ.get("MINIDB_DATA_DIR")
    if env:
        os.makedirs(env, exist_ok=True)
        return env
    try:  # running in Google Colab -> save to Drive so files survive resets
        from google.colab import drive
        drive.mount("/content/drive")
        path = "/content/drive/MyDrive/MiniDB/data"
        os.makedirs(path, exist_ok=True)
        return path
    except ImportError:
        pass
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()


def build_pool(generator, size, max_tries=200_000):
    """Call a Faker method until `size` unique values are collected."""
    pool = set()  # a set drops duplicates automatically
    tries = 0
    while len(pool) < size and tries < max_tries:
        pool.add(generator())
        tries += 1
    return sorted(pool)  # sorted -> same order every run (reproducible)


# ---------------------------------------------------------------- steps
def build_pools(fake):
    pools = {
        "job_titles": build_pool(fake.job, N_JOB_TITLES),
        "companies": build_pool(fake.company, N_COMPANIES),
        "cities": build_pool(fake.city, N_CITIES),
        "first_names": build_pool(fake.first_name, N_FIRST_NAMES, max_tries=50_000),
        "last_names": build_pool(fake.last_name, N_LAST_NAMES, max_tries=50_000),
    }
    for name, pool in pools.items():
        print(f"{name}: {len(pool)} unique values")
    return pools


def build_users(rng, pools):
    """Build the main table: 1 row per user, 7 attributes."""
    first = rng.choice(pools["first_names"], size=N_USERS)
    last = rng.choice(pools["last_names"], size=N_USERS)
    names = np.char.add(np.char.add(first, " "), last)
    print(len(set(names)), "unique full names out of", N_USERS)

    user_id = np.arange(1, N_USERS + 1)

    title_idx = rng.integers(0, len(pools["job_titles"]), size=N_USERS)
    job_title = np.array(pools["job_titles"])[title_idx]
    company = rng.choice(pools["companies"], size=N_USERS)
    city = rng.choice(pools["cities"], size=N_USERS)

    # skewed toward low values, capped at 40
    years_experience = np.clip(
        rng.gamma(shape=2.0, scale=5.0, size=N_USERS), 0, 40
    ).astype(int)

    # salary: base + per-year raise + noise, scaled by a per-job-title factor
    title_factor = rng.uniform(0.8, 1.4, size=len(pools["job_titles"]))
    salary = (
        30_000 + 2_500 * years_experience + rng.normal(0, 8_000, size=N_USERS)
    ) * title_factor[title_idx]
    salary = np.clip(salary, 20_000, 250_000).round().astype(int)

    df = pd.DataFrame({
        "user_id": user_id,
        "name": names,
        "job_title": job_title,
        "company": company,
        "city": city,
        "years_experience": years_experience,
        "salary": salary,
    })

    print("shape:", df.shape)
    print("missing values:", int(df.isna().sum().sum()))
    print("duplicate user_ids:", int(df["user_id"].duplicated().sum()))
    print(df[["years_experience", "salary"]].describe())
    print("corr(years, salary):", round(np.corrcoef(years_experience, salary)[0, 1], 2))
    return df


def build_edges(rng, df):
    """Build undirected connections: part random, part within the same city."""
    # 1) fully random pairs
    a1 = rng.integers(1, N_USERS + 1, size=N_EDGES_RANDOM)
    b1 = rng.integers(1, N_USERS + 1, size=N_EDGES_RANDOM)

    # 2) same-city pairs
    codes, _ = pd.factorize(df["city"])        # city -> integer code
    order = np.argsort(codes, kind="stable")   # user indices grouped by city
    counts = np.bincount(codes)                # users per city
    starts = np.cumsum(counts) - counts        # where each city's group begins

    a2_idx = rng.integers(0, N_USERS, size=N_EDGES_SAME_CITY)
    c = codes[a2_idx]
    offset = (rng.random(N_EDGES_SAME_CITY) * counts[c]).astype(int)
    b2_idx = order[starts[c] + offset]
    a2, b2 = a2_idx + 1, b2_idx + 1            # index -> user_id

    # 3) combine, clean, de-duplicate
    a = np.concatenate([a1, a2])
    b = np.concatenate([b1, b2])
    lo, hi = np.minimum(a, b), np.maximum(a, b)  # (5,9) and (9,5) -> same pair
    keep = lo != hi                              # drop self-connections
    edges = pd.DataFrame(
        {"user_id": lo[keep], "connected_id": hi[keep]}
    ).drop_duplicates()

    # 4) sanity checks
    deg = np.bincount(
        np.concatenate([edges["user_id"], edges["connected_id"]]),
        minlength=N_USERS + 1,
    )[1:]
    print("edges:", len(edges))
    print("avg connections per user:", round(2 * len(edges) / N_USERS, 2))
    print("max connections:", deg.max(), "| users with 0 connections:", (deg == 0).sum())
    return edges


def save_and_verify(df, edges, data_dir):
    df.to_csv(os.path.join(data_dir, "dataset.csv"), index=False)
    edges.to_csv(os.path.join(data_dir, "edges.csv"), index=False)

    for f in ["dataset.csv", "edges.csv"]:
        size_mb = os.path.getsize(os.path.join(data_dir, f)) / 1e6
        print(f, round(size_mb, 1), "MB")

    chk = pd.read_csv(os.path.join(data_dir, "dataset.csv"))
    che = pd.read_csv(os.path.join(data_dir, "edges.csv"))
    print("read back:", chk.shape, che.shape)


# ---------------------------------------------------------------- main
def main():
    data_dir = get_data_dir()
    print("output folder:", data_dir)

    Faker.seed(SEED)
    random.seed(SEED)
    fake = Faker()
    rng = np.random.default_rng(SEED)

    pools = build_pools(fake)
    df = build_users(rng, pools)
    edges = build_edges(rng, df)
    save_and_verify(df, edges, data_dir)


if __name__ == "__main__":
    main()
