import argparse
from collections import Counter, defaultdict
from contextlib import closing
from itertools import combinations

from basket_database import connect_database
from basket_repository import BasketRepository
from data_loader import normalize_item_name


SAMPLE_BASKETS = (
    ("milk", "milk", "bread"),
    ("milk", "bread"),
    ("milk", "eggs"),
)


def build_cooccurrence_graph(baskets):
    graph = defaultdict(Counter)
    for items in baskets:
        unique_items = set(items)
        for left, right in combinations(unique_items, 2):
            graph[left][right]+=1
            graph[right][left]+=1
        pass
    return dict(graph)


def recommend_items(graph, item_name, limit=5):
    neighbors = graph.get(normalize_item_name(item_name), {})
    return sorted(neighbors.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]


def most_common_pairs(graph, limit=5):
    """Return rows containing two item names and their shared-basket count."""
    pairs = []
    for left, neighbors in graph.items():
        for right, count in neighbors.items():
            if left<right :
                pairs.append((left,right,count))
    pairs.sort(key=lambda  pair:(-pair[2],pair[0],pair[1]))
    return pairs[:limit]


def main():
    parser = argparse.ArgumentParser(description="Show items bought in the same basket.")
    parser.add_argument("item", nargs="?")
    parser.add_argument("--sample", action="store_true", help="Try the three practice baskets.")
    parser.add_argument("--pairs", action="store_true", help="Show the most common item pairs overall.")
    args = parser.parse_args()

    if args.sample:
        graph = build_cooccurrence_graph(SAMPLE_BASKETS)
        item_name = args.item or "milk"
    else:
        with closing(connect_database()) as database:
            graph = build_cooccurrence_graph(BasketRepository(database).iter_basket_items())
        item_name = args.item or "whole milk"

    if args.pairs:
        print(f"Most common item pairs: {most_common_pairs(graph)}")
    else:
        print(f"Recommendations for {item_name}: {recommend_items(graph, item_name)}")


if __name__ == "__main__":
    main()
