# faro-access — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Sessions
Faro access sessions expire after 22 minutes idle or 6 hours absolute, whichever occurs first.

## Roles
Auditors have read-only access to the event journal; operators may restart workers but cannot alter audit history.

## Tokens
Machine tokens are scoped to one service and rotate every 27 days. Never put them in repository history.

## Recovery
Recovery uses a one-time code, expires in 8 minutes and cannot be reused after success.

## Logs
Log authentication outcome and a pseudonymous subject ID, never the secret or recovery code.

## Revocation
Role removal invalidates active sessions within 40 seconds; do not wait for idle expiry.

## Approval
Privilege elevation requires approval from two distinct authorized reviewers, with a 30-minute duration.

## Rate
Limit attempts to 8 per 10 minutes per account; response text must not reveal whether an account exists.

