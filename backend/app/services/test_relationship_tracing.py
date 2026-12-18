
from relationship_tracing import trace_two_hop_relationships


def main():
    source_account = "C1636588948"

    print("========== TWO-HOP RELATIONSHIP TRACE ==========")
    print(f"Source account: {source_account}")

    paths = trace_two_hop_relationships(
        source_account=source_account,
        limit=20,
    )

    print(f"\nPaths found: {len(paths)}")

    for index, path in enumerate(paths, start=1):
        print(f"\n--- Path {index} ---")

        print(
            f"{path['source_account']} "
            f"--[{path['first_transaction_id']}]--> "
            f"{path['bridge_account']}"
        )

        print(
            f"{path['bridge_account']} "
            f"--[{path['second_transaction_id']}]--> "
            f"{path['destination_account']}"
        )

        print(
            f"First transaction: step={path['first_step']}, "
            f"type={path['first_transaction_type']}, "
            f"amount={path['first_amount']}"
        )

        print(
            f"Second transaction: step={path['second_step']}, "
            f"type={path['second_transaction_type']}, "
            f"amount={path['second_amount']}"
        )


if __name__ == "__main__":
    main()
