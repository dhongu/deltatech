**Changing a password.** In the *Change password* dialog, the strength meter stays *Weak* while a
required character type is missing; its tooltip lists the rules. A password that breaks a rule
is refused with a message that names every rule it breaks. The same check runs on the portal
security page, on the website signup and on the reset password page.

**Expired password.** A user whose password expired logs in as usual and is sent to the
*Reset password* page with the message *Your password has expired*. After the new password is
saved, the user logs in again. Expiry is enforced on the web login only; API keys keep working.

**Locked account.** After the configured number of wrong passwords, the login is refused with
*Your account is locked…*, even with the right password. On the user form, tab *Security*,
the administrator sees the date of the last password change, the failed attempts and the lock
date, and can press *Unlock*. A successful login and a new password (for example through
*Reset password*) also reset the counter.
