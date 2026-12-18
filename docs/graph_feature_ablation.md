# Historical Graph Feature Ablation — FraudEx

## Objective
Evaluate whether historical account-level graph features improve the existing XGBoost fraud classifier.

## Experimental setup
- Training sample: 895,634 transactions, including all 3,643 frauds.
- Validation: 980,416 transactions, including 564 frauds.
- Identical training sample and validation rows across experiments.
- Identical XGBoost hyperparameters and preprocessing.
- Operating threshold selected on validation data to achieve at least 90% recall.
- Graph features calculated using completed historical time steps.

## Results

| Configuration | Average Precision | Precision | Recall | F1 | False Positives |
|---|---:|---:|---:|---:|---:|
| Baseline | 0.886613 | 0.503469 | 0.900709 | 0.645900 | 501 |
| All 12 graph features | 0.881565 | 0.505976 | 0.900709 | 0.647959 | 496 |
| Receiver history (3) | 0.883132 | 0.488932 | 0.900709 | 0.633812 | 531 |
| Selected graph (5) | 0.881515 | 0.498528 | 0.900709 | 0.641819 | 511 |

## Conclusion
The baseline model achieved the highest Average Precision. Adding historical graph features did not improve overall fraud-ranking performance in these experiments.

The all-12 configuration produced five fewer false positives at the selected operating point, but this small threshold-specific difference is insufficient to establish a meaningful overall improvement.

The baseline XGBoost model is retained as the primary tabular classifier. Graph analytics will be developed as a complementary investigation and relationship-analysis component.

## Limitations
- Results are based on the PaySim synthetic transaction dataset.
- Only one controlled training-sampling seed was evaluated.
- No statistical significance testing was performed.
- These results do not establish that graph neural networks or other graph-based approaches are ineffective.
- No real-world banking generalization claim is made.