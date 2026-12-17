# Brief: deltatech_password_policy

> Brief, 14.12.2026, decisions closed.

## Request

„putem sa facem un modul care sa verifice complexitatea parolelor din Odoo ?” — then
„deltatech, cu plată” (14.12.2026). Answers to the open decisions, same day: a minimum per
character type, the rules apply to all users (portal and signup included), phase 2 (expiry,
history, lockout) goes in this module now, common passwords are blocked with an editable list.

## Purpose

Standard Odoo checks only the minimum password length (`auth_password_policy`). Companies that must
follow an internal security policy, an audit or a customer requirement (ISO 27001, NIS2
suppliers) cannot ask for upper case letters, digits or symbols, cannot stop users from using
their own name or `parola123`, cannot make passwords expire and cannot lock an account after
repeated wrong passwords. With the module the administrator sets these rules in Settings and
Odoo enforces them on every password change and on every login.

## Who operates

- Administrator (`base.group_system`): sets the rules in Settings → Permissions → Password
  policy, sees on the user form when the password was changed and whether the account is
  locked, unlocks it.
- Every user (internal, portal, signup visitor): sets a password that follows the rules, is
  sent to the "set a new password" page when it expired, waits or asks the administrator when
  the account is locked.

## Scope

- Suite and technical name: deltatech, `deltatech_password_policy`, paid.
- New module.
- `depends`:
  - `auth_password_policy`: the standard length rule, the `password_meter` widget and the
    Settings block this module extends;
  - `auth_signup`: the token-based "reset password" page where a user whose password expired
    sets a new one.
- New models: none. The password history is a table without an ORM model
  (`deltatech_password_history`, hashes only), like the `password` column of `res_users`, so
  nobody can read the hashes through the interface or RPC.
- Standard models extended:
  - `res.users`: `password_write_date` (last change), `password_failed_count` (wrong
    passwords in a row), `password_lock_date` (when the account was locked), computed
    `password_locked`, `password_expired`; button "Unlock".
  - `res.config.settings`: the settings below, stored as `ir.config_parameter` under
    `deltatech_password_policy.*`.

## Settings

| Setting | Meaning | Default |
|---|---|---|
| Minimum upper case letters | `A`–`Z` and accented capitals | 0 |
| Minimum lower case letters | | 0 |
| Minimum digits | | 0 |
| Minimum special characters | anything that is not a letter or a digit (space included) | 0 |
| Forbid personal data | the password may not contain the login, a word of the user's name, the e-mail name or a word of the company name (words of at least 4 characters, case ignored) | off |
| Block common passwords | the password may not be one of the listed passwords, case ignored, also when digits or symbols are added at the end (`Parola123!` is `parola`) | off |
| Common passwords list | one per line; filled with a default RO + EN list when the option is turned on and the list is empty | empty |
| Password expires after (days) | 0 = never | 0 |
| Remember last passwords | the new password must differ from the last N; 0 = off | 0 |
| Lock account after failed attempts | 0 = off | 0 |
| Lock duration (minutes) | 0 = until an administrator unlocks it or the user resets the password | 15 |

## Flow

1. The administrator opens Settings, finds the "Password policy" block under the standard
   "Minimum Password Length", sets the rules and saves.
2. A user changes the password (own "Change password" wizard, the administrator's wizard, the
   reset or signup page, the portal "Security" page). The strength meter under the field lists
   the required character types and turns green only when they are met.
3. On save, a password that breaks a rule is refused with a message that names every rule it
   breaks.
4. A user whose password expired logs in with the right password on `/web/login` and is sent
   to the "Reset password" page, with the message that the password expired; after setting a
   new password the user logs in again.
5. A user who types a wrong password N times in a row sees on the next attempt that the
   account is locked; the administrator sees the lock on the user form (Security tab) and can
   press "Unlock".

## Acceptance criteria

- **CA1:** With all settings at their defaults, installing the module changes nothing: a
  password of 8 lower case letters equal to the login is still accepted.
- **CA2:** With "Minimum upper case letters" = 1 and "Minimum digits" = 2, setting the
  password `secretword` is refused with a message that names both missing rules;
  `Secretword42` is accepted.
- **CA3:** With "Minimum special characters" = 1, `Secretword42` is refused and
  `Secretword42!` is accepted; letters with diacritics (`Ș`, `ă`) count as letters.
