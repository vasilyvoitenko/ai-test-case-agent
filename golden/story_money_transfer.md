# User Story: Transfer money to a saved payee

As a logged-in customer, I want to transfer money to a saved payee so that I can pay someone I trust quickly.

## Acceptance criteria
- Given sufficient balance and a valid amount, when I confirm the transfer, the amount is debited and I see a success confirmation with a reference number.
- Given an amount greater than my available balance, the transfer is rejected with "Insufficient funds" and nothing is debited.
- Transfers of 1000 EUR or more require a second-factor confirmation (SMS code) before completing.
- Given an amount of 0 or a negative amount, the "Confirm" button is disabled.
