# Backups and Restoring

**A copy opens with the password it had when the copy was made, or with the recovery key it
had then.** Changing the password later does not change the copies made before. If you
restore an old copy, it is the old password that opens it. Keep that in mind before
anything else on this page.

The app keeps two kinds of copy of each profile, makes them without being asked, and can
put any of them back.

- **Code:** `engine/household/backup.py` (making, listing and restoring copies),
  `engine/household/launcher.py` (the `backup` and `restore` commands)
- **Runs:** before each operation that rewrites a profile in bulk, at each sign-in, and
  from the `household backup` and `household restore` commands
- **Tests:** `tests/test_backup.py`, `tests/test_launcher.py`,
  `tests/test_privacy.py::test_backup_folder_is_outside_project`

## The two kinds of copy

| | Safety copies | Backup copies |
|---|---|---|
| Where | `%APPDATA%\HouseholdApp\safety-copies\<profile>\` | `<backup folder>\<profile>\` |
| Made | Before a password reset, a new recovery key, a restore, or an upgrade of the database layout | At each sign-in, if the profile has changed since the newest copy |
| Kept | The 10 newest | The newest of each day, for the 30 newest days |
| If one cannot be made | The operation is refused and nothing is changed | Sign-in goes ahead, and the screen says the backup was missed and why |
| Protects against | A reset, restore or upgrade that goes wrong | A damaged or deleted profile, or a failed C: drive |

A backup copy made on a day that already has one replaces it. A refresh starts at every
sign-in and unlock, so nearly every sign-in finds the profile changed; one copy a day keeps a
month of backups however often you sign in (requirement 9.7). The day is the PC's own date.

Every copy is the profile's file exactly as it was: encrypted, and useless without its
password or recovery key. A copy is named after the profile and the moment it was made, for
example `home-20261213-181500.household`. The time in the name is UTC (so the names sort
correctly through a clock change); `backup list` shows it in local time.

A copy is written under a temporary name, renamed when complete, then read back and
compared with the original, so a half-written or garbled copy is never counted as a copy.

**Why at sign-in.** A profile that has just opened with its password is known to be good.
Copying it at that moment means a damaged file never reaches the backup folder and pushes
a good copy out.

## Setting the backup folder

There is no backup folder until you set one. Until then the screen says so at every
sign-in.

```powershell
uv run household backup folder "D:\Household backups"
```

The folder is made if it is not there. It is refused if it is inside the project folder,
because backup copies are profile files and the project folder is what gets published to
GitHub (see `docs/privacy.md`). The setting is one line in
`%APPDATA%\HouseholdApp\settings.json`.

**What a second disk in the same PC does and does not protect against.** A backup folder on
D: survives the C: drive failing, a profile being deleted, and a file being damaged. It
does **not** survive the PC being stolen, a fire, or a power surge that takes both disks.
For those, copy the backup folder now and then to something kept elsewhere, such as a USB
stick in another building. The copies are encrypted, so a lost stick gives nothing away as
long as the password is a good one.

## What the screen tells you

After each sign-in the app's status panel shows one of:

- the date and time of the newest backup copy;
- that no backup folder is set;
- that the backup was not made, with the folder's name and the reason (most often: the
  drive is not there).

A backup that silently stopped would be worse than none, because it would still be trusted.

## Commands

Run these from the project folder.

```powershell
uv run household backup list home     # the backup folder, then every copy of "home", newest first
uv run household backup now home      # make a backup copy without signing in
```

`backup now` makes a copy only if the profile has changed since the newest one. Because it
does not ask for the password, it cannot prove the file opens; the copies made at sign-in
are the ones known to be good.

## Restoring a profile from a copy

1. Lock or close the app. A restore is refused while the profile is open.
2. List the copies and pick one by its date:

   ```powershell
   uv run household backup list home
   ```

3. Restore it, giving the full path of the copy that the list printed:

   ```powershell
   uv run household restore home "D:\Household backups\home\home-20261213-181500.household"
   ```

4. Type the password **the copy had when it was made**. To use the copy's recovery key
   instead, press Enter at the password prompt and type the key at the next one.

The app first proves that the copy opens. Only then does it make a safety copy of the
profile's present file and put the copy in its place, so a restore cannot make matters
worse: a copy that is damaged, or whose password you do not have, changes nothing. The
command prints where the replaced file was kept. To undo a restore, restore that file.

Signing in afterwards uses the copy's password. If that is an old password you would
rather not keep, reset it on the sign-in screen with "Forgot the password?" and the
recovery key.

## Moving a profile to another PC

A profile file needs nothing from the PC it was made on, apart from its password or its
recovery key (requirement 9.10).

1. On the old PC, make sure there is a recent copy: sign in once, or run `backup now`.
2. Carry the newest copy to the new PC (a USB stick is fine; the copy is encrypted).
3. On the new PC, with the app installed, restore it under the name you want:

   ```powershell
   uv run household restore home "E:\home-20261213-181500.household"
   ```

   Restoring under a name that does not exist yet creates the profile. Copying the file
   into `%APPDATA%\HouseholdApp\profiles\` and renaming it `home.household` does the same.
4. Sign in with the password, and set the backup folder on the new PC.

The way of resetting a forgotten password through your Windows account belongs to the PC
and the Windows account the profile was used on. On a new PC, the recovery key is the way
in if the password is forgotten. See `docs/profile-protection.md`.

## Which password opens an old copy

| The copy was made... | It opens with |
|---|---|
| before a password reset | the password from before the reset, or the recovery key |
| after a password reset | the new password, or the recovery key |
| before a new recovery key was made | the password, or the **earlier** recovery key |
| after a new recovery key was made | the password, or the new recovery key |

If you change a password because someone may have learned it, the copies made before the
change still open with the old one. Delete those copies from the backup folder and from
`%APPDATA%\HouseholdApp\safety-copies\` once you are sure you no longer need them.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The commands shown must run exactly as written; the paths of copies in them are
examples.
