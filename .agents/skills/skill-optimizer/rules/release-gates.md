---
name: release-gates
description: Evidence to check before recommending a skill update
---

# Release checks

- Hold changes that regress a critical scenario or leave a required criterion with no successes. Record missing evidence as unverified.
- Compare improvements against the previous revision and the no-skill control. Explain any added reading cost. Limit conclusions to the models and tasks exercised.
- Check local links, installation, and the applicable automated tests. Include the dated matrix, observed results, unresolved cases and reproduction commands in the review.
- Identify cases to rerun after a model or tool change. Link existing follow-up issues where relevant.
