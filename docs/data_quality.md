# Data quality observations

This is a point-in-time audit, not a guarantee about future imports. Snapshot `20261228T102629Z-add2ab10` was checked using its raw source files and normalized tables. The user-supplied season label was `2026-27`; it was not independently verified. Bootstrap was fetched at 2026-12-28 10:26:30.135598 UTC and fixtures at 10:26:30.733961 UTC. The associated sealed capture `20261228T104210Z-2e0da0e4` was used for history eligibility observations.

- The snapshot contains 691 players, 20 teams, 4 positions, 38 events and 380 fixtures. Player and fixture IDs have no duplicates. The capture has 11,327 player-fixture rows with no duplicate `(season, player, fixture)` keys.
- Availability probability is missing for 251 players. Missing means unknown, not zero or proof of injury. Observed cumulative expected goals and assists were present for all 691 players in this snapshot; these are historical source statistics, not predictions.
- No fixture lacked an event or kickoff in this snapshot. Scores were missing for 210 fixtures, consistent with matches not yet played; missing scores must not be interpreted as 0–0.
- 170 fixtures were marked finished; 10 of those belonged to a gameweek not yet marked checked and therefore awaited review under the project's conservative eligibility rule. The source may still revise published data.
- Five players had no eligible history rows in the associated capture. Each had one GW17 history row with zero minutes, excluded because the event had not yet been checked. This does not establish injury, fitness or absence of earlier career history.

The app validates snapshot integrity and reports current counts from its selected local snapshot; it does not automatically import data, assess fitness or prove past feature availability. Availability for retrospective evaluation requires the separate point-in-time capture and checked deadline evidence. Source terms and redistribution rights remain unverified; raw data stays outside Git.
