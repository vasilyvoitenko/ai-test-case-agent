# User Story: Login with email and password

As a registered user, I want to log in with my email and password so that I can access my account.

## Acceptance criteria
- Given a valid email and password, when I tap "Log in", then I am taken to the home screen.
- Given an invalid password, when I tap "Log in", then I see the error "Incorrect email or password" and stay on the login screen.
- Given an empty email field or empty password field, the "Log in" button is disabled.
- After 5 consecutive failed attempts, the account is temporarily locked for 15 minutes.
