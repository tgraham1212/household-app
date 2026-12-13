"""Shared by the tests of profile protection. Everything here is invented."""

from household.protection import locks

# Argon2id at its smallest, so that tests which open profiles many times stay quick.
# It reaches a profile only through an argument a test gives; the app has no such switch.
TEST_COST = locks.Cost(memory_kib=64, passes=1, lanes=1)
PASSWORD = "correct horse battery"
OTHER_PASSWORD = "staple the second one"
