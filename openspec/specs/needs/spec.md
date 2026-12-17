# needs Specification

## Purpose

States the owner's top-level needs for the household finance app. Every other requirement in
the project traces back to one of these needs by its number.

## Requirements

### Requirement: 1 Read-only access to finances
The app SHALL limit its interaction with financial accounts to reading data.

**Rationale:** The owner wants insight into money and no possibility of spending, trading or transferring it.
**Verified by:** Analysis: every requirement numbered 1.x is verified.

#### Scenario: Owner looks for a way to move money
- **WHEN** the owner uses any screen or command of the app
- **THEN** every available action reads or displays data, and none changes an account

### Requirement: 2 Personal data stays private
The app SHALL keep the owner's financial data and credentials on the owner's PC.

**Rationale:** The code is stored on GitHub; the data must never travel with it.
**Verified by:** Analysis: every requirement numbered 2.x is verified.

#### Scenario: Code is published to GitHub
- **WHEN** the project is pushed to its GitHub repository
- **THEN** the repository contains code, documents and synthetic data only

### Requirement: 3 Separate profiles
The app SHALL keep each profile's data separate and let the owner choose which profile is open.

**Rationale:** The owner wants to be able to create a new profile and load different data into it.
**Verified by:** Analysis: every requirement numbered 3.x is verified.

#### Scenario: Owner opens a different profile
- **WHEN** the owner switches from one profile to another
- **THEN** the app shows only the data of the profile now open

### Requirement: 4 Correct figures
The app SHALL present monetary figures that are exact to 1 minor unit (1 cent for US dollars).

**Rationale:** A finance tool that is off by rounding errors cannot be trusted.
**Verified by:** Analysis: every requirement numbered 4.x is verified.

#### Scenario: Amounts are added up
- **WHEN** the app totals a set of amounts
- **THEN** the total equals the exact sum of those amounts, with 0 minor units of error

### Requirement: 5 Runs on the owner's PC
The app SHALL run entirely on the owner's Windows PC.

**Rationale:** Local operation keeps the data under the owner's control and needs no hosting.
**Verified by:** Analysis: every requirement numbered 5.x is verified.

#### Scenario: Owner starts the app
- **WHEN** the owner starts the app on the PC
- **THEN** the app runs and shows its screen using programs on that PC only

### Requirement: 6 Built to professional standards
The project SHALL follow written engineering standards that are checked automatically.

**Rationale:** The owner is not a software engineer and relies on the standards to keep quality up.
**Verified by:** Analysis: every requirement numbered 6.x is verified.

#### Scenario: A change breaks a standard
- **WHEN** a change that breaks a written standard is proposed
- **THEN** an automated check reports the problem before the change is accepted

### Requirement: 7 One clear, consistent look
The app SHALL present every screen in one documented visual style.

**Rationale:** The owner reads dense financial figures; one checked style keeps them legible and makes every screen familiar.
**Verified by:** Analysis: every requirement numbered 7.x is verified.

#### Scenario: Owner moves between screens
- **WHEN** the owner opens any 2 screens of the app
- **THEN** both use the colours, typefaces and components of the style guide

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

### Requirement: 10 The owner's accounts in one place
The app SHALL show the owner's accounts, balances, holdings and transactions from every connected institution in one place.

**Rationale:** The owner's money is spread over several banks and brokers; seeing it together is what the app is for.
**Verified by:** Analysis: every requirement numbered 10.x is verified.

#### Scenario: Owner looks for an account
- **WHEN** the owner opens the accounts view after a refresh
- **THEN** every account at every connected institution is listed with its latest balance

### Requirement: 11 Where the money comes from and goes
The app SHALL show the owner's money coming in and going out, by category, by source and over time, from the transactions it holds.

**Rationale:** Knowing what is spent, what is earned and what repeats is what the owner reads the accounts for.
**Verified by:** Analysis: every requirement numbered 11.x is verified.

#### Scenario: Owner asks where the money went this month
- **WHEN** the owner opens the app after a refresh
- **THEN** the app shows this month's spending by category, the income so far, and what is still to come

### Requirement: 12 How the investments are doing
The app SHALL show how the owner's investments have performed: as a whole, by account type, by account, by holding and by trade, against the market.

**Rationale:** The owner wants one place to see how every investment account, position and trade is doing.
**Verified by:** Analysis: every requirement numbered 12.x is verified.

#### Scenario: Owner asks how the investments did over two years
- **WHEN** the owner opens the app after a refresh
- **THEN** the app shows each investment account's return over 2 years beside the S&P 500's, every holding rolled up across accounts, and every trade sold with its gain or loss

### Requirement: 13 What the household owns and owes
The app SHALL show what the household owns and owes, account by account, property by property and loan by loan, today and at each month end of the past 2 years, and what moved it.

**Rationale:** Net worth is the one figure that sums up the household; the house and the mortgage are most of it.
**Verified by:** Analysis: every requirement numbered 13.x is verified.

#### Scenario: Owner asks how net worth changed over two years
- **WHEN** the owner opens Assets after a refresh
- **THEN** the app shows net worth at each month end for 2 years with the house counted, what moved it each month, and each loan and card with what is owed

### Requirement: 14 Where the household is heading
The app SHALL show what a usual month leaves over, and where the household's net worth is heading over the next 20 years, from the data it holds and the owner's assumptions.

**Rationale:** The owner wants to plan: what is essential, what can be put aside, what large one-time costs add up to, and what the house, investments and savings may grow to.
**Verified by:** Analysis: every requirement numbered 14.x is verified.

#### Scenario: Owner asks what a usual month leaves over and where net worth is heading
- **WHEN** the owner opens Projections after a refresh
- **THEN** the app shows a usual month from income down to what is left, and net worth today and in 5, 10 and 20 years with a low and a high range
