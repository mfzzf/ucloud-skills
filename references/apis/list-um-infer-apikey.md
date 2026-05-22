# ListUMInferAPIKey

List all UMInfer / ModelVerse API keys under a project.

## Required params

- `ProjectId` — project to list under. Mandatory for sub-accounts; main accounts may omit it but UCloud's IAM typically still requires it. Get via `GetProjectList`.

## Optional params

| Key | Type | Default | Notes |
|---|---|---|---|
| `Offset` | int | 0 | pagination start |
| `Limit` | int | 20 | max 100 |
| `ModelverseDisabled` | int | — | filter: 0 enabled, 1 disabled |
| `SandBoxDisabled` | int | — | filter: 0 enabled, 1 disabled |

## Example

```bash
./scripts/ucloud_call.py ListUMInferAPIKey ProjectId=org-xxxxxxxx Limit=100
```

Or with `UCLOUD_PROJECT_ID` exported, the helper auto-attaches it:

```bash
export UCLOUD_PROJECT_ID=org-xxxxxxxx
./scripts/ucloud_call.py ListUMInferAPIKey Limit=100
```

Filter to just the Key + Name with jq:

```bash
./scripts/ucloud_call.py ListUMInferAPIKey \
  | jq '.Data[] | {Name, KeyId, Status, ModelverseDisabled, SandBoxDisabled}'
```

## Sample response (shape only, all secrets redacted)

```json
{
  "Action": "ListUMInferAPIKeyResponse",
  "RetCode": 0,
  "TotalCount": 2,
  "Data": [
    {
      "KeyId":              "uminferapikey-xxxxxxxxxxxx",
      "Name":               "<your-key-name>",
      "Key":                "<REDACTED>",
      "Status":             1,
      "ModelverseDisabled": 0,
      "SandBoxDisabled":    0,
      "DailyLimitAmount":   "0",
      "MonthlyLimitAmount": "0",
      "IPWhitelist":        "",
      "ExpireTime":         -1,
      "GrantAllModels":     true,
      "GrantedModels":      [],
      "CreateTime":         0,
      "ChannelId":          1,
      "OrganizationId":     0,
      "TopOrganizationId":  0
    }
  ]
}
```

## Field cheatsheet

| Field | Meaning |
|---|---|
| `Status` | 1 = active |
| `ExpireTime` | unix ts; `-1` = never expires |
| `GrantAllModels` | true ⇒ access to all models, `GrantedModels` ignored |
| `DailyLimitAmount`, `MonthlyLimitAmount` | unit depends on channel (channel 126 ⇒ USD); `"0"` = no cap |
| `IPWhitelist` | newline-separated IPv4 / CIDR / ranges; empty ⇒ no restriction |

## Notes

- Returned `Key` is the live secret — never log it, never paste it into chat or commits.
- Pagination: `TotalCount` is the grand total, `Data` is the current page. Loop with `Offset += Limit` until you've seen them all.
- `IAM permission error (RetCode 299)` almost always means `ProjectId` is missing or wrong — verify with `GetProjectList`.
