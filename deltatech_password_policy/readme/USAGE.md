**Setting the rules.** Go to *Settings → General Settings → Permissions*. Right after *Minimum
Password Length*, the *Password Complexity* block sets the minimum upper case letters, lower case letters,
digits and special characters (0 = no rule).

![Settings, Permissions section: the Password Complexity block with Minimum Upper Case Letters 1, Minimum Lower Case Letters 0, Minimum Digits 2 and Minimum Special Characters 1](static/description/en/01_setari_complexitate.png)

*Forbid Personal Data* refuses passwords containing the login, a word of the user's name, the
e-mail name or a word of the company name. *Block Common Passwords* refuses the listed passwords,
also with digits or symbols added at the end; when it is turned on with an empty list, the list is
filled with the most used Romanian and English passwords.

![Settings: Forbid Personal Data and Block Common Passwords are checked, with the list of common passwords below](static/description/en/02_setari_parole_uzuale.png)

*Password Expiry and History* sets the days after which a password expires and how many previous
passwords cannot be reused. *Account Lockout* sets the wrong passwords in a row before the account
is locked and the lock duration in minutes (0 = until an administrator unlocks it).

![Settings: password expires after 90 days, last 3 passwords remembered, account locked after 5 failed attempts for 15 minutes](static/description/en/03_setari_expirare_blocare.png)

**Changing a password.** Odoo first asks for the current password. In the *Change password* dialog, the strength meter stays *Weak* while a
required character type is missing; its tooltip lists the rules.

![Change Password dialog: a long lower case password, the meter shows Weak](static/description/en/04_schimbare_parola_slaba.png)

With upper case letters, digits and a symbol the meter turns *Strong*.

![Change Password dialog: the new password has an upper case letter, digits and a symbol, the meter shows Strong](static/description/en/05_schimbare_parola_puternica.png)

A password that breaks a rule is refused with a message that names every rule it breaks. The same
check runs on the portal security page, on the website signup and on the reset password page.

![Error dialog: missing upper case letters, digits and special characters, and the password contains the login](static/description/en/06_parola_refuzata.png)

**Expired password.** A user whose password expired logs in as usual and is sent to the *Reset
password* page with the message *Your password has expired*. After the new password is saved, the
user logs in again. Expiry is enforced on the web login only; API keys keep working.

![Reset password page with the warning Your password has expired, Please choose a new password](static/description/en/07_parola_expirata.png)

**Locked account.** After the configured number of wrong passwords, the login is refused with
*Your account is locked…*, even with the right password.

![Login page with the message Your account is locked after too many failed login attempts](static/description/en/08_cont_blocat_login.png)

On the user form, tab *Security*, the administrator sees the date of the last password change, the
failed attempts and the lock date, and can press *Unlock*.

![User form, Security tab: Password Policy shows the last password change, 5 failed login attempts, the lock date and the Unlock button](static/description/en/09_utilizator_cont_blocat.png)

After *Unlock* the counter is reset. A successful login and a new password (for example through
*Reset password*) also reset it. An account without failed attempts shows only the date of the
last password change.

![User form, Security tab: Password Policy shows only the date of the last password change](static/description/en/10_utilizator_deblocat.png)
