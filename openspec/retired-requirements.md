# Retired Requirements

A requirement's number identifies it for the life of the project (requirement 6.2). When a
requirement is removed, its number is listed here and is never given to another requirement.
`tests/test_requirements.py` fails if a retired number is used again.

| Number | Was | Retired on | Why |
|---|---|---|---|
| 2.4 | The GitHub repository is private | 2026-12-15 | The project moved to a public repository (change public-repository). Privacy now rests on 2.14 to 2.18: nothing identifying in the repository, no-reply addresses, push protection, CI on GitHub's machines, approval for outside pull requests |
