# User Story: Change account email

As a logged-in user, I want to change my account email so that notifications go to the right address.

## Acceptance criteria
- Given a valid new email not already in use, when I save, I receive a verification link at the new address, and the email is updated only after I click that link.
- Given an email already used by another account, saving shows "This email is already in use" and nothing changes.
- Given an invalid email format, the "Save" button is disabled.
