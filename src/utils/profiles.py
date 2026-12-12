from src.models import UserORM

REQUIRED_PROFILE_FIELDS = (
    "first_name",
    "last_name",
    "phone",
    "date_of_birth",
    "city_id",
    "organization",
    "experience",
    "address",
)


def check_profile_complete(user: UserORM) -> bool:
    return all(getattr(user, atr) is not None for atr in REQUIRED_PROFILE_FIELDS)
