
import sqlite3
from pathlib import Path

import pandas as pd


RAW_PATH = Path("data/raw/paysim.csv")
OUTPUT_PATH = Path(
    "data/processed/graph/direct_relationship_history_steps_324_378.csv.gz"
)
DB_PATH = Path(
    "data/processed/graph/direct_relationship_history.sqlite"
)

CHUNK_SIZE = 250_000
TRAIN_END_STEP = 323
VALIDATION_END_STEP = 378

COLUMNS = ["step", "amount", "nameOrig", "nameDest"]


def create_database(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS relationships (
            account_a TEXT NOT NULL,
            account_b TEXT NOT NULL,
            a_to_b_count INTEGER NOT NULL DEFAULT 0,
            a_to_b_amount REAL NOT NULL DEFAULT 0,
            a_to_b_first_step INTEGER,
            a_to_b_last_step INTEGER,
            b_to_a_count INTEGER NOT NULL DEFAULT 0,
            b_to_a_amount REAL NOT NULL DEFAULT 0,
            b_to_a_first_step INTEGER,
            b_to_a_last_step INTEGER,
            PRIMARY KEY (account_a, account_b)
        )
    """)
    connection.commit()


def get_prior_relationship(connection, sender, receiver):
    account_a, account_b = sorted((sender, receiver))

    row = connection.execute("""
        SELECT
            a_to_b_count, a_to_b_amount,
            a_to_b_first_step, a_to_b_last_step,
            b_to_a_count, b_to_a_amount,
            b_to_a_first_step, b_to_a_last_step
        FROM relationships
        WHERE account_a = ? AND account_b = ?
    """, (account_a, account_b)).fetchone()

    if row is None:
        return {
            "previous_forward_count": 0,
            "previous_forward_amount": 0.0,
            "previous_reverse_count": 0,
            "previous_reverse_amount": 0.0,
            "previous_total_count": 0,
            "previous_total_amount": 0.0,
            "previous_first_step": None,
            "previous_last_step": None,
            "previous_relationship_direction": "no_prior_relationship",
        }

    if sender == account_a:
        forward = row[0:4]
        reverse = row[4:8]
    else:
        forward = row[4:8]
        reverse = row[0:4]

    forward_count, forward_amount, forward_first, forward_last = forward
    reverse_count, reverse_amount, reverse_first, reverse_last = reverse

    total_count = forward_count + reverse_count
    total_amount = forward_amount + reverse_amount

    first_steps = [x for x in (forward_first, reverse_first) if x is not None]
    last_steps = [x for x in (forward_last, reverse_last) if x is not None]

    if forward_count and reverse_count:
        direction = "bidirectional"
    elif forward_count:
        direction = "sender_to_receiver"
    elif reverse_count:
        direction = "receiver_to_sender"
    else:
        direction = "no_prior_relationship"

    return {
        "previous_forward_count": forward_count,
        "previous_forward_amount": forward_amount,
        "previous_reverse_count": reverse_count,
        "previous_reverse_amount": reverse_amount,
        "previous_total_count": total_count,
        "previous_total_amount": total_amount,
        "previous_first_step": min(first_steps) if first_steps else None,
        "previous_last_step": max(last_steps) if last_steps else None,
        "previous_relationship_direction": direction,
    }


def update_relationship(connection, sender, receiver, amount, step):
    account_a, account_b = sorted((sender, receiver))

    if sender == account_a:
        prefix = "a_to_b"
    else:
        prefix = "b_to_a"

    connection.execute(f"""
        INSERT INTO relationships (
            account_a, account_b,
            {prefix}_count, {prefix}_amount,
            {prefix}_first_step, {prefix}_last_step
        )
        VALUES (?, ?, 1, ?, ?, ?)
        ON CONFLICT(account_a, account_b) DO UPDATE SET
            {prefix}_count = {prefix}_count + 1,
            {prefix}_amount = {prefix}_amount + excluded.{prefix}_amount,
            {prefix}_last_step = excluded.{prefix}_last_step
    """, (account_a, account_b, amount, step, step))


def process_complete_step(connection, group, collect_evidence):
    evidence = []

    # Phase 1: read historical state before this step.
    if collect_evidence:
        for row in group.itertuples(index=False):
            sender = row.nameOrig
            receiver = row.nameDest

            if sender.startswith("M") or receiver.startswith("M"):
                prior = {
                    "previous_forward_count": 0,
                    "previous_forward_amount": 0.0,
                    "previous_reverse_count": 0,
                    "previous_reverse_amount": 0.0,
                    "previous_total_count": 0,
                    "previous_total_amount": 0.0,
                    "previous_first_step": None,
                    "previous_last_step": None,
                    "previous_relationship_direction": "merchant_interaction",
                }
            else:
                prior = get_prior_relationship(
                    connection, sender, receiver
                )

            evidence.append({
                "step": int(row.step),
                "amount": float(row.amount),
                "nameOrig": sender,
                "nameDest": receiver,
                **prior,
            })

    # Phase 2: update history after all transactions were evaluated.
    for row in group.itertuples(index=False):
        sender = row.nameOrig
        receiver = row.nameDest

        if sender.startswith("M") or receiver.startswith("M"):
            continue

        update_relationship(
            connection,
            sender,
            receiver,
            float(row.amount),
            int(row.step),
        )

    return evidence


def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(RAW_PATH)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    connection = sqlite3.connect(DB_PATH)
    create_database(connection)

    pending = pd.DataFrame(columns=COLUMNS)
    output_rows = 0
    history_rows = 0
    evidence_frames = []

    try:
        for chunk in pd.read_csv(
            RAW_PATH,
            usecols=COLUMNS,
            chunksize=CHUNK_SIZE,
        ):
            combined = pd.concat([pending, chunk], ignore_index=True)

            # Keep the last step pending because the next chunk
            # may contain additional transactions from that step.
            last_step = int(combined["step"].iloc[-1])
            complete = combined[combined["step"] < last_step]
            pending = combined[combined["step"] == last_step].copy()

            for step, group in complete.groupby("step", sort=True):
                step = int(step)

                if step <= TRAIN_END_STEP:
                    process_complete_step(
                        connection, group, collect_evidence=False
                    )
                    history_rows += len(group)

                elif step <= VALIDATION_END_STEP:
                    rows = process_complete_step(
                        connection, group, collect_evidence=True
                    )
                    evidence_frames.append(pd.DataFrame(rows))
                    output_rows += len(rows)

                else:
                    # No need to process steps after validation.
                    break

            connection.commit()

            print(
                f"Processed through step {last_step}; "
                f"validation rows collected: {output_rows:,}"
            )

            if last_step > VALIDATION_END_STEP:
                break

        # Process the final pending step if it belongs to validation.
        if not pending.empty:
            step = int(pending["step"].iloc[0])

            if step <= TRAIN_END_STEP:
                process_complete_step(
                    connection, pending, collect_evidence=False
                )
                history_rows += len(pending)

            elif step <= VALIDATION_END_STEP:
                rows = process_complete_step(
                    connection, pending, collect_evidence=True
                )
                evidence_frames.append(pd.DataFrame(rows))
                output_rows += len(rows)

            connection.commit()

        result = pd.concat(evidence_frames, ignore_index=True)

        assert output_rows == 980_416, (
            f"Expected 980416 validation rows, got {output_rows}"
        )
        assert result["step"].is_monotonic_increasing

        result.to_csv(
            OUTPUT_PATH,
            index=False,
            compression="gzip",
        )

        print("\nDirect relationship history generated.")
        print("Training transactions processed:", f"{history_rows:,}")
        print("Validation transactions:", f"{output_rows:,}")
        print(
            "Transactions with prior relationship:",
            int((result["previous_total_count"] > 0).sum()),
        )
        print(
            "Transactions without prior relationship:",
            int((result["previous_total_count"] == 0).sum()),
        )
        print(
            "Output:", OUTPUT_PATH
        )
        print("All integrity checks passed.")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
