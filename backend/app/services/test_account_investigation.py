
from account_investigation import (
    get_account_summary,
    get_account_transactions,
    get_connected_accounts,
)


def main():
    account_id = "C1000000639"

    print("========== ACCOUNT SUMMARY ==========")
    summary = get_account_summary(account_id)
    print(summary)

    print("\n========== OUTGOING TRANSACTIONS ==========")
    outgoing = get_account_transactions(
        account_id, "outgoing", limit=10
    )
    for transaction in outgoing:
        print(transaction)

    print("\n========== INCOMING TRANSACTIONS ==========")
    incoming = get_account_transactions(
        account_id, "incoming", limit=10
    )
    for transaction in incoming:
        print(transaction)

    print("\n========== CONNECTED ACCOUNTS ==========")
    connected = get_connected_accounts(account_id, limit=10)
    for account in connected:
        print(account)


if __name__ == "__main__":
    main()
