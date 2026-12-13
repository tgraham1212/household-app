# Spec Delta

## ADDED Requirements

### Requirement: 10 The owner's accounts in one place
The app SHALL show the owner's accounts, balances, holdings and transactions from every connected institution in one place.

**Rationale:** The owner's money is spread over several banks and brokers; seeing it together is what the app is for.
**Verified by:** Analysis: every requirement numbered 10.x is verified.

#### Scenario: Owner looks for an account
- **WHEN** the owner opens the accounts view after a refresh
- **THEN** every account at every connected institution is listed with its latest balance
