---
name: ucloud-api
description: Call any UCloud OpenAPI from the command line or a script with correct request signing. Use whenever the user wants to invoke a UCloud / UAI / ModelVerse / UMInfer API — list resources, create/delete instances, manage API keys, query projects, etc. — or asks "how do I sign a UCloud request", "ListUMInferAPIKey", "GetProjectList", "UCloud signature SHA1", "UCloud PublicKey PrivateKey". Trigger on any UCloud Action name (`Describe*`, `List*`, `Get*`, `Create*`, `Delete*`, `Modify*`, `Update*` against `api.ucloud.cn`), or on requests to integrate UCloud APIs into a tool/agent. Also trigger on Chinese phrases like "调用 UCloud 接口", "UCloud 签名", "UCloud 密钥怎么用", "查一下我的 UCloud APIKey".
---

# ucloud-api

Invoke any UCloud OpenAPI correctly on the first try. The skill encapsulates:

- the **signature algorithm** (verified against UCloud's published sample)
- a reusable **Python helper** (`scripts/ucloud_call.py`) that you can run as a CLI or import as a library
- a small **API recipe book** under `references/apis/` — start with `ListUMInferAPIKey`, copy/adapt as new APIs are needed

When the user asks for a UCloud API call:

1. Identify the **Action name** (e.g. `ListUMInferAPIKey`, `GetProjectList`, `DescribeUHostInstance`).
2. Check `references/apis/` to see if a recipe already exists. If yes, run it. If no, build one following the template in §3 below and save it for next time.
3. Use `scripts/ucloud_call.py` to send the request — never hand-craft signatures inline. The helper exists so signing bugs only get fixed in one place.

---

## 1. Credentials

The script reads keys from environment variables (preferred) or CLI flags:

```bash
export UCLOUD_PUBLIC_KEY="<your-public-key>"
export UCLOUD_PRIVATE_KEY="<your-private-key>"
# optional default project
export UCLOUD_PROJECT_ID="org-xxxxxxxx"
```

Never hard-code keys in scripts, skill files, or generated artifacts. If the user pastes a key in chat, use `export` only for the current shell command. UCloud's IP whitelist on the account page applies — public IP of the calling machine must be allowlisted (or the whitelist disabled).

---

## 2. Quick workflow

### 2.1 Run a known API

```bash
# either positional KEY=VAL pairs
./scripts/ucloud_call.py ListUMInferAPIKey ProjectId=org-xxxxxxxx Limit=100

# or via stdin JSON
echo '{"Action":"GetProjectList"}' | ./scripts/ucloud_call.py --json -

# pretty-print + jq filter
./scripts/ucloud_call.py GetProjectList | jq '.ProjectSet[] | {ProjectId, ProjectName}'
```

The helper:
- sorts params, builds the canonical concat string, appends `PrivateKey`, SHA1s it, and attaches `Signature`
- supports `--endpoint http://api.service.ucloud.cn` for VPC-internal calls
- supports `--dry-run` to print the URL and signature without sending
- handles `bool` → `true`/`false`, trims trailing `.0` from floats (per UCloud spec)

### 2.2 Find your ProjectId

Most sub-account / IAM-scoped APIs require `ProjectId`. If you don't know it:

```bash
./scripts/ucloud_call.py GetProjectList | jq '.ProjectSet[] | {ProjectId, ProjectName}'
```

### 2.3 Choose endpoint

| Where you're calling from | Endpoint | Notes |
|---|---|---|
| Anywhere with public internet | `https://api.ucloud.cn` (default) | needs IP allowlisted |
| Inside a UCloud VPC | `http://api.service.ucloud.cn` | HTTP only; `10.10.10.10` must be in whitelist |

Pass with `--endpoint <url>`.

---

## 3. Adding a new API (recipe template)

Every time you call a new UCloud Action that isn't in `references/apis/`, drop a recipe in there. Template:

```markdown
# <ActionName>

One-line purpose.

## Required params
- ProjectId — (when needed)
- ...

## Optional params
- Limit, Offset, ...

## Example
\`\`\`bash
./scripts/ucloud_call.py <ActionName> Key=Value ...
\`\`\`

## Sample response (truncated, secrets redacted)
\`\`\`json
{ "RetCode": 0, "Action": "<ActionName>Response", "..." : "..." }
\`\`\`

## Notes
Anything surprising — fields that differ across regions, pagination quirks,
permission scopes, etc.
```

Keep recipes terse — they're memory aids, not docs. The single source of truth is UCloud's official doc; recipes capture what we actually called and what came back.

---

## 4. Signature algorithm (canonical reference)

See `references/signing.md` for the full walkthrough including UCloud's verification sample. Summary:

```
sorted_concat = "".join(f"{k}{params[k]}" for k in sorted(params))
to_sign       = sorted_concat + PrivateKey
Signature     = sha1(to_sign).hexdigest()        # lowercase hex
```

Encoding rules that bite:
- `bool` → literal `"true"` / `"false"`
- `float` whose decimal part is 0 → strip the `.0` (e.g. `42.0` → `42`)
- floats: no scientific notation
- the value is included **raw**, not URL-encoded, in the signed string
- but URL-encoded when placed in the request URL

`scripts/ucloud_call.py` handles all of this for you. If you're writing a new caller in another language, copy these rules verbatim.

---

## 5. Verifying your signing implementation

Before trusting a fresh implementation, run UCloud's published sample through it:

```
PublicKey  = ucloudsomeone@example.com1296235120854146120
PrivateKey = 46f09bb9fab4f12dfc160dae12273d5332b5debe
params     = { Action=DescribeUHostInstance, Region=cn-bj2, Limit=10, PublicKey=<above> }

expected Signature = cba5cf5ec4d4233d206b1b54951e3787350a642f
```

`scripts/ucloud_call.py --selftest` runs exactly this and fails loudly if the hash drifts.

---

## 6. Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `RetCode: 299, "IAM permission error"` | Missing `ProjectId` on a project-scoped API | call `GetProjectList`, add `ProjectId=...` |
| `RetCode: 170, "signature error"` | Wrong PrivateKey, wrong encoding, or params changed after signing | rerun with `--dry-run`, recheck PrivateKey |
| `RetCode: 158` or HTTP timeout from outside UCloud | IP not in account allowlist | add public IP at https://console.ucloud.cn/uaccount/userinfo, or call from VPC endpoint |
| `403` on `api.service.ucloud.cn` | Account allowlist doesn't include `10.10.10.10` (the VPC gateway) | add it |
| Mojibake in `Name` / `Message` | non-UTF8 client | use UTF-8 everywhere; the helper already does |

---

## 7. When to dig deeper

- Want the full signing rationale and sample walkthrough → `references/signing.md`
- API-specific quirks → `references/apis/<action>.md`
  - `get-project-list.md` — first call you'll make; resolves `ProjectId`
  - `list-um-infer-apikey.md` — enumerate UMInfer/ModelVerse keys
  - `create-um-infer-apikey.md` — provision a new key (with model allowlist / IP whitelist / limits)
  - `delete-um-infer-apikey.md` — irreversible removal by `KeyId`
- New SDK language → UCloud publishes SDKs in Go/Java/Python/JS/PHP; prefer them for production agents, the helper here is for ops / debugging / ad-hoc calls.
