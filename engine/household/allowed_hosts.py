"""Outside hosts the app may contact (requirement 2.6).

Empty on purpose: this version of the app contacts nothing outside the PC.
A change that needs an outside host adds it here, with the reason, and the
checks in tests/test_privacy.py compare the code against this list.
"""

# host name -> why the app contacts it
ALLOWED_HOSTS: dict[str, str] = {}
