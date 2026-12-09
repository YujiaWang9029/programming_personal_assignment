from contextlib import closing

from basket_database import connect_database
from basket_repository import BasketRepository


if __name__ == "__main__":
    with closing(connect_database()) as database:
        repository = BasketRepository(database)
        print(repository.get_basket_items("1808", "2015-07-21"))
