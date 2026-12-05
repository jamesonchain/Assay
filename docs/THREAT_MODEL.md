# Threat model

Assay is an evidence tool, not a secure attestation system.

A provider could spot repeated audit prompts, identify unusual request formatting, serve the real model only to auditors, cheat only at peak hours, or return special outputs for a known prompt set. Assay randomizes prompt order and sampling and can use a hidden pool, but it does not stop these attacks yet.

It also does not hide the fact that an audit is happening, prove hardware identity, or prevent a compromised reference endpoint from shaping the result.

The Solana signer is the Assay operator. An attestation does not make the measurement true. It only makes the submitted record public and harder to alter without detection.

The gateway can route to a provider with a recent consistent audit. It cannot observe whether the provider changes its model after the audit. x402 proves payment processing. It does not prove model execution. Payment goes to the gateway operator, and provider payouts are outside this project.