- **CA4:** With "Forbid personal data" on, a user named "Maria Popescu" with login
  `maria.popescu@example.com` in company "Delta Construct" cannot set `Popescu2026!`,
  `xMARIA.popescu@example.com`, or `Construct#2026`; `Blue-Horse-91` is accepted.
- **CA5:** With "Block common passwords" on and an empty list, the list is filled with the
  default passwords; `Parola123!` and `Qwerty2026` are refused, a password not in the list is
  accepted.
- **CA6:** In Settings, the "Password policy" block shows all the settings of the table above
  and the values are kept after saving.
- **CA7:** On the "Change password" wizard, the strength meter's tooltip lists the required
  upper case letters, lower case letters, digits and special characters, and the meter stays
  "Weak" while one of them is missing.
- **CA8:** With "Remember last passwords" = 2, after changing the password from A to B, the
  user cannot set A or B again; after a third change to C, A is accepted again.
- **CA9:** With "Password expires after" = 30, a user whose password was changed 31 days ago
  who logs in with the right password on `/web/login` is not logged in and is redirected to
  `/web/reset_password` with a token and the message "Your password has expired"; a user whose
  password was changed 29 days ago logs in normally.
- **CA10:** On the user form (Security tab) the administrator sees the date of the last
  password change.
- **CA11:** With "Lock account after failed attempts" = 3, after 3 wrong passwords the 4th
  login, even with the right password, is refused with "Your account is locked"; the user form
  shows the account as locked, with the date.
- **CA12:** With "Lock duration" = 15, the locked account can log in again after 15 minutes;
  with 0 it stays locked.
- **CA13:** The administrator's "Unlock" button on the user form unlocks the account and resets
  the failed attempts; a successful login and a new password also reset them.
- **CA14:** A user without administrator rights does not see the lock fields and the "Unlock"
  button.

## Edge cases

- Multi-company: the rules are global for the database (users are shared between
  companies), like the standard minimum length. "Company name" means the user's current
  company.
- API keys and RPC: password expiry is enforced only on the interactive web login
  (`/web/login`); integrations using API keys are not blocked. Failed attempts count from any
  password login, RPC included.
- Two-factor authentication: the expiry check runs after the password check and before 2FA.
- Existing passwords: Odoo keeps only hashes, so existing passwords cannot be checked; the rules
  apply from the next change. At install, the last change date of every user is set to the
  install date, so nobody expires on the first day.
- An administrator who locks out themselves: with duration 0 the reset password page still
  works and unlocks the account.
- A locked or expired account reveals that the login exists; this is the same as the standard
  login cooldown message and is accepted.
- The default list of common passwords is not sent to the browser; the meter shows only the
  character type rules, the server checks the rest.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Configuration of complexity | a minimum per character type (D1) | the message can say exactly what is missing |
| Who the rules apply to | all users, portal and signup included (D2) | the check is on the server, at every password change |
| Phase 2 | expiry, history and lockout in this module (D3) | user's decision |
| Common passwords | editable list, prefilled (D4) | user's decision |
| Defaults at install | every rule off | Odoo's own tests (and those of every module installed next to it) create users whose password is the login; a rule on by default would break them and would surprise the customer |
| Expired password page | the `auth_signup` reset page with a token, no new screen | standard, already translated, already handles portal and website layouts |
| History storage | raw table with hashes, no ORM model | hashes must not be readable through the interface; uninstall drops the table |
| Failed attempts counter | written in a separate cursor | the login transaction is rolled back on a wrong password |
| Settings place | under the standard "Minimum Password Length" in Settings | one place for the whole password policy |
| Price | 39 EUR (presumed) | security module with a moderate amount of code; to confirm with the pricing grid |

## Open decisions

None.

## Out of scope

- Warning e-mail or banner before the password expires.
- "Force password change at next login" button for the administrator.
- Minimum password age (a user changing the password N times in a row to get back to the old
  one).
- Checking passwords against leaked password databases (Have I Been Pwned).
- The strength meter on the public signup and portal pages showing the character type rules
  (the server still refuses a password that breaks them, with the message).
- Expiry on `/web/session/authenticate` (mobile app) and on OAuth / LDAP logins.
