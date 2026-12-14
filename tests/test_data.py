"""Storage, analytics, state-sync, and Reflex Cloud config checks for Ebai."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class SqliteStorageTests(unittest.TestCase):
    def test_persistence_revision_analytics_and_checkout_atomicity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            os.environ["EBAI_DB_PATH"] = str(Path(directory) / "ebai.db")
            from ebai import data

            # Seeded state & revision check.
            products, orders, sales, rev0 = data.snapshot()
            self.assertEqual(len(products), 5)
            self.assertEqual(len(orders), 0)
            self.assertEqual(len(sales), 0)
            self.assertGreaterEqual(rev0, 1)

            # Adding a product bumps revision and formats currency.
            product = data.add_product("Test item", "Tests", 12.34, 2)
            self.assertEqual(product.price, 12.34)
            self.assertEqual(product.price_display, "12.34")
            self.assertEqual(data.available_stock(product.id), 2)
            rev1 = data.get_revision()
            self.assertEqual(rev1, rev0 + 1)

            # Atomic checkout deducts stock, records order + sales, and bumps revision.
            ok, _, order = data.checkout("user", [(product.id, 1)])
            self.assertTrue(ok)
            self.assertIsNotNone(order)
            assert order is not None
            self.assertEqual(order.total, 12.34)
            self.assertEqual(order.total_display, "12.34")
            self.assertEqual(data.available_stock(product.id), 1)
            self.assertEqual(data.get_revision(), rev1 + 1)

            # Oversell attempt rolls back cleanly without changing stock or revision.
            rev_before_reject = data.get_revision()
            ok, _, rejected = data.checkout("user", [(product.id, 2)])
            self.assertFalse(ok)
            self.assertIsNone(rejected)
            self.assertEqual(data.available_stock(product.id), 1)
            self.assertEqual(len(data.list_orders()), 1)
            self.assertEqual(data.get_revision(), rev_before_reject)

            # Analytics aggregation & single-connection snapshot consistency.
            snap_products, snap_orders, snap_sales, snap_rev = data.snapshot()
            self.assertEqual(len(snap_products), 6)
            self.assertEqual(len(snap_orders), 1)
            self.assertEqual(len(snap_sales), 1)
            self.assertEqual(snap_sales[0].product_name, "Test item")
            self.assertEqual(snap_sales[0].units_sold, 1)
            self.assertEqual(snap_sales[0].revenue, 12.34)
            self.assertEqual(snap_rev, rev_before_reject)

            with closing(sqlite3.connect(os.environ["EBAI_DB_PATH"])) as connection:
                line = connection.execute(
                    "SELECT product_name, unit_price_cents, quantity "
                    "FROM order_items WHERE order_id = ?",
                    (order.id,),
                ).fetchone()
            self.assertEqual(line, ("Test item", 1234, 1))

            # Cross-process persistence check.
            check = (
                "from ebai import data; "
                "assert len(data.list_products()) == 6; "
                "assert data.available_stock(" + str(product.id) + ") == 1; "
                "assert len(data.list_orders()) == 1; "
                "assert len(data.list_product_sales()) == 1"
            )
            subprocess.run(
                [sys.executable, "-c", check],
                env=os.environ.copy(),
                check=True,
            )


class CloudConfigTests(unittest.TestCase):
    def test_reflex_cloud_config_is_valid_for_reflex_hosting_cli(self) -> None:
        from reflex_cli.core.config import Config

        root = Path(__file__).resolve().parent.parent
        pyproject_path = root / "pyproject.toml"
        cloud_path = root / "cloud.yml"
        self.assertTrue(pyproject_path.exists(), "pyproject.toml must exist")
        self.assertTrue(cloud_path.exists(), "cloud.yml must exist")
        cfg = Config.from_toml(pyproject_path)
        self.assertEqual(cfg.name, "ebai-inventory")
        self.assertTrue(cfg.include_db)
        self.assertEqual(cfg.vmtype, "c1m1")
        self.assertEqual(cfg.regions, {"sin": 1})


if __name__ == "__main__":
    unittest.main()
