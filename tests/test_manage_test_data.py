import sys
import argparse
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from manage_test_data import (
    ACCOUNT_COUNT,
    WORKLOADS_PER_ACCOUNT,
    build_payload,
    make_test_email,
    parser,
    validate_database_target,
)
from app.workload_records import table_for, validate


class TestDataGeneratorTests(unittest.TestCase):
    def test_generates_ten_accounts_and_one_hundred_valid_workloads(self):
        run_id = str(uuid4())
        emails = [make_test_email(run_id, number) for number in range(1, ACCOUNT_COUNT + 1)]
        payloads = [
            build_payload(run_id, account, workload)
            for account in range(1, ACCOUNT_COUNT + 1)
            for workload in range(WORKLOADS_PER_ACCOUNT)
        ]

        self.assertEqual(len(emails), 10)
        self.assertEqual(len(set(emails)), 10)
        self.assertTrue(all(email.endswith("@example.test") for email in emails))
        self.assertEqual(len(payloads), 100)
        self.assertTrue(all(table_for(validate(payload)["subtype"].split(" ")[0]) == "teaching_workloads"
                            for payload in payloads))

    def test_non_staging_target_requires_explicit_opt_in(self):
        args = argparse.Namespace(
            confirm_production_db=None,
            confirm_production_host=None,
            allow_production=False,
        )
        with patch("manage_test_data.settings.DB_NAME", "cs361_db"), \
                patch("manage_test_data.settings.DB_HOST", "db.example.test"):
            with self.assertRaisesRegex(RuntimeError, "non-staging database"):
                validate_database_target(args)

    def test_staging_target_needs_no_override(self):
        args = argparse.Namespace(
            allow_production=False,
        )
        with patch("manage_test_data.settings.DB_NAME", "frws_staging"), \
                patch("manage_test_data.settings.DB_HOST", "staging.example.test"):
            validate_database_target(args)

    def test_non_staging_database_requires_exact_name_and_host_confirmation(self):
        args = argparse.Namespace(
            allow_production=True,
            confirm_production_db="cs361_db",
            confirm_production_host="db.example.test",
        )
        with patch("manage_test_data.settings.DB_NAME", "cs361_db"), \
                patch("manage_test_data.settings.DB_HOST", "db.example.test"):
            validate_database_target(args)

    def test_non_staging_database_rejects_mismatched_target_confirmation(self):
        args = argparse.Namespace(
            allow_production=True,
            confirm_production_db="other_db",
            confirm_production_host="db.example.test",
        )
        with patch("manage_test_data.settings.DB_NAME", "cs361_db"), \
                patch("manage_test_data.settings.DB_HOST", "db.example.test"):
            with self.assertRaisesRegex(RuntimeError, "DB confirmation"):
                validate_database_target(args)

    def test_seed_command_needs_no_database_confirmation_arguments(self):
        args = parser().parse_args(["seed"])
        self.assertEqual(args.command, "seed")

    def test_production_seed_requires_explicit_opt_in_and_confirmation(self):
        args = parser().parse_args([
            "seed", "--allow-production",
            "--confirm-production-db", "cs361_db",
            "--confirm-production-host", "db.example.test",
        ])
        self.assertTrue(args.allow_production)
        self.assertEqual(args.confirm_production_db, "cs361_db")


if __name__ == "__main__":
    unittest.main()
