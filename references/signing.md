# UCloud Signature Algorithm

The signature for every UCloud OpenAPI request is `Signature = sha1(canonical_string + PrivateKey)`. This page is the canonical reference; the helper in `scripts/ucloud_call.py` implements it. If you reimplement in another language, match these rules exactly.

## Inputs

- `PublicKey` — identifies the account; goes **into** the signed params
- `PrivateKey` — the secret; appended **after** the canonical string, never sent
- All request params except `Signature` itself

## Steps

1. Build the param dict including `Action`, `PublicKey`, and every business param.
2. Sort the keys ascending (lexicographic, ASCII).
3. Concatenate `key + value` for each entry — no separator, no URL encoding.
4. Append `PrivateKey` to the end of that string.
5. SHA1 the resulting bytes (UTF-8). Take the lowercase hex digest.
6. Add `Signature=<digest>` to the URL query string (URL-encoded along with the other params).

## Value encoding rules

These bite, in order of how often they break things:

| Type | Encode as |
|---|---|
| `string` | as-is, raw (NOT url-encoded in the signed string) |
| `int` | decimal integer |
| `float` with `.0` decimal | strip the `.0` → `42` not `42.0` |
| `float` non-zero decimal | plain decimal, **no scientific notation** |
| `bool` | literal `true` / `false` |
| `list` | usually serialized as `Key.0=v0&Key.1=v1...` per UCloud convention — each list element becomes its own key in the dict before sorting |

UTF-8 throughout. The bytes you SHA1 are the UTF-8 encoding of the canonical string.

## Verification sample (from UCloud docs)

```
PublicKey  = ucloudsomeone@example.com1296235120854146120
PrivateKey = 46f09bb9fab4f12dfc160dae12273d5332b5debe

params (in any order):
  Action     = DescribeUHostInstance
  Region     = cn-bj2
  Limit      = 10
  PublicKey  = ucloudsomeone@example.com1296235120854146120

sorted concat:
  ActionDescribeUHostInstanceLimit10PublicKeyucloudsomeone@example.com1296235120854146120Regioncn-bj2

+ PrivateKey:
  ActionDescribeUHostInstanceLimit10PublicKeyucloudsomeone@example.com1296235120854146120Regioncn-bj246f09bb9fab4f12dfc160dae12273d5332b5debe

sha1 hex (lowercase):
  cba5cf5ec4d4233d206b1b54951e3787350a642f
```

`./scripts/ucloud_call.py --selftest` runs this and asserts the hash.

## URL composition

Once `Signature` is computed, build the URL:

```
https://api.ucloud.cn/?Action=...&PublicKey=...&...&Signature=<sha1>
```

URL-encode keys and values **at this stage only** (`urllib.parse.urlencode` in Python). The signing step uses the raw values; the URL step uses the encoded values. Mixing this up is the #1 cause of `RetCode: 170 signature error`.

## Endpoints

| Where | URL | Protocol |
|---|---|---|
| Public internet | `https://api.ucloud.cn` | HTTPS |
| Inside a UCloud VPC | `http://api.service.ucloud.cn` | HTTP only |

For VPC use, the account's IP allowlist must include `10.10.10.10`.

## IP allowlist

Configure at https://console.ucloud.cn/uaccount/userinfo. Applies to public endpoint only. Empty allowlist = open to all IPs. If you add anything, remember to include CI runners, dev laptops via current public IP (`curl -s ifconfig.me`), and `10.10.10.10` if you also use the VPC endpoint.

## Common pitfalls

- **Including `Signature` in the canonical string** — don't. Compute it last, then add to the URL.
- **URL-encoding values before signing** — wrong. Sign raw, encode when building URL.
- **Sorting case-insensitively** — wrong; UCloud expects pure ASCII / lexicographic order, which is case-sensitive (`A` < `a`).
- **`PrivateKey` placed anywhere but the very end** — wrong; it must terminate the string and is not part of the sort.
- **Sending `Signature` over HTTP without TLS on the public endpoint** — works, but exposes the signature on the wire. Stick to HTTPS for public; HTTP is only acceptable on the VPC endpoint.
