# CreateUMInferAPIKey

Create a new UMInfer / ModelVerse API key under a project.

## Required params

| Key | Type | Notes |
|---|---|---|
| `ProjectId` | string | Mandatory for sub-accounts; pass it always to avoid IAM 299. |
| `Name`      | string | Display name for the key. |

## Optional params

| Key | Type | Notes |
|---|---|---|
| `ModelverseDisabled` | int | `0` enable (default), `1` disable |
| `SandBoxDisabled`    | int | `0` enable, `1` disable (astraflow sandbox control not live, currently no-op) |
| `DailyLimitAmount`   | string | per-day cap; unit follows the account's channel (channel 126 → USD) |
| `MonthlyLimitAmount` | string | per-month cap; same unit rule |
| `GrantAllModels`     | bool | `true` ⇒ key can call every model and `GrantedModels` is ignored |
| `GrantedModels`      | string | JSON array literal, e.g. `'["deepseek-ai/DeepSeek-V3.2-Think"]'` — only when `GrantAllModels=false` |
| `IPWhitelist`        | string | newline-separated IPv4 / range / CIDR, max 100 entries |

> `GrantedModels` is a JSON array sent **as a string param** — keep the surrounding quotes intact and quote it once more for the shell.

## Example — minimal

```bash
./scripts/ucloud_call.py CreateUMInferAPIKey \
  ProjectId=org-xxxxxxxx \
  Name=my-new-key
```

## Example — restricted key

```bash
./scripts/ucloud_call.py CreateUMInferAPIKey \
  ProjectId=org-xxxxxxxx \
  Name=team-readonly \
  GrantAllModels=false \
  'GrantedModels=["deepseek-ai/DeepSeek-V3.2-Think"]' \
  DailyLimitAmount=10 \
  MonthlyLimitAmount=200 \
  IPWhitelist=$'192.168.1.10/24\n10.0.0.5'
```

`$'...'` is bash's ANSI-C quoting — it lets `\n` actually be a newline so UCloud parses each IP/CIDR on its own line.

## Sample response (shape only)

```json
{
  "Action":  "CreateUMInferAPIKeyResponse",
  "RetCode": 0,
  "TotalCount": 1,
  "Data": {
    "KeyId":              "uminferapikey-xxxxxxxxxxxx",
    "Name":               "<as submitted>",
    "Key":                "<REDACTED — capture once>",
    "Status":             1,
    "ModelverseDisabled": 0,
    "SandBoxDisabled":    0,
    "DailyLimitAmount":   "0",
    "MonthlyLimitAmount": "0",
    "GrantAllModels":     true,
    "GrantedModels":      [],
    "IPWhitelist":        "",
    "ExpireTime":         -1,
    "CreateTime":         0
  }
}
```

> The official docs sometimes show `Data` as a bare string; in practice it's the full APIKey object. Treat `RetCode == 0` as success and pull the new id from `Data.KeyId`.

## Notes

- **Capture `Key` immediately.** This is the only time the plaintext secret is returned by anything — `ListUMInferAPIKey` will show it again later, but treat it as write-once for safety.
- `GrantAllModels=false` + empty/missing `GrantedModels` ⇒ a key that can't call anything. Set the model list before flipping the switch.
- Limit-amount fields are strings, not numbers (`"10"`, not `10`). The helper still signs them correctly, but UCloud will reject the wrong shape.
- For idempotency, prefer `Name` values that include a date/purpose suffix; UCloud does NOT dedupe on name.
