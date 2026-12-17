# AHP Integration Language

Part of the Axiom Harmony Protocol (AHP), by Toshay Zeigler, InnerLight / God's Love for Us LLC.

AHP's encryption generates the language that every other system uses to connect to it. A system that wants to work with AHP does not get a fixed public format to copy. It gets a signed charter, made only for it, and its whole working vocabulary comes from the keys:

- **Charter:** a signed, self-checking document that names the partner, its keys, the suites it may use, the limits and the code it must run. Its id is the hash of its contents, and its name is three spoken words made from that hash.
- **Generated words:** every field name, message kind and handshake step is a pronounceable word generated from key material. The greeting words come from the charter. After the greeting, each session, each direction and each block of messages (an epoch) gets a fresh vocabulary from that session's secret, so the language keeps changing and no two partners or sessions share one.
- **Greeting:** a hybrid handshake that joins a post-quantum key exchange (ML-KEM-1024) with X25519 and signs with ML-DSA-87 together with Ed25519 (suite AHP-H1). Partners that cannot yet use the post-quantum parts may use a classical doorway suite (AHP-D1) until a date written into their charter, after which it closes by itself. Every key is bound to the whole transcript, so removing the stronger suite from the offer is caught and refused.
- **Messages:** AES-256-GCM with a separate key, nonce and commitment value for every message, a keyed gate tag checked before any decryption, a replay window, padding to fixed sizes, random harmless extra fields, shuffled field order, and old keys wiped as each epoch ends.
- **Generated kit:** for each partner, AHP writes the charter, a Python adapter (with a self-check that refuses to run if its code was changed), a JavaScript adapter, JSON Schema for the greeting, tool descriptions for automated agents, a cryptography bill of materials (CycloneDX 1.6), test vectors including messages that must be refused, and a guide.

The generated words are a changing language laid on top of proven building blocks. They are not a lock by themselves: the security comes from the standard algorithms underneath. An outside security review is needed before this protects real people's data.

## Try it

```
python run_language.py demo
python run_language.py test
```

Needs Python 3.11 or newer and the `cryptography` package, version 45 or newer.

## Files

- `ahp_language/protocol_core.py`: the whole wire protocol (copied unchanged into every Python adapter)
- `ahp_language/charter.py`: issuing and checking charters
- `ahp_language/generate.py`: writing a partner's kit
- `ahp_language/endpoint.py`: AHP's HTTP side (`POST /ahp-il/greet`, `POST /ahp-il/frame`)
- `ahp_language/templates/`: adapter templates
- `tests/test_language.py`: 33 checks, including tampering, replays, downgrades, expired charters, a closed doorway, fuzzing, and Python and JavaScript talking to AHP over HTTP

## Known limits

- The JavaScript adapter speaks the doorway suite (AHP-D1) only for now. Its post-quantum path needs Node 24.7 or newer and has not been tested yet.
- Not yet reviewed by an outside security firm.
