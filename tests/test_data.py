"""Storage checks for the SQLite-backed shared store."""

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class SqliteStorageTests(unittest.TestCase):
    def test_persistence_and_checkout_atomicity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            os.environ["EBAI_DB_PATH"] = str(Path(directory) / "ebai.db")
            from ebai import data

            self.assertEqual(len(data.list_products()), 5)
            product = data.add_product("Test item", "Tests", 12.34, 2)
            self.assertEqual(product.price, 12.34)
            self.assertEqual(data.available_stock(product.id), 2)

            ok, _, order = data.checkout("user", [(product.id, 1)])
            self.assertTrue(ok)
            self.assertEqual(order.total, 12.34)
            self.assertEqual(data.available_stock(product.id), 1)

            ok, _, rejected = data.checkout("user", [(product.id, 2)])
            self.assertFalse(ok)
            self.assertIsNone(rejected)
            self.assertEqual(data.available_stock(product.id), 1)
            self.assertEqual(len(data.list_orders()), 1)
            with closing(sqlite3.connect(os.environ["EBAI_DB_PATH"])) as connection:
                line = connection.execute(
                    "SELECT product_name, unit_price_cents, quantity "
                    "FROM order_items WHERE order_id = ?",
                    (order.id,),
                ).fetchone()
            self.assertEqual(line, ("Test item", 1234, 1))

            check = (
                "from ebai import data; "
                "assert len(data.list_products()) == 6; "
                "assert data.available_stock(" + str(product.id) + ") == 1; "
                "assert len(data.list_orders()) == 1"
            )
            subprocess.run(
                [sys.executable, "-c", check],
                env=os.environ.copy(),
                check=True,
            )


if __name__ == "__main__":
    unittest.main()
