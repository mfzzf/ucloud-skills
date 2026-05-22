# DeleteUMInferAPIKey

Permanently delete a UMInfer / ModelVerse API key. **Irreversible** — any service still using the key starts getting auth errors immediately.

## Required params

| Key | Type | Notes |
|---|---|---|
| `ProjectId` | string | Mandatory for sub-accounts; always pass it. |
| `KeyId`     | string | The `uminferapikey-...` id (NOT the plaintext `Key`). Look it up via `ListUMInferAPIKey`. |

## Example

```bash
./scripts/ucloud_call.py DeleteUMInferAPIKey \
  ProjectId=org-xxxxxxxx \
  KeyId=uminferapikey-xxxxxxxxxxxx
```

Dry-run first if you're scripting against multiple keys:

```bash
./scripts/ucloud_call.py --dry-run DeleteUMInferAPIKey \
  ProjectId=org-xxxxxxxx KeyId=uminferapikey-xxxxxxxxxxxx
```

## Sample response (shape only)

```json
{
  "Action":    "DeleteUMInferAPIKeyResponse",
  "RetCode":   0,
  "UminferID": "uminferapikey-xxxxxxxxxxxx"
}
```

> Note the response field is `UminferID` (capitalization quirk), not `KeyId`.

## Safer-delete recipe

For batch cleanup, list-then-confirm-then-delete instead of guessing ids:

```bash
# 1. find the keys you mean
./scripts/ucloud_call.py ListUMInferAPIKey ProjectId=org-xxxxxxxx \
  | jq -r '.Data[] | select(.Name | test("retired|temp")) | "\(.KeyId)\t\(.Name)"'

# 2. eyeball the list, then delete one at a time
./scripts/ucloud_call.py DeleteUMInferAPIKey \
  ProjectId=org-xxxxxxxx KeyId=uminferapikey-...
```

## Notes

- No "disable" verb in this API — disabling is done via `ModelverseDisabled=1` / `SandBoxDisabled=1` on a Modify call (or the console). Delete is the nuclear option.
- A deleted `KeyId` cannot be recreated; new keys always get a fresh id.
- If you get `RetCode 299` IAM error, the `ProjectId` is wrong or you don't own this key under that project — re-check with `ListUMInferAPIKey`.
