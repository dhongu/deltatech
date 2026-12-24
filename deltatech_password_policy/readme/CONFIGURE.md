Go to *Settings → General Settings → Permissions*. Right after *Minimum Password Length* the module
adds:

- *Password Complexity*: minimum upper case letters, lower case letters, digits and special
  characters (0 = no rule);
- *Forbid Personal Data*;
- *Block Common Passwords*, with the list of refused passwords (one per line; the default list
  is filled in when the option is turned on and the list is empty);
- *Password Expiry and History*: days after which a password expires, number of previous
  passwords that cannot be reused;
- *Account Lockout*: wrong passwords in a row before the account is locked and the lock
  duration in minutes (0 = until an administrator unlocks it).

All rules are off after installation. They apply from the next password change: Odoo keeps only
password hashes, so existing passwords cannot be checked. The expiry period starts on the
installation date for existing users.
