# Spec Delta

## ADDED Requirements

### Requirement: 8 Profiles open for the owner only
The app SHALL show a profile's data only to a person who has proven the right to open that profile.

**Rationale:** The owner wants a sign-in so that not just anybody can get at the financial records, and wants a copied file to be useless without it.
**Verified by:** Analysis: every requirement numbered 8.x is verified.

#### Scenario: Someone without the password starts the app
- **WHEN** a person who knows neither the password nor the recovery key starts the app or copies a profile file
- **THEN** the app shows 0 figures from that profile and the file reveals 0 of its contents

### Requirement: 9 Profile data can be recovered
The app SHALL keep copies of each profile from which the profile can be restored.

**Rationale:** Once real records are imported, a failed change, a damaged file or a lost disk must not mean starting again.
**Verified by:** Analysis: every requirement numbered 9.x is verified.

#### Scenario: A profile file is lost
- **WHEN** a profile's file is deleted or damaged
- **THEN** the owner restores the profile from the newest copy and opens it with its password
