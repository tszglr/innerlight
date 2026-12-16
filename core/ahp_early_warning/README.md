# AHP early warning intelligence indicator

Part of the Axiom Harmony Protocol (AHP), by Toshay Zeigler, InnerLight / God's Love for Us LLC.

It reads free, current cyber security sources, ties what it reads to what InnerLight
actually runs and uses, sets a warning level from 1 (Calm) to 4 (Severe), tightens
AHP's guard on its own in careful, undoable steps, and lists the bigger steps for the
founder, so protection is built before an attack instead of after one.

Python 3.11 or newer, standard library only. AHP's own lock (ahp_encryption) is not changed.

## Sources (all free)
CISA Known Exploited Vulnerabilities, OSV, FIRST EPSS, Have I Been Pwned breach list
(CC BY 4.0, credited on the founder page), CISA advisories, Axios news headlines,
abuse.ch ThreatFox (needs a free key; off until set).

## Settings
- EW_OFF=1 turns the whole thing off.
- EW_ABUSECH_KEY: the free abuse.ch key that turns ThreatFox on.
- EW_SKIP_SOURCES=axios,hibp turns single sources off.
- EW_USER_AGENT: name sent to the sources (default AHP-EarlyWarning/1.0).
- EW_SECRET: seal key for the saved file (falls back to AHP_DATA_SECRET, then ADMIN_KEY).
- EW_REQUIREMENTS: path to requirements.txt if not beside core/.

## Use
    python tools/run_early_warning.py test
    python tools/run_early_warning.py check ./ew_data requirements.txt

In the site, two lines beside the other plug-ins:

    from ahp_early_warning.plug import register_early_warning
    register_early_warning(app, globals())
