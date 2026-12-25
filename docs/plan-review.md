# Plan review

The plan's Part 13 takes precedence for AI and cost decisions. Novus is a browser PWA. Native apps, direct messages, voice chat and advanced teammate matching are listed as future work.

## Implementation and verification

| Area | Current state |
| --- | --- |
| Accounts and privacy | Implemented. School verification needs SMTP and a school domain. |
| Sources | Scheduled adapters and optional Reddit OAuth. Reddit requires approved access and configuration. |
| Matching | Keyword fallback and optional local embeddings. Enable embeddings and measure quality on real data before claiming semantic accuracy. |
| Originality | User-triggered GitHub and visible Novus proposal title comparison. Title similarity cannot establish novelty. |
| Proposals | Template and optional BYOK generation, validation retry and calculated feasibility. Selected public matches are supplied to AI. |
| Community | Labs, channels, moderation, squads, leaderboard and optional push. Push requires VAPID keys. |
| Accessibility | Reduced motion, contrast and text size settings, Playwright, axe and Lighthouse. Manual keyboard and slow-network testing remain. |
| Deployment | Docker Compose and configurable Caddy site address. Public DNS, HTTPS, production secrets and institutional review remain. |
| Evaluation | Worksheet and demo script provided. Real participants and results remain outstanding. |

## External work

Validate at least 100 real records in each of Issues, Releases and Papers, including working links and source permissions. Verify SMTP, external AI, authorized store access, push delivery and embedding performance with real credentials and infrastructure. Record results without inventing participants or measurements.

The local source check returned HTTP 200 for 326 Issue source links, 117
Release links and 104 outside Paper links. The Issue number counts source links,
which may include multiple reports for one Issue. Other responses included
403, 405, unresolved hosts and network errors. A successful HEAD response
does not establish content accuracy or permission to reuse it.

The local backend run passed 28 unit tests and the integration smoke test.
Combined statement coverage was 62%, above the plan's 60% target. CI now
enforces that threshold. Playwright and axe passed on the local stack.

Run `scripts/check-source-links.py` in the API container to repeat the check.
The script supports `--kind issue|release|paper` and follows validated public
redirects. The [captioned local demo](novus-demo.webm) shows the main browsing
and proposal workflow. It is silent and contains no evaluation results.

## Five-minute demonstration

1. 30 seconds on the problem of finding feasible student ideas.
2. 90 seconds on an Issue, source links, solution labels and similar projects.
3. 60 seconds generating and saving a constrained Proposal.
4. 60 seconds visiting a Lab and using invisible mode and the Channel Hall toggle.
5. 30 seconds on architecture, tests and Docker startup.
6. 30 seconds on measured evaluation results and limitations. If evaluation has not happened, state that clearly.
