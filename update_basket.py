from contextlib import closing

from basket_database import connect_database, import_initial_baskets
from basket_repository import BasketRepository

with closing(connect_database(":memory:")) as database:
    import_initial_baskets(database, {
        ("1808", "2015-07-21"): ["candy", "rolls/buns"],
        ("1808", "2015-07-22"): ["candy"],
    })
    repository = BasketRepository(database)
    updated = repository.set_item_quantity("1808", "2015-07-21", "candy", 3)
    print(int(updated))
    print(repository.get_basket_items("1808", "2015-07-21"))
    print(repository.get_basket_items("1808", "2015-07-22"))

    print("First delete:", repository.delete_item("1808", "2015-07-21", "candy"))
    print("Second delete:", repository.delete_item("1808", "2015-07-21", "candy"))
    print("2015-07-21", repository.get_basket_items("1808", "2015-07-21"))
    print("2015-07-22", repository.get_basket_items("1808", "2015-07-22"))
