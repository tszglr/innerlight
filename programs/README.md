# InnerLight programs, each on its own

Every part of InnerLight is becoming its own program that can run by itself,
and also together with the others in one site. The live site does not use
these yet. Each part is switched over later, one at a time, only with the
founder's yes. Built for Toshay Zeigler, founder of InnerLight
(God's Love for Us LLC).

| Folder | Program | Check it by itself |
|---|---|---|
| ahp | Axiom Harmony Protocol (main lock and Omega lock) | `python -m ahp check` |
| storage | Storage home and the shared live-state store | `python -m il_storage` |
| signin | Founder sign-in and team access links | `python -m il_signin` |
| shield | Shield, lawful active defense, with the tamper-evident evidence file | `python -m il_shield` |
| testmark | Test-person marking for the Crisis Test Lab | `python -m il_testmark` |
| phone_alert | Phone alert (call and Pushover) | `python -m phone_alert` |
| exigent | Exigent engine, switched off | `python -m exigent` |
| dispatch | Dispatch money engine, switched off | `python -m dispatch` |
| front_hall | All of them running together in one site | `python run_together.py check` |

Run each command from inside that program's folder. Each program also has
its own checks (`python -m unittest discover -s tests -t .`), including a
check that loads the live site's own code beside it and compares the two,
both ways.

Rules copied byte for byte from the live site, so they cannot drift:
the AHP lock and save codes, the Omega lock and sharing, the phone alert,
and the Exigent and Dispatch engines.

Everything here stays open for research and development.
