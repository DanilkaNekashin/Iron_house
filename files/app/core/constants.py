PERSONAL_DURATION_MINUTES = 120
PERSONAL_SLOT_CAPACITY = 2
CANCEL_GROUP_HOURS = 2
CANCEL_PERSONAL_HOURS = 4

# Статусы, при которых место считается занятым
ACTIVE_ENROLLMENT_STATUSES = ("enrolled", "attended")
ACTIVE_TRAINING_STATUSES = ("booked", "done")

METHOD_LABELS = {
    "cash": "Наличные",
    "card": "Карта",
    "transfer": "Перевод",
}
MEMBERSHIP_STATUS_LABELS = {
    "active": "Активен",
    "expired": "Истёк",
    "used_up": "Израсходован",
    "closed": "Закрыт администратором",
}
