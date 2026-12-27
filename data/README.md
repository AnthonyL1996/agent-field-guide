# Catalogue data

Each `*.yaml` file here is a list of entries. `_pages.yaml` says which page shows which category.
After an edit, run `python scripts/render.py` and commit the pages in `catalogue/` too.

| Field | Meaning |
|---|---|
| `id` | Unique, lower case with hyphens |
| `name`, `url` | Display name and primary link; each URL appears once |
| `licence` | What the licence file or the publisher says. `Not recorded` if nobody has looked |
| `category` | A section named in `_pages.yaml`; `also_in` lists more sections |
| `use`, `note` | What it is for, and the caveat (`note` is optional) |
| `status` | `active`, or `parked` for entries that nobody maintains |
| `upstream` | `archived` if the upstream repository is archived; optional |
| `checked` | Date of the evidence, or `null`. For a stored copy of a page, the date of the copy |
| `checked_scope` | See below |
| `checked_how` | What was read, and what was not |
| `licence_files` | GitHub entries only: path and Git blob SHA of each licence file read. `{}` means that the repository has none |

`checked_scope` is one of:

- `none`: not checked. `checked` is `null` and the page shows "unverified".
- `licence`: only the licence was read.
- `licence+note`: the licence and the claims named in `checked_how` were read.
- `page`: the publisher's page was read.

The weekly remote check compares the blob SHAs with GitHub. A mismatch means that the licence file changed:
read the new one, correct `licence`, then update the SHA and the date. To get a SHA:

```bash
git clone --depth 1 https://github.com/OWNER/REPO /tmp/repo
git -C /tmp/repo rev-parse HEAD:LICENSE
```
