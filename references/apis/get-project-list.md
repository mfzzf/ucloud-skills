# GetProjectList

List every project the caller has access to. Usually the very first call you make against UCloud — most other APIs need a `ProjectId` which this endpoint reveals.

## Required params

None beyond the standard `Action` + `PublicKey` + `Signature`.

## Example

```bash
./scripts/ucloud_call.py GetProjectList | jq '.ProjectSet[] | {ProjectId, ProjectName}'
```

## Sample response (shape only)

```json
{
  "Action": "GetProjectListResponse",
  "RetCode": 0,
  "ProjectCount": 1,
  "ProjectSet": [
    {
      "ProjectId":   "org-xxxxxxxx",
      "ProjectName": "<your project name>",
      "ParentId":    "",
      "ParentName":  "",
      "CreateTime":  0,
      "IsDefault":   false,
      "MemberCount": 0,
      "ResourceCount": 0
    }
  ]
}
```

## Notes

- Use `ProjectId` from here as `ProjectId=...` in subsequent calls, or set `UCLOUD_PROJECT_ID` env var so the helper attaches it automatically.
- `IsDefault: false` is common even when there's only one project — don't rely on the default-project fallback for IAM-scoped APIs; pass `ProjectId` explicitly.
