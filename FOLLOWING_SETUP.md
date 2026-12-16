# From your following

Personal, browser-stored daily selections; independent of shared Today's Brief.

## Reader connection

1. In your own X Developer app, enable OAuth 2.0 for a public **Native App** with read access. The Gazette uses `tweet.read users.read offline.access`; no write or DM permissions.
2. Add `https://thefrontiergazette.com/` as the exact callback URL, including trailing slash. Use `https://thefrontiergazette.com` as the website URL.
3. In Gazette → From your following → Connect X, enter this app's OAuth 2.0 Client ID and authorize your account on X. The API key, API key secret, and app-only Bearer Token are not substitutes for the Client ID. No client secret is accepted or needed by this public-client flow.
4. Build yesterday (up to 3 timeline pages / 300 posts plus the identity lookup). X charges the reader's own app. Set a spending limit in that app's Developer Console.
5. Summarize uses the reader's saved AI provider, without web/search tools, on up to 60 locally ranked candidates. No API requests occur simply by loading a page or revisiting a saved edition.

## Data boundaries

- Credentials are browser-local and unencrypted, not in shared-state.json, GitHub secrets, or the public brief.
- OAuth PKCE/state is verified; temporary verifier is session-scoped and removed after callback. Refresh-token rotation is saved locally.
- The Vercel function is a stateless HTTPS relay with explicit origin and endpoint allowlists. It does not persist or log tokens or posts. Provider requests have timeouts and no redirects.
- Every request brings the reader's token. No shared X credential is configured in Vercel.
- Editions are partitioned by X user ID, capped at 30 saved days on this browser. Clearing site storage clears them. Disconnect clears local Following data; other Gazette keys and analyses remain untouched.
- The relay's hosting usage belongs to the site owner; X and AI usage belong to the reader's own provider accounts. Vercel hosting is not guaranteed to remain free at scale.
- The 300-post cap is per collection, not a server-enforced monetary quota. Limited timeline coverage is labeled; provider timeline retention/access limits still apply. Replies, reposts, and the reader's own posts are excluded at retrieval; reply/repost references are also filtered during normalization. Legacy saved posts are filtered using their stored conversation ID before display or summarization. Quote posts remain eligible. There is no claim of complete historical coverage.
- Day boundaries use America/New_York and handle 23/25-hour DST days. Only yesterday can be newly collected; old days are read from browser storage.
- Ranking initially uses engagement adjusted for audience size, text substance, and release cues. These are heuristics, not a claim to know an author's historical engagement baseline. AI curates with source IDs validated against retrieved posts, merges repeated stories, and may return fewer than 15 items.

## Deployment

Production relay project: `gazette-following` in `Emir's projects`.
Public endpoint: `https://gazette-following-emir-s-projects-d703.vercel.app/api/following`.
Deploy only `api/following.js`, `following-core.js`, `vercel.json` to this Vercel project. It was deployed from files, not linked to Git, so future relay changes require a Vercel deployment.
GitHub Pages continues serving the main site. `following-config.js` contains the public endpoint, never a key. No external proxy or paid X request is used for connection tests.

Checks: `node scripts/test_following.cjs`, `node scripts/test_deep_dive.cjs`, and Python script tests. Real X authorization and timeline retrieval must be verified by the account owner after connecting their app; mocked tests alone do not prove live entitlement.
