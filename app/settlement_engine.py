from app.currency_utils import format_paise, to_paise
from app.models import transfer_payload


def balances_for(expenses, members):
    balances = dict.fromkeys(members, 0)
    for expense in expenses:
        amount = to_paise(expense["amount"])
        participants = expense["participants"] or members
        rupees, paise = divmod(amount, 100)
        share, extra_rupees = divmod(rupees, len(participants))
        balances[expense["payer"]] += amount
        for index, person in enumerate(participants):
            balances[person] -= 100 * (share + (index < extra_rupees))
        balances[participants[extra_rupees]] -= paise
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = sorted((-amount, name) for name, amount in balances.items() if amount < 0)
    creditors = sorted((amount, name) for name, amount in balances.items() if amount > 0)
    transfers = []
    debtor_index = 0
    creditor_index = 0
    while debtor_index < len(debtors) and creditor_index < len(creditors):
        owed, debtor = debtors[debtor_index]
        due, creditor = creditors[creditor_index]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, format_paise(paid)))
        debtors[debtor_index] = (owed - paid, debtor)
        creditors[creditor_index] = (due - paid, creditor)
        if owed == paid:
            debtor_index += 1
        if due == paid:
            creditor_index += 1
    return transfers
