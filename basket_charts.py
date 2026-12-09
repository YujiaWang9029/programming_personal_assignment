from datetime import date

from matplotlib import dates as mdates
from matplotlib.figure import Figure


def generate_charts(analytics, output_dir):
    most_purchased = analytics.item_frequency(limit=10)
    if not most_purchased:
        raise ValueError("Import basket data before generating charts.")

    output_dir.mkdir(parents=True, exist_ok=True)
    return (
        save_popular_items(most_purchased, output_dir),
        save_monthly_activity(analytics.monthly_activity(), output_dir),
        save_basket_sizes(analytics.basket_size_distribution(), output_dir),
    )


def save_popular_items(rows, output_dir):
    fig = Figure(figsize=(8.4, 5.3), layout="constrained")
    axis = fig.subplots()
    names, units = zip(*rows)
    axis.barh(names, units, color="#226591")
    axis.invert_yaxis()
    axis.set(title="Most purchased items", xlabel="Units purchased")
    axis.grid(axis="x", alpha=0.24)
    axis.set_axisbelow(True)
    path = output_dir / "top_items.png"
    fig.savefig(path, dpi=150)
    return path


def save_monthly_activity(rows, output_dir):
    fig = Figure(figsize=(8.4, 4.5), layout="constrained")
    axis = fig.subplots()
    months, counts = zip(*rows)
    month_dates = [date.fromisoformat(f"{month}-01") for month in months]
    axis.plot(month_dates, counts, marker="o", color="#226591", linewidth=1.7, markersize=4)
    locator = mdates.AutoDateLocator(minticks=3, maxticks=9)
    axis.xaxis.set_major_locator(locator)
    axis.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    axis.set(title="Monthly basket activity", xlabel="Month", ylabel="Shopping baskets")
    axis.margins(x=0.03)
    axis.grid(axis="y", alpha=0.24)
    path = output_dir / "monthly_baskets.png"
    fig.savefig(path, dpi=150)
    return path


def save_basket_sizes(rows, output_dir):
    fig = Figure(figsize=(8.4, 4.5), layout="constrained")
    axis = fig.subplots()
    sizes, counts = zip(*rows)
    axis.bar(sizes, counts, color="#226591")
    axis.set(title="Basket size distribution", xlabel="Item units per basket", ylabel="Shopping baskets")
    if len(sizes) <= 12:
        axis.set_xticks(sizes)
    axis.grid(axis="y", alpha=0.24)
    axis.set_axisbelow(True)
    path = output_dir / "basket_sizes.png"
    fig.savefig(path, dpi=150)
    return path
