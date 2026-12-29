# Architecture and trust boundaries

## Matching

After a new report commits, the matching task compares open, visible, non-sample reports from other accounts. Candidates must be the opposite report type and the same category. The found date can be one day earlier than the lost date to allow for uncertainty, or up to 30 days later.

| Signal | Points |
| --- | --- |
| Same named town | 30 |
| Same colour, ignoring case | 25 |
| Event dates | 20 minus two per day apart, floored at zero |
| Shared title and description terms | 10 per distinct shared term, capped at 25 |

Scores of 60 or above create two directional suggestions and notify both accounts. Each report shows up to eight open suggestions. A unique pair constraint avoids duplicate notifications on task retries. The score is a ranking heuristic, not a probability. Matching is text-based and does not analyse the images.

## Claim lifecycle

| Action | Who can do it | Result |
| --- | --- | --- |
| Respond | Another signed-in account | One pending response per report and applicant |
| Decline | Reporter | Individual response declined |
| Approve | Reporter | Listing reserved, other pending claims declined, private handover opened |
| Cancel approval | Reporter | Previous approval withdrawn, chat access revoked and listing reopened |
| Mark returned | Reporter | Listing returned and chat read-only |
| Close | Reporter | Open listing closed, pending claims declined |
| Hide or restore | Staff | Public access and chat disabled or restored according to the underlying state |

Each decision locks the report inside a transaction on PostgreSQL. A partial unique constraint prevents multiple approved or returned claims. Claimants cannot resubmit after cancellation or rejection on that same listing. A lost listing and a found listing remain independent, even when suggested as a pair.

The private answer is available to the reporter. The handover field is visible to the reporter and the approved or returned participant. Revocation cannot erase details someone has already seen. Activity records store action, actor, report, claim reference and time. The staff view shows 50 events per page. These records are ordinary database records, not a tamper-proof log.

## REST API

The JSON API is intentionally read-only. State changes use authenticated Django forms and CSRF-protected POST requests. The serializer allowlist excludes owners, verification questions, answers, handover details and chat.

```sh
curl 'http://127.0.0.1:8000/api/reports/?kind=Lost&town=Kandy&category=Bags'
```

The list endpoint returns 20 items per page, with count, next, previous and results. Supported query parameters are q, town, kind, category, sort and page. Use sort=oldest or sort=date. The default order is newest publication first. Use GET /api/reports/{uuid}/ for a public detail. Reserved, hidden, closed and returned reports are excluded.

## Chat

The client posts messages through Django. After commit, Channels sends a refresh signal to authenticated participants. The socket checks membership and rejects incoming message content. The browser fetches escaped chat fragments through a session-authorized HTTP request and periodically checks for missed updates. The most recent 100 messages are displayed. Messages are stored in the application database. Chat is access-controlled without end-to-end encryption.

## Data handling

The server re-encodes still JPEG, PNG and WebP uploads up to 4 MB and 12 megapixels each. It removes embedded metadata and serves photos through report visibility checks. Text and faces visible in the pixels are still public. Users should keep one distinctive detail out of the listing. The map includes 15 named town centres. Other locations appear only in the grid.
