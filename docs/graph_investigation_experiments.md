# Graph Investigation Experiments — FraudEx

## Objective

Evaluate whether transaction-network structures provide useful complementary evidence for fraud investigation, independently of the primary XGBoost classifier.

## Experimental safeguards

- Fraud labels were excluded from graph structure discovery and candidate selection.
- Customer-to-merchant interactions were excluded from customer relationship experiments.
- Chronological ordering was preserved.
- Validation and test were not used to select training bridge candidates.
- Fraud labels were used only for post-hoc evaluation.

## Findings

### 1. Shared receiver activity

Validation contained 177,392 shared customer receivers. However, transactions in shared receiver-step groups had a fraud rate of 0.046462%, compared with the customer-to-customer baseline of 0.086383%.

This pattern was not a useful positive fraud signal.

### 2. Direct relationship history

No repeated customer-to-customer unordered account pairs were observed in the audited training, validation, or test periods. Direct repeated relationships therefore offered no useful recurring relationship evidence in this dataset.

### 3. Exploratory two-hop paths

An exploratory experiment identified 121 chronological two-hop paths using candidates selected from the full validation period. This selection involved future validation activity and cannot establish predictive generalization.

Only one path contained a fraud-labelled transaction. The result is too small to support a fraud association.

### 4. Frozen training bridge candidates

A leakage-free discovery process identified 580 customer accounts with both incoming and outgoing activity during training.

When these candidates were evaluated in validation:

- 392 were active, all as receivers.
- 188 were inactive.
- None had outgoing customer-to-customer activity.
- No chronological two-hop paths were found.

In test:

- 336 were receiver-only.
- 244 were inactive.
- None had outgoing customer-to-customer activity.

### 5. Account-role transition

All 580 training bridge candidates had both roles during training. None had outgoing customer-to-customer activity in validation or test.

This is a descriptive characteristic of the audited PaySim data, not evidence of fraud.

## Conclusion

The tested shared-receiver, repeated-relationship, and frozen-candidate two-hop patterns did not demonstrate reliable predictive value.

FraudEx will retain XGBoost as its primary tabular fraud classifier. Graph functionality will focus on transaction-centered investigation, account history, connected-account evidence, and traceable chronological relationships rather than unsupported graph risk scores.

All conclusions are limited to the synthetic PaySim dataset and require independent validation before any real-world banking claims.