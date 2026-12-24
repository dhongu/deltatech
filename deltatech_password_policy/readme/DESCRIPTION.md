Odoo checks only the minimum length of a password. This module adds the password rules that an
internal security policy or an audit usually asks for, and enforces them for every user
(internal, portal and website signup):

- **Complexity**: a minimum number of upper case letters, lower case letters, digits and special
  characters. Letters with diacritics count as letters.
- **Personal data**: the password may not contain the login, the user's name, the e-mail name or
  the company name (words of at least 4 characters).
- **Common passwords**: an editable list (prefilled with the most used Romanian and English
  passwords) is refused, also when digits or symbols are added at the end (`Parola123!`).
- **Expiry**: after a number of days the user is sent, at login, to the page where a new
  password is set.
- **History**: the last passwords cannot be reused.
- **Account lockout**: after a number of wrong passwords in a row the account is locked for a
  while or until an administrator unlocks it.

The strength meter of the "Change password" dialogs shows the required character types, and a
refused password gets a message that names every rule it breaks.
