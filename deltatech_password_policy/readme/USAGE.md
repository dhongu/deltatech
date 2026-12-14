**Setting the rules.** Go to *Settings → General Settings → Permissions*. Right after *Minimum
Password Length*, the *Password Complexity* block sets the minimum upper case letters, lower case
letters, digits and special characters (0 = no rule).

*Forbid Personal Data* refuses passwords containing the login, a word of the user's name, the
e-mail name or a word of the company name. *Block Common Passwords* refuses the listed passwords,
also with digits or symbols added at the end; when it is turned on with an empty list, the list is
filled with the most used Romanian and English passwords.

*Password Expiry and History* sets the days after which a password expires and how many previous
passwords cannot be reused. *Account Lockout* sets the wrong passwords in a row before the account
is locked and the lock duration in minutes (0 = until an administrator unlocks it).

**Changing a password.** Odoo first asks for the current password. In the *Change password*
dialog, the strength meter stays *Weak* while a required character type is missing; its tooltip
lists the rules. With upper case letters, digits and a symbol the meter turns *Strong*.

A password that breaks a rule is refused with a message that names every rule it breaks. The same
check runs on the portal security page, on the website signup and on the reset password page.

**Expired password.** A user whose password expired logs in as usual and is sent to the *Reset
password* page with the message *Your password has expired*. After the new password is saved, the
user logs in again. Expiry is enforced on the web login only; API keys keep working.

**Locked account.** After the configured number of wrong passwords, the login is refused with
*Your account is locked…*, even with the right password.

On the user form, tab *Account Security*, the *Password Policy* block shows the administrator the
date of the last password change, the failed attempts and the lock date, with the *Unlock* button.
After *Unlock* the counter is reset. A successful login and a new password (for example through
*Reset password*) also reset it. An account without failed attempts shows only the date of the
last password change.
