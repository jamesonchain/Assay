# Limits

Assay cannot prove that a provider serves a particular model. It can only report whether outputs are consistent with a reference under one test setup.

There is no universal threshold. A reference is a trust choice. Noise differs between hardware and engines. Subtle swaps such as 8 bit or fp8 are harder to detect. Small samples can miss a difference. A pass does not prove the model is the same.

The reference can be wrong. Prompts can be leaked. A provider can detect audit traffic, serve the claimed model only to auditors, or change behavior at peak hours. The threat model documents these cases.

